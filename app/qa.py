"""QA orchestrator — ties retrieval + LLM together.

This is the main entry point for answering Thai legal questions.
It runs the hybrid retrieval pipeline, then generates an answer
via LLM (or template fallback if no LLM is configured).
"""

from rich.console import Console

from app.llm import QAResponse, generate_answer, template_response
from app.retrieval import hybrid_retrieve

console = Console()

# ---------------------------------------------------------------------------
# Default retrieval parameters
# ---------------------------------------------------------------------------

DEFAULT_TOP_K = 5
DEFAULT_VECTOR_CANDIDATES = 20
DEFAULT_TEXT_CANDIDATES = 20


# ---------------------------------------------------------------------------
# Main orchestrator
# ---------------------------------------------------------------------------


async def ask(
    question: str,
    *,
    top_k: int = DEFAULT_TOP_K,
    use_llm: bool = True,
) -> QAResponse:
    """Answer a Thai legal question end-to-end.

    Pipeline:
        1. Hybrid retrieval (vector + text + RRF)
        2. Generate answer via LLM or template fallback

    Args:
        question: The user's question in Thai.
        top_k: Number of law sections to retrieve.
        use_llm: If False, skip LLM and use template fallback directly.

    Returns:
        QAResponse with answer, citations, and disclaimer.
    """
    console.log(f"[bold]Question:[/bold] {question}")

    # Step 1: Retrieve relevant law sections
    retrieval = await hybrid_retrieve(
        query=question,
        top_k=top_k,
        vector_candidates=DEFAULT_VECTOR_CANDIDATES,
        text_candidates=DEFAULT_TEXT_CANDIDATES,
    )

    console.log(
        f"Retrieved [cyan]{len(retrieval.results)}[/cyan] sections "
        f"in [green]{retrieval.elapsed_ms:.0f}ms[/green]"
    )

    # Step 2: Generate answer
    if use_llm:
        response = await generate_answer(question, retrieval)
    else:
        response = template_response(question, retrieval)

    return response
