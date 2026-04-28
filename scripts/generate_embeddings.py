"""Generate embeddings for all law sections and store in PostgreSQL.

Usage:
    uv run python scripts/generate_embeddings.py

Loads the embedding model (multilingual-e5-small by default),
reads sections with NULL embeddings, generates vectors in batches,
and updates the embedding column. Idempotent — safe to re-run.

After embedding, creates an IVFFlat index for approximate nearest
neighbor search and runs a sample similarity query to verify.
"""

import asyncio
import sys
import time
from pathlib import Path

import numpy as np
from rich.console import Console
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)
from rich.table import Table
from sentence_transformers import SentenceTransformer
from sqlalchemy import func, select, text

# Ensure project root is on path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings  # noqa: E402
from app.database import LawSectionRow, async_session, engine  # noqa: E402

console = Console()

BATCH_SIZE = 32
COMMIT_EVERY = 100


def _build_embedding_text(row: LawSectionRow) -> str:
    """Build the text to embed for a law section.

    BGE-M3: no prefix needed. E5: needs "passage: " prefix.
    Detect model family and apply prefix accordingly.
    """
    parts: list[str] = [row.law_name, row.section_label]
    if row.chapter:
        parts.append(row.chapter)
    if row.heading:
        parts.append(row.heading)
    parts.append(row.text)
    text = " — ".join(parts)
    # E5 models need prefix, BGE-M3 does not
    if "e5" in settings.embedding_model.lower():
        return "passage: " + text
    return text


async def fetch_null_embedding_rows() -> list[tuple[int, str]]:
    """Fetch (id, text) for all rows where embedding IS NULL."""
    async with async_session() as session:
        stmt = (
            select(LawSectionRow)
            .where(LawSectionRow.embedding.is_(None))
            .order_by(LawSectionRow.id)
        )
        result = await session.execute(stmt)
        rows = result.scalars().all()
        return [(row.id, _build_embedding_text(row)) for row in rows]


async def update_embeddings(id_vec_pairs: list[tuple[int, list[float]]]) -> int:
    """Batch-update embedding column for given (id, vector) pairs.

    Commits every COMMIT_EVERY rows for durability.
    """
    update_sql = text(
        "UPDATE law_sections SET embedding = :vec WHERE id = :id"
    )
    updated = 0
    async with async_session() as session:
        for row_id, vec in id_vec_pairs:
            # pgvector expects a string like '[0.1,0.2,...]'
            vec_str = "[" + ",".join(f"{v:.8f}" for v in vec) + "]"
            await session.execute(update_sql, {"id": row_id, "vec": vec_str})
            updated += 1
            if updated % COMMIT_EVERY == 0:
                await session.commit()
        # Final commit for remaining rows
        await session.commit()
    return updated


async def create_ivfflat_index() -> None:
    """Create IVFFlat index for approximate nearest neighbor search.

    IVFFlat requires existing data in the table to build centroids.
    nlists = sqrt(total_rows) is a good heuristic.
    """
    async with async_session() as session:
        total = await session.scalar(
            select(func.count(LawSectionRow.id)).where(
                LawSectionRow.embedding.is_not(None)
            )
        )
    if not total or total == 0:
        console.log("[red]No embeddings found — skipping index creation[/red]")
        return

    # sqrt(n) centroids, clamped to reasonable range
    nlists = max(10, min(int(total**0.5), 100))
    console.log(f"Creating IVFFlat index with nlists={nlists} ({total} vectors)")

    async with engine.begin() as conn:
        await conn.execute(text("DROP INDEX IF EXISTS idx_law_sections_embedding_ivfflat"))
        await conn.execute(
            text(
                f"CREATE INDEX idx_law_sections_embedding_ivfflat "
                f"ON law_sections USING ivfflat (embedding vector_cosine_ops) "
                f"WITH (lists = {nlists})"
            )
        )
    console.log("[green]IVFFlat index created[/green]")


