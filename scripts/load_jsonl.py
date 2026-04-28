"""Load parsed JSONL law sections into PostgreSQL.

Usage:
    uv run python scripts/load_jsonl.py

Reads all *.jsonl files from data/parsed/ and upserts them
into the law_sections table. Idempotent — safe to re-run.
"""

import asyncio
import json
import sys
from datetime import date
from pathlib import Path

from rich.console import Console
from rich.table import Table
from sqlalchemy import func, select, text

# Ensure project root is on path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import Base, LawSectionRow, async_session, engine  # noqa: E402

console = Console()

PARSED_DIR = Path(__file__).resolve().parent.parent / "data" / "parsed"
BATCH_SIZE = 500


def _parse_date(value: str | None) -> date | None:
    """Convert ISO date string to date object for asyncpg."""
    if value is None:
        return None
    return date.fromisoformat(value)


def parse_jsonl_file(filepath: Path) -> list[dict[str, object]]:
    """Parse a JSONL file into a list of dicts."""
    rows: list[dict[str, object]] = []
    with filepath.open("r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
                rows.append(data)
            except json.JSONDecodeError as e:
                console.log(
                    f"[yellow]Skipping {filepath.name}:{line_num} — JSON error: {e}[/yellow]"
                )
    return rows


def row_to_orm(data: dict[str, object]) -> LawSectionRow:
    """Convert a parsed JSON dict to a LawSectionRow ORM object."""
    return LawSectionRow(
        law_id=data["law_id"],
        law_name=data["law_name"],
        section_num=data["section_num"],
        section_label=data["section_label"],
        book=data.get("book"),
        title=data.get("title"),
        chapter=data.get("chapter"),
        division=data.get("division"),
        heading=data.get("heading"),
        text=data["text"],
        paragraphs=data.get("paragraphs", []),
        source_url=data["source_url"],
        scraped_at=data["scraped_at"],
        last_amended=data.get("last_amended"),
        # embedding is NULL — will be populated in Day 3
    )


async def create_tables() -> None:
    """Create all tables (idempotent)."""
    async with engine.begin() as conn:
        # Ensure pg_trgm is available for GIN index
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)
    console.log("[green]Tables created/verified[/green]")


async def load_file(filepath: Path) -> int:
    """Load a single JSONL file into the database.

    Uses INSERT ... ON CONFLICT to make it idempotent.
    Returns the number of rows inserted/updated.
    """
    rows = parse_jsonl_file(filepath)
    if not rows:
        console.log(f"[yellow]No data in {filepath.name}[/yellow]")
        return 0

    count = 0
    async with async_session() as session:
        for i in range(0, len(rows), BATCH_SIZE):
            batch = rows[i : i + BATCH_SIZE]
            for data in batch:
                orm_obj = row_to_orm(data)
                # Upsert: merge by law_id + section_num
                await session.merge(orm_obj)
                count += 1
            await session.commit()

    return count


async def load_file_upsert(filepath: Path) -> int:
    """Load a single JSONL file using raw upsert for performance.

    Uses PostgreSQL ON CONFLICT for true upsert behavior.
    Returns the number of rows processed.
    """
    rows = parse_jsonl_file(filepath)
    if not rows:
        console.log(f"[yellow]No data in {filepath.name}[/yellow]")
        return 0

    upsert_sql = text("""
        INSERT INTO law_sections (
            law_id, law_name, section_num, section_label,
            book, title, chapter, division,
            heading, text, paragraphs,
            source_url, scraped_at, last_amended
        ) VALUES (
            :law_id, :law_name, :section_num, :section_label,
            :book, :title, :chapter, :division,
            :heading, :text, :paragraphs,
            :source_url, :scraped_at, :last_amended
        )
        ON CONFLICT (law_id, section_num)
        DO UPDATE SET
            law_name = EXCLUDED.law_name,
            section_label = EXCLUDED.section_label,
            book = EXCLUDED.book,
            title = EXCLUDED.title,
            chapter = EXCLUDED.chapter,
            division = EXCLUDED.division,
            heading = EXCLUDED.heading,
            text = EXCLUDED.text,
            paragraphs = EXCLUDED.paragraphs,
            source_url = EXCLUDED.source_url,
            scraped_at = EXCLUDED.scraped_at,
            last_amended = EXCLUDED.last_amended
    """)

    count = 0
    async with async_session() as session:
        for i in range(0, len(rows), BATCH_SIZE):
            batch = rows[i : i + BATCH_SIZE]
            params = []
            for data in batch:
                params.append({
                    "law_id": data["law_id"],
                    "law_name": data["law_name"],
                    "section_num": data["section_num"],
                    "section_label": data["section_label"],
                    "book": data.get("book"),
                    "title": data.get("title"),
                    "chapter": data.get("chapter"),
                    "division": data.get("division"),
                    "heading": data.get("heading"),
                    "text": data["text"],
                    "paragraphs": data.get("paragraphs", []),
                    "source_url": data["source_url"],
                    "scraped_at": _parse_date(data["scraped_at"]),
                    "last_amended": _parse_date(data.get("last_amended")),
                })
            await session.execute(upsert_sql, params)
            count += len(batch)
            await session.commit()

    return count


async def verify_data() -> None:
    """Print summary statistics after loading."""
    async with async_session() as session:
        # Total count
        total = await session.scalar(select(func.count(LawSectionRow.id)))

        # Per-law counts
        stmt = (
            select(
                LawSectionRow.law_id,
                LawSectionRow.law_name,
                func.count(LawSectionRow.id).label("count"),
            )
            .group_by(LawSectionRow.law_id, LawSectionRow.law_name)
            .order_by(func.count(LawSectionRow.id).desc())
        )
        results = await session.execute(stmt)
        rows = results.all()

    # Display results
    table = Table(title="Law Sections in Database")
    table.add_column("law_id", style="cyan")
    table.add_column("law_name", style="white")
    table.add_column("sections", style="green", justify="right")

    for row in rows:
        table.add_row(row.law_id, row.law_name, str(row.count))

    table.add_section()
    table.add_row("TOTAL", "", str(total), style="bold")

    console.print(table)


async def main() -> None:
    """Main entry point: create tables, load all JSONL, verify."""
    console.rule("[bold blue]Day 2 — Load JSONL into PostgreSQL[/bold blue]")

    # Step 1: Create tables
    await create_tables()

    # Step 2: Find all JSONL files
    jsonl_files = sorted(PARSED_DIR.glob("*.jsonl"))
    if not jsonl_files:
        console.log("[red]No JSONL files found in data/parsed/[/red]")
        return

    console.log(f"Found {len(jsonl_files)} JSONL files")

    # Step 3: Load each file
    total_loaded = 0
    for filepath in jsonl_files:
        count = await load_file_upsert(filepath)
        console.log(f"  {filepath.name}: {count} sections")
        total_loaded += count

    console.log(f"[green]Loaded {total_loaded} sections total[/green]")

    # Step 4: Verify
    console.rule("[bold blue]Verification[/bold blue]")
    await verify_data()

    # Step 5: Check indexes
    async with async_session() as session:
        result = await session.execute(text("""
            SELECT indexname, indexdef
            FROM pg_indexes
            WHERE tablename = 'law_sections'
            ORDER BY indexname
        """))
        indexes = result.all()

    console.rule("[bold blue]Indexes[/bold blue]")
    for idx in indexes:
        console.log(f"  {idx.indexname}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
