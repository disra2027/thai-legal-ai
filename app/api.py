"""FastAPI endpoints for Thai Legal AI.

Provides:
    POST /api/ask  — Answer a Thai legal question
    GET  /health   — Health check
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from rich.console import Console

from app.llm import DISCLAIMER, Citation

console = Console()

# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Thai Legal AI",
    description="Open-source RAG system for Thai legal questions",
    version="0.1.0",
)

# CORS — allow all origins for demo; tighten in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------


class AskRequest(BaseModel):
    """Request body for /api/ask."""

    question: str = Field(min_length=1, max_length=500, description="Legal question in Thai")
    top_k: int = Field(default=5, ge=1, le=20, description="Number of sections to retrieve")
    use_llm: bool = Field(default=True, description="Use LLM (False = template fallback)")


class AskResponse(BaseModel):
    """Response body for /api/ask."""

    answer: str
    citations: list[Citation]
    disclaimer: str = DISCLAIMER
    retrieval_ms: float
    llm_used: bool


class HealthResponse(BaseModel):
    """Response body for /health."""

    status: str = "ok"
    version: str = "0.1.0"


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    return HealthResponse()


@app.post("/api/ask", response_model=AskResponse)
async def ask_question(request: AskRequest) -> AskResponse:
    """Answer a Thai legal question.

    Runs the full pipeline: retrieve relevant law sections,
    generate an answer via LLM or template fallback, and
    return with citations and disclaimer.
    """
    # Lazy import to avoid circular imports and heavy model loading at startup
    from app.qa import ask

    console.log(f"[bold]/api/ask[/bold] question={request.question!r}")

    result = await ask(
        question=request.question,
        top_k=request.top_k,
        use_llm=request.use_llm,
    )

    return AskResponse(
        answer=result.answer,
        citations=result.citations,
        disclaimer=result.disclaimer,
        retrieval_ms=result.retrieval_ms,
        llm_used=result.llm_used,
    )