async def similarity_search(
    query_vec: list[float], top_k: int = 5
) -> list[tuple[str, str, str, float]]:
    """Find top_k most similar sections using cosine distance."""
    vec_str = "[" + ",".join(f"{v:.8f}" for v in query_vec) + "]"
    sql = text(
        """
        SELECT law_name, section_label, LEFT(text, 120) AS snippet,
               1 - (embedding <=> CAST(:vec AS vector)) AS cosine_sim
        FROM law_sections
        WHERE embedding IS NOT NULL
        ORDER BY embedding <=> CAST(:vec AS vector)
        LIMIT :k
        """
    )
    async with async_session() as session:
        result = await session.execute(sql, {"vec": vec_str, "k": top_k})
        return [(r.law_name, r.section_label, r.snippet, r.cosine_sim) for r in result]


def load_model() -> SentenceTransformer:
    """Load the embedding model from settings."""
    console.log(
        f"Loading model [cyan]{settings.embedding_model}[/cyan] "
        f"on device=[cyan]{settings.embedding_device}[/cyan]"
    )
    start = time.time()
    model = SentenceTransformer(
        settings.embedding_model, device=settings.embedding_device
    )
    elapsed = time.time() - start
    console.log(f"[green]Model loaded in {elapsed:.1f}s[/green]")
    return model


async def run_sample_search(model: SentenceTransformer) -> None:
    """Run a sample similarity search to verify embeddings work."""
    queries = [
        "จ้างแรงงาน",
        "ลักทรัพย์",
        "สมรส",
    ]

    for query_text in queries:
        # E5 models need "query: " prefix for queries
        vec = model.encode([f"query: {query_text}"])[0].tolist()
        results = await similarity_search(vec, top_k=5)

        table = Table(title=f'Search: "{query_text}"')
        table.add_column("law_name", style="cyan", max_width=30)
        table.add_column("section", style="white")
        table.add_column("snippet", style="dim", max_width=50)
        table.add_column("cosine", style="green", justify="right")

        for law_name, section_label, snippet, cosine_sim in results:
            table.add_row(
                law_name,
                section_label,
                snippet[:50] + "..." if len(snippet) > 50 else snippet,
                f"{cosine_sim:.4f}",
            )
        console.print(table)


async def main() -> None:
    """Main entry point: generate embeddings, create index, verify."""
    console.rule("[bold blue]Day 3 — Generate Embeddings & Index[/bold blue]")

    # Step 1: Load model
    model = load_model()

    # Step 2: Fetch rows needing embeddings
    console.log("Fetching sections with NULL embeddings...")
    rows = await fetch_null_embedding_rows()
    if not rows:
        console.log("[green]All sections already have embeddings![/green]")
    else:
        console.log(f"Found {len(rows)} sections to embed")

        # Step 3: Generate embeddings in batches
        all_pairs: list[tuple[int, list[float]]] = []
        texts = [text for _, text in rows]
        ids = [row_id for row_id, _ in rows]

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            MofNCompleteColumn(),
            TimeElapsedColumn(),
            TimeRemainingColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("Embedding", total=len(texts))
            for i in range(0, len(texts), BATCH_SIZE):
                batch_texts = texts[i : i + BATCH_SIZE]
                batch_ids = ids[i : i + BATCH_SIZE]

                embeddings: np.ndarray = model.encode(
                    batch_texts, show_progress_bar=False, normalize_embeddings=True
                )

                for row_id, vec in zip(batch_ids, embeddings, strict=True):
                    all_pairs.append((row_id, vec.tolist()))

                progress.update(task, advance=len(batch_texts))

        # Step 4: Write embeddings to DB
        console.log("Writing embeddings to PostgreSQL...")
        updated = await update_embeddings(all_pairs)
        console.log(f"[green]Updated {updated} embeddings[/green]")

    # Step 5: Verify counts
    async with async_session() as session:
        total = await session.scalar(select(func.count(LawSectionRow.id)))
        with_emb = await session.scalar(
            select(func.count(LawSectionRow.id)).where(
                LawSectionRow.embedding.is_not(None)
            )
        )
    console.log(f"Total sections: {total} | With embeddings: {with_emb}")

    # Step 6: Create IVFFlat index
    console.rule("[bold blue]Creating IVFFlat Index[/bold blue]")
    await create_ivfflat_index()

    # Step 7: Sample similarity search
    console.rule("[bold blue]Sample Similarity Search[/bold blue]")
    await run_sample_search(model)

    await engine.dispose()
    console.rule("[bold green]Day 3 Complete[/bold green]")


if __name__ == "__main__":
    asyncio.run(main())
