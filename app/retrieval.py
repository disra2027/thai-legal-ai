"""Hybrid retrieval pipeline: vector + text search with RRF fusion.

Day 4 — combines pgvector cosine similarity with trigram text search,
merges results via Reciprocal Rank Fusion (RRF), and returns top-k.
"""

import asyncio
import time
from typing import Annotated

from pydantic import BaseModel, Field
from rich.console import Console
from sentence_transformers import SentenceTransformer
from sqlalchemy import text

from app.config import settings
from app.database import async_session

console = Console()

# ---------------------------------------------------------------------------
# Pydantic result models
# ---------------------------------------------------------------------------


class RetrievedSection(BaseModel):
    """A single law section returned by the retrieval pipeline."""

    law_name: str
    section_label: str
    text: str
    source_url: str
    score: Annotated[float, Field(ge=0.0, description="RRF relevance score")]


class RetrievalResult(BaseModel):
    """Full result from the hybrid retrieval pipeline."""

    query: str
    results: list[RetrievedSection]
    vector_candidates: int
    text_candidates: int
    elapsed_ms: Annotated[float, Field(ge=0.0)]


# ---------------------------------------------------------------------------
# Singleton embedding model
# ---------------------------------------------------------------------------

_model: SentenceTransformer | None = None


def get_embedding_model() -> SentenceTransformer:
    """Load the embedding model once and cache it (singleton)."""
    global _model  # noqa: PLW0603
    if _model is None:
        console.log(
            f"Loading embedding model [cyan]{settings.embedding_model}[/cyan] "
            f"on [cyan]{settings.embedding_device}[/cyan]..."
        )
        start = time.time()
        _model = SentenceTransformer(
            settings.embedding_model, device=settings.embedding_device
        )
        console.log(f"[green]Model loaded in {time.time() - start:.1f}s[/green]")
    return _model


def encode_query(query: str) -> list[float]:
    """Encode a query string into an embedding vector.

    Uses "query: " prefix per E5 convention.
    """
    model = get_embedding_model()
    vec = model.encode(
        [f"query: {query}"], normalize_embeddings=True, show_progress_bar=False
    )
    return vec[0].tolist()


# ---------------------------------------------------------------------------
# Vector search (cosine similarity via pgvector)
# ---------------------------------------------------------------------------

_VECTOR_SQL = text("""
    SELECT id, law_name, section_label, text, source_url,
           1 - (embedding <=> CAST(:vec AS vector)) AS cosine_sim
    FROM law_sections
    WHERE embedding IS NOT NULL
    ORDER BY embedding <=> CAST(:vec AS vector)
    LIMIT :k
""")


async def vector_search(
    query_vec: list[float], top_k: int = 20
) -> list[tuple[int, str, str, str, str, float]]:
    """Retrieve top_k sections by cosine similarity."""
    vec_str = "[" + ",".join(f"{v:.8f}" for v in query_vec) + "]"
    async with async_session() as session:
        result = await session.execute(_VECTOR_SQL, {"vec": vec_str, "k": top_k})
        return [
            (r.id, r.law_name, r.section_label, r.text, r.source_url, r.cosine_sim)
            for r in result
        ]


# ---------------------------------------------------------------------------
# Text search (ILIKE + trigram scoring via GIN index)
# ---------------------------------------------------------------------------

# Thai trigram similarity scores are very low (max ~0.24), so the `%`
# operator (default threshold 0.3) returns nothing. Instead, use ILIKE
# for filtering and similarity() for ranking — the GIN trigram index
# still accelerates the ILIKE pattern matching.
_TEXT_SQL = text("""
    SELECT id, law_name, section_label, text, source_url,
           similarity(text, :query) AS trgm_sim
    FROM law_sections
    WHERE text ILIKE '%' || :query || '%'
    ORDER BY trgm_sim DESC
    LIMIT :k
""")


async def text_search(
    query: str, top_k: int = 20
) -> list[tuple[int, str, str, str, str, float]]:
    """Retrieve top_k sections by text match (ILIKE) ranked by trigram similarity."""
    async with async_session() as session:
        result = await session.execute(_TEXT_SQL, {"query": query, "k": top_k})
        return [
            (r.id, r.law_name, r.section_label, r.text, r.source_url, r.trgm_sim)
            for r in result
        ]


