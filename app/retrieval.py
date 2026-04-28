"""Hybrid retrieval pipeline: vector + text search with RRF fusion.

Day 4 — combines pgvector cosine similarity with trigram text search,
merges results via Reciprocal Rank Fusion (RRF), and returns top-k.
Phase 2.1 Day 2 — BM25-style reranker for near-miss conversion.
"""

import asyncio
import re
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

    E5 models need "query: " prefix. BGE-M3 does not.
    """
    model = get_embedding_model()
    # E5 needs prefix, BGE-M3 does not
    text = f"query: {query}" if "e5" in settings.embedding_model.lower() else query
    vec = model.encode(
        [text], normalize_embeddings=True, show_progress_bar=False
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
# Text search (multi-keyword ILIKE with match scoring)
# ---------------------------------------------------------------------------

# Thai stopwords to filter out from queries — common particles, pronouns,
# and question words that add noise to keyword search.
THAI_STOPWORDS: frozenset[str] = frozenset({
    "ไหม", "ได้", "คือ", "อะไร", "มี", "ต้อง", "ทำ", "บ้าง",
    "หรือ", "ที่", "ของ", "ใน", "จะ", "ให้", "กับ", "แล้ว", "เป็น",
    "ถ้า", "ไม่", "ยัง", "อยู่", "เรา", "นี้", "ก็", "แต่", "หรือไม่",
    "ว่า", "จาก", "โดย", "มา", "ไป", "เมื่อ", "หรือเปล่า", "อย่างไร",
    "แบบ", "ไหน", "คะ", "ครับ", "ค่ะ", "นะ", "เลย", "ด้วย",
    "และ", "กัน", "ถูก", "แค่", "ดี", "สิ",
    # High-frequency words that add noise to keyword matching
    "คน", "อยาก", "เรื่อง", "ขึ้น", "กี่", "ตอน", "เท่าไหร่",
    "ผิด", "ไหร่", "โดน", "หนัก", "เท่าไร",
})

# Minimum keyword length to avoid single-char noise
MIN_KEYWORD_LENGTH = 2


def extract_keywords(query: str) -> list[str]:
    """Extract search keywords from a Thai query.

    Thai text often lacks spaces between words, so this function:
    1. Strips embedded stopwords from the query text
    2. Splits remaining text on spaces
    3. Each fragment becomes a keyword for ILIKE matching

    Examples:
      "ค่าชดเชยเลิกจ้าง" -> ["ค่าชดเชยเลิกจ้าง"]
      "ละเมิดคืออะไร"    -> ["ละเมิด"]  (คือ, อะไร removed)
      "ค่าชดเชย เลิกจ้าง" -> ["ค่าชดเชย", "เลิกจ้าง"]
    """
    raw = query.strip()

    # Step 1: Remove embedded stopwords (both standalone and inline)
    # Sort by length descending to remove longer stopwords first
    cleaned = raw
    for sw in sorted(THAI_STOPWORDS, key=len, reverse=True):
        cleaned = cleaned.replace(sw, " ")

    # Normalize whitespace
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    keywords: list[str] = []

    # Step 2: Split on spaces and collect meaningful tokens
    tokens = cleaned.split()
    for t in tokens:
        if len(t) >= MIN_KEYWORD_LENGTH and t not in keywords:
            keywords.append(t)

    # Step 3: If original query (minus stopwords) forms a single
    # meaningful term, ensure it's included as-is for exact matching
    if len(keywords) == 0 and len(cleaned) >= MIN_KEYWORD_LENGTH:
        keywords.append(cleaned)

    return keywords


def _build_keyword_sql(num_keywords: int) -> str:
    """Build dynamic SQL for multi-keyword ILIKE search.

    For each keyword, adds a CASE expression that scores 1 if the
    keyword is found via ILIKE. The total match_count is the sum.
    """
    case_parts: list[str] = []
    for i in range(num_keywords):
        case_parts.append(
            f"CASE WHEN text ILIKE '%' || :kw{i} || '%' THEN 1 ELSE 0 END"
        )
    match_expr = " + ".join(case_parts)

    # WHERE clause: at least one keyword must match
    where_parts = [f"text ILIKE '%' || :kw{i} || '%'" for i in range(num_keywords)]
    where_clause = " OR ".join(where_parts)

    return f"""
        SELECT id, law_name, section_label, text, source_url,
               ({match_expr}) AS match_count
        FROM law_sections
        WHERE {where_clause}
        ORDER BY match_count DESC, id
        LIMIT :k
    """


async def text_search(
    query: str, top_k: int = 20
) -> list[tuple[int, str, str, str, str, float]]:
    """Retrieve top_k sections by multi-keyword text match.

    Splits the query into keywords, searches for each via ILIKE,
    and scores sections by number of matching keywords.
    Returns results normalized so max score = 1.0.
    """
    keywords = extract_keywords(query)
    if not keywords:
        return []

    sql_str = _build_keyword_sql(len(keywords))
    params: dict[str, str | int] = {"k": top_k}
    for i, kw in enumerate(keywords):
        params[f"kw{i}"] = kw

    async with async_session() as session:
        result = await session.execute(text(sql_str), params)
        rows = [
            (r.id, r.law_name, r.section_label, r.text, r.source_url, r.match_count)
            for r in result
        ]

    if not rows:
        return []

    # Normalize score: match_count / total_keywords
    max_possible = len(keywords)
    return [
        (row_id, law_name, section_label, txt, url, count / max_possible)
        for row_id, law_name, section_label, txt, url, count in rows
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
# Reranker — multi-signal scoring (CPU-friendly, no extra deps)
# ---------------------------------------------------------------------------

# Boost for candidates that appeared in both vector and text search.
# These have both semantic and keyword relevance — a strong signal.
RERANK_DUAL_SOURCE_BOOST = 0.15

# Boost for candidates where ALL query keywords match (full coverage).
# Partial matches get no boost to avoid noisy keyword displacement.
RERANK_FULL_KEYWORD_BOOST = 0.10

# BM25 hyperparameters for term-frequency scoring
BM25_K1 = 1.5
BM25_B = 0.75


def _bm25_score_section(
    keywords: list[str], section_text: str, *, k1: float = BM25_K1,
    b: float = BM25_B, avg_dl: float = 300.0,
) -> float:
    """Compute a BM25-like relevance score for a single section.

    Uses standard BM25 term-frequency saturation without IDF (we don't have
    corpus-level stats in the reranker — only the top-N candidates).
    """
    text_lower = section_text.lower()
    dl = len(text_lower)
    if dl == 0:
        return 0.0

    score = 0.0
    for kw in keywords:
        tf = text_lower.count(kw.lower())
        if tf == 0:
            continue
        numerator = tf * (k1 + 1)
        denominator = tf + k1 * (1 - b + b * dl / avg_dl)
        score += numerator / denominator

    return score


def _keyword_match_ratio(keywords: list[str], section_text: str) -> float:
    """Fraction of query keywords that appear at least once in the section."""
    if not keywords:
        return 0.0
    text_lower = section_text.lower()
    matched = sum(1 for kw in keywords if kw.lower() in text_lower)
    return matched / len(keywords)


def rerank(
    query: str,
    candidates: list[tuple[int, str, str, str, str, float]],
    top_k: int = 5,
    *,
    dual_source_ids: frozenset[int] | None = None,
) -> list[tuple[int, str, str, str, str, float]]:
    """Rerank candidates using multi-signal scoring.

    Operates on the top-N candidates from hybrid retrieval (after RRF merge).
    Uses conservative boost-only signals to avoid displacing good vector
    results:

    1. **Dual-source boost**: sections found by BOTH vector and text search
       get a boost (they have semantic + keyword relevance).
    2. **Full-keyword boost**: sections matching ALL query keywords get a
       small boost (high precision signal, avoids partial-match noise).
    3. **BM25 tiebreaker**: among sections with similar RRF scores, higher
       BM25 wins — but the weight is tiny to prevent keyword-noise
       displacement.

    Final score = normalized_rrf + dual_boost + full_kw_boost + bm25_micro
    """
    if not candidates:
        return []

    keywords = extract_keywords(query)
    if dual_source_ids is None:
        dual_source_ids = frozenset()

    # Compute average doc length across candidates for BM25
    avg_dl = (
        sum(len(c[3]) for c in candidates) / len(candidates)
        if candidates
        else 300.0
    )

    # Gather scores
    rrf_scores = [c[5] for c in candidates]
    max_rrf = max(rrf_scores) if rrf_scores else 1.0
    if max_rrf == 0:
        max_rrf = 1.0

    bm25_raw = [
        _bm25_score_section(keywords, c[3], avg_dl=avg_dl) if keywords else 0.0
        for c in candidates
    ]
    max_bm25 = max(bm25_raw) if bm25_raw else 1.0
    if max_bm25 == 0:
        max_bm25 = 1.0

    scored: list[tuple[float, int, tuple[int, str, str, str, str, float]]] = []
    for i, candidate in enumerate(candidates):
        doc_id = candidate[0]
        section_text = candidate[3]
        norm_rrf = rrf_scores[i] / max_rrf

        # Signal 1: dual-source boost
        dual_boost = RERANK_DUAL_SOURCE_BOOST if doc_id in dual_source_ids else 0.0

        # Signal 2: high-keyword-coverage boost (at least 75% keywords match)
        kw_ratio = _keyword_match_ratio(keywords, section_text) if keywords else 0.0
        full_kw_boost = RERANK_FULL_KEYWORD_BOOST if kw_ratio >= 0.75 else 0.0

        # Signal 3: BM25 micro-boost (tiebreaker only, 0.03 max)
        bm25_micro = 0.03 * (bm25_raw[i] / max_bm25)

        final = norm_rrf + dual_boost + full_kw_boost + bm25_micro
        scored.append((final, i, candidate))

    scored.sort(key=lambda x: (-x[0], x[1]))

    result: list[tuple[int, str, str, str, str, float]] = []
    for final_score, _idx, (doc_id, law, sec, txt, url, _old_score) in scored[:top_k]:
        result.append((doc_id, law, sec, txt, url, final_score))

    return result


# ---------------------------------------------------------------------------
# Main retrieval entry point
# ---------------------------------------------------------------------------


async def hybrid_retrieve(
    query: str,
    top_k: int = 5,
    vector_candidates: int = 40,
    text_candidates: int = 40,
) -> RetrievalResult:
    """Run the full hybrid retrieval pipeline.

    1. Encode query with E5 model
    2. Vector search (cosine similarity, pgvector)
    3. Text search (trigram, GIN index)
    4. Merge via Reciprocal Rank Fusion (k=60)
    5. BM25-style rerank and return top_k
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

    # Compute dual-source IDs (sections in both vector and text results)
    vec_ids = frozenset(r[0] for r in vec_results)
    txt_ids = frozenset(r[0] for r in txt_results)
    dual_ids = vec_ids & txt_ids

    # Step 5: Multi-signal rerank and take top_k
    final = rerank(query, merged, top_k=top_k, dual_source_ids=dual_ids)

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
