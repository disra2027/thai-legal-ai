"""CLI test for the full QA pipeline (retrieve + generate answer).

Usage:
    uv run python scripts/test_qa.py "ถูกเลิกจ้างไม่เป็นธรรม มีสิทธิอะไรบ้าง"
    uv run python scripts/test_qa.py --no-llm "ลักทรัพย์ มีโทษอะไร"
    uv run python scripts/test_qa.py --top-k 3 "ภาษีเงินได้บุคคลธรรมดา"
"""

import asyncio
import sys
from pathlib import Path

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

# Ensure project root is on path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import engine  # noqa: E402
from app.llm import QAResponse  # noqa: E402
from app.qa import ask  # noqa: E402

console = Console()


def parse_args() -> tuple[str, int, bool]:
    """Parse CLI arguments: query, --top-k, --no-llm."""
    args = sys.argv[1:]
    top_k = 5
    use_llm = True

    if not args:
        console.print("[red]Usage: uv run python scripts/test_qa.py <question>[/red]")
        console.print(
            '[dim]Example: uv run python scripts/test_qa.py "ถูกเลิกจ้างไม่เป็นธรรม มีสิทธิอะไรบ้าง"[/dim]'
        )
        sys.exit(1)

    # Parse --top-k flag
    if "--top-k" in args:
        idx = args.index("--top-k")
        if idx + 1 < len(args):
            top_k = int(args[idx + 1])
            args = args[:idx] + args[idx + 2 :]
        else:
            console.print("[red]--top-k requires a number[/red]")
            sys.exit(1)

    # Parse --no-llm flag
    if "--no-llm" in args:
        use_llm = False
        args.remove("--no-llm")

    query = " ".join(args)
    return query, top_k, use_llm


def display_response(response: QAResponse) -> None:
    """Display the QA response with rich formatting."""
    # Header
    console.print()
    console.print(
        Panel(
            f"[bold]{response.question}[/bold]",
            title="Question",
            border_style="blue",
        )
    )

    # Answer
    console.print()
    mode = "[green]LLM[/green]" if response.llm_used else "[yellow]Template[/yellow]"
    console.print(f"  Mode: {mode} | Retrieval: [cyan]{response.retrieval_ms:.0f}ms[/cyan]")
    console.print()

    console.print(
        Panel(
            Markdown(response.answer),
            title="Answer",
            border_style="green",
        )
    )

    # Citations
    if response.citations:
        console.print()
        console.print("[bold]Citations:[/bold]")
        for i, c in enumerate(response.citations, start=1):
            console.print(f"  [{i}] [cyan]{c.law_name}[/cyan] {c.section_label}")
            console.print(f"      {c.text_snippet}...")
            console.print(f"      [dim]{c.source_url}[/dim]")
        console.print()

    # Disclaimer
    console.print(
        Panel(
            response.disclaimer,
            title="Disclaimer",
            border_style="red",
        )
    )
    console.print()


async def main() -> None:
    """Run the full QA pipeline from CLI."""
    query, top_k, use_llm = parse_args()

    console.rule("[bold blue]Day 5 — End-to-End QA Test[/bold blue]")

    response = await ask(
        question=query,
        top_k=top_k,
        use_llm=use_llm,
    )

    display_response(response)

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
