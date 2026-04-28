"""Remove noisy/empty sections from the database.

Phase 2.1 Task B: Find and remove sections where text length < 50 chars,
as these are typically parsing artifacts (amendment references, footnotes).

Usage:
    uv run python scripts/clean_noisy_sections.py
"""

import asyncio
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table
from sqlalchemy import func, select, text

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import LawSectionRow, async_session, engine  # noqa: E402

console = Console()

MIN_TEXT_LENGTH = 50


async def find_short_sections() -> list[tuple[int, str, str, str]]:
    """Find sections with text shorter than MIN_TEXT_LENGTH."""
    async with async_session() as session:
        stmt = (
            select(
                LawSectionRow.id,
                LawSectionRow.law_id,
                LawSectionRow.section_label,
                LawSectionRow.text,
            )
            .where(func.length(LawSectionRow.text) < MIN_TEXT_LENGTH)
            .order_by(LawSectionRow.law_id, LawSectionRow.section_num)
        )
        result = await session.execute(stmt)
        return [(r.id, r.law_id, r.section_label, r.text) for r in result]


async def delete_sections(section_ids: list[int]) -> int:
    """Delete sections by ID."""
    if not section_ids:
        return 0

    async with async_session() as session:
        result = await session.execute(
            text("DELETE FROM law_sections WHERE id = ANY(:ids)"),
            {"ids": section_ids},
        )
        await session.commit()
        return result.rowcount


async def main() -> None:
    """Find and remove noisy sections."""
    console.rule("[bold blue]Phase 2.1 — Clean Noisy Sections[/bold blue]")

    # Step 1: Find short sections
    console.log(f"Finding sections with text < {MIN_TEXT_LENGTH} chars...")
    short_sections = await find_short_sections()

    if not short_sections:
        console.log("[green]No noisy sections found!")
        await engine.dispose()
        return

    console.log(f"[yellow]Found {len(short_sections)} noisy sections:")

    # Display them
    table = Table(title=f"Sections with text < {MIN_TEXT_LENGTH} chars")
    table.add_column("ID", style="dim", justify="right")
    table.add_column("law_id", style="cyan")
    table.add_column("section", style="white")
    table.add_column("text", style="dim", max_width=60)
    table.add_column("len", style="red", justify="right")

    for row_id, law_id, section_label, section_text in short_sections:
        table.add_row(
            str(row_id),
            law_id,
            section_label,
            section_text[:60],
            str(len(section_text)),
        )

    console.print(table)

    # Step 2: Delete them
    section_ids = [row_id for row_id, _, _, _ in short_sections]
    deleted = await delete_sections(section_ids)
    console.log(f"[green]Removed {deleted} noisy sections from database")

    # Step 3: Show per-law breakdown
    per_law: dict[str, int] = {}
    for _, law_id, _, _ in short_sections:
        per_law[law_id] = per_law.get(law_id, 0) + 1
    for law_id, count in sorted(per_law.items()):
        console.log(f"  {law_id}: {count} removed")

    # Step 4: Show remaining counts
    async with async_session() as session:
        total = await session.scalar(select(func.count(LawSectionRow.id)))
    console.log(f"\n[green]Remaining sections in database: {total}")

    await engine.dispose()
    console.rule("[bold green]Cleaning Complete[/bold green]")


if __name__ == "__main__":
    asyncio.run(main())