# ---------------------------------------------------------------------------
# Reciprocal Rank Fusion (RRF)
# ---------------------------------------------------------------------------

RRF_K = 60  # Standard RRF constant


def reciprocal_rank_fusion(
    vector_results: list[tuple[int, str, str, str, str, float]],
    text_results: list[tuple[int, str, str, str, str, float]],
    k: int = RRF_K,
) -> list[tuple[int, str, str, str, str, float]]:
    """Merge two ranked lists using Reciprocal Rank Fusion.

    RRF score = sum of 1/(k + rank) for each list the doc appears in.
    k=60 is the standard constant from the original RRF paper.
    """
    # id -> (law_name, section_label, text, source_url, rrf_score)
    scores: dict[int, tuple[str, str, str, str, float]] = {}

    for rank, (doc_id, law_name, section_label, txt, url, _sim) in enumerate(
        vector_results, start=1
    ):
        rrf = 1.0 / (k + rank)
        if doc_id in scores:
            old = scores[doc_id]
            scores[doc_id] = (old[0], old[1], old[2], old[3], old[4] + rrf)
        else:
            scores[doc_id] = (law_name, section_label, txt, url, rrf)

    for rank, (doc_id, law_name, section_label, txt, url, _sim) in enumerate(
        text_results, start=1
    ):
        rrf = 1.0 / (k + rank)
        if doc_id in scores:
            old = scores[doc_id]
            scores[doc_id] = (old[0], old[1], old[2], old[3], old[4] + rrf)
        else:
            scores[doc_id] = (law_name, section_label, txt, url, rrf)

    # Sort by RRF score descending
    merged = [
        (doc_id, data[0], data[1], data[2], data[3], data[4])
        for doc_id, data in scores.items()
    ]
    merged.sort(key=lambda x: x[5], reverse=True)
    return merged


# ---------------------------------------------------------------------------
# Reranker (placeholder)
# ---------------------------------------------------------------------------

# TODO: Add cross-encoder reranker (e.g. BGE-reranker-v2-m3) in Phase 2.
# Current approach: use RRF score as final ranking.
# The reranker would take (query, passage) pairs and produce a relevance
# score, improving precision at the cost of latency (~100-300ms on CPU).


def rerank(
    _query: str,
    candidates: list[tuple[int, str, str, str, str, float]],
    top_k: int = 5,
) -> list[tuple[int, str, str, str, str, float]]:
    """Rerank candidates — currently a no-op passthrough.

    TODO(Phase 2): Replace with cross-encoder reranker for better precision.
    """
    return candidates[:top_k]


# ---------------------------------------------------------------------------
# Main retrieval entry point
# ---------------------------------------------------------------------------


async def hybrid_retrieve(
    query: str,
    top_k: int = 5,
    vector_candidates: int = 20,
    text_candidates: int = 20,
) -> RetrievalResult:
    """Run the full hybrid retrieval pipeline.

    1. Encode query with E5 model
    2. Vector search (cosine similarity, pgvector)
    3. Text search (trigram, GIN index)
    4. Merge via Reciprocal Rank Fusion (k=60)
    5. Rerank (no-op for now) and return top_k
    """
    start = time.time()

    # Step 1: Encode query
    query_vec = encode_query(query)

    # Step 2-3: Run vector and text search concurrently
    vec_results, txt_results = await asyncio.gather(
        vector_search(query_vec, top_k=vector_candidates),
        text_search(query, top_k=text_candidates),
    )

    console.log(
        f"Vector: {len(vec_results)} hits | "
        f"Text: {len(txt_results)} hits"
    )

    # Step 4: Merge via RRF
    merged = reciprocal_rank_fusion(vec_results, txt_results)

    # Step 5: Rerank (currently passthrough) and take top_k
    final = rerank(query, merged, top_k=top_k)

    elapsed_ms = (time.time() - start) * 1000

    results = [
        RetrievedSection(
            law_name=law_name,
            section_label=section_label,
            text=text,
            source_url=url,
            score=round(score, 6),
        )
        for _doc_id, law_name, section_label, text, url, score in final
    ]

    return RetrievalResult(
        query=query,
        results=results,
        vector_candidates=len(vec_results),
        text_candidates=len(txt_results),
        elapsed_ms=round(elapsed_ms, 1),
    )
