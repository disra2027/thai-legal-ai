"""CLI test script for the hybrid retrieval pipeline.

Usage:
    uv run python scripts/test_retrieval.py "ถ้าถูกเลิกจ้างไม่เป็นธรรม ทำอย่างไร"
    uv run python scripts/test_retrieval.py "โดนขโมยของ แจ้งความได้ไหม"
    uv run python scripts/test_retrieval.py --top-k 10 "ภาษีเงินได้"
"""

import asyncio
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Ensure project root is on path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import engine  # noqa: E402
from app.retrieval import hybrid_retrieve  # noqa: E402

console = Console()


def parse_args() -> tuple[str, int]:
    """Parse CLI arguments: query string and optional --top-k."""
    args = sys.argv[1:]
    top_k = 5

    if not args:
        console.print("[red]Usage: uv run python scripts/test_retrieval.py <query>[/red]")
        console.print('[dim]Example: uv run python scripts/test_retrieval.py "ลักทรัพย์"[/dim]')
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

    query = " ".join(args)
    return query, top_k


def display_results(query: str, result: object, top_k: int) -> None:
    """Display retrieval results in a rich table."""
    # result is a RetrievalResult
    from app.retrieval import RetrievalResult

    assert isinstance(result, RetrievalResult)

    console.print()
    console.print(
        Panel(
            f"[bold]{query}[/bold]",
            title="Query",
            border_style="blue",
        )
    )

    console.print(
        f"  Vector candidates: [cyan]{result.vector_candidates}[/cyan] | "
        f"Text candidates: [cyan]{result.text_candidates}[/cyan] | "
        f"Latency: [green]{result.elapsed_ms:.0f}ms[/green]"
    )
    console.print()

    if not result.results:
        console.print("[yellow]No results found.[/yellow]")
        return

    table = Table(
        title=f"Top {top_k} Results (Hybrid RRF)",
        show_lines=True,
        expand=True,
    )
    table.add_column("#", style="bold", width=3, justify="center")
    table.add_column("Law", style="cyan", max_width=30, no_wrap=True)
    table.add_column("Section", style="white", width=12)
    table.add_column("Text", style="dim", ratio=1)
    table.add_column("Score", style="green", width=8, justify="right")

    for i, section in enumerate(result.results, start=1):
        # Truncate long text for display
        display_text = section.text
        if len(display_text) > 200:
            display_text = display_text[:200] + "..."

        table.add_row(
            str(i),
            section.law_name,
            section.section_label,
            display_text,
            f"{section.score:.6f}",
        )

    console.print(table)
    console.print()


async def main() -> None:
    """Run a single retrieval query from CLI args."""
    query, top_k = parse_args()

    console.rule("[bold blue]Day 4 — Hybrid Retrieval Test[/bold blue]")

    result = await hybrid_retrieve(query, top_k=top_k)
    display_results(query, result, top_k)

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
