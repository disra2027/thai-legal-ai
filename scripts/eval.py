"""Evaluation script for Thai Legal AI retrieval pipeline.

Runs a set of sample Thai legal questions through the hybrid retrieval
pipeline and measures whether expected law sections appear in top-5.

Metrics reported:
    - Hit rate (% of questions where expected section is in top-5)
    - MRR (Mean Reciprocal Rank)
    - Per-question breakdown with rich table

Usage:
    uv run python scripts/eval.py
"""

import asyncio
import time

from pydantic import BaseModel
from rich.console import Console
from rich.table import Table

from app.retrieval import hybrid_retrieve

console = Console()

# ---------------------------------------------------------------------------
# Eval question model
# ---------------------------------------------------------------------------


class EvalQuestion(BaseModel):
    """A single evaluation question with expected citation."""

    question: str
    expected_law: str
    expected_section: str
    category: str


# ---------------------------------------------------------------------------
# 20 sample evaluation questions
# ---------------------------------------------------------------------------

EVAL_QUESTIONS: list[EvalQuestion] = [
    # --- ประมวลกฎหมายแพ่งและพาณิชย์ ---
    EvalQuestion(
        question="จ้างแรงงานคืออะไร",
        expected_law="ประมวลกฎหมายแพ่งและพาณิชย์",
        expected_section="มาตรา 575",
        category="แพ่งฯ",
    ),
    EvalQuestion(
        question="สัญญาซื้อขายคืออะไร",
        expected_law="ประมวลกฎหมายแพ่งและพาณิชย์",
        expected_section="มาตรา 453",
        category="แพ่งฯ",
    ),
    EvalQuestion(
        question="สัญญาเช่าทรัพย์คืออะไร",
        expected_law="ประมวลกฎหมายแพ่งและพาณิชย์",
        expected_section="มาตรา 537",
        category="แพ่งฯ",
    ),
    EvalQuestion(
        question="การค้ำประกันคืออะไร",
        expected_law="ประมวลกฎหมายแพ่งและพาณิชย์",
        expected_section="มาตรา 680",
        category="แพ่งฯ",
    ),
    # --- ประมวลกฎหมายอาญา ---
    EvalQuestion(
        question="การกระทำโดยป้องกันตัวคืออะไร",
        expected_law="ประมวลกฎหมายอาญา",
        expected_section="มาตรา 68",
        category="อาญา",
    ),
    EvalQuestion(
        question="ลักทรัพย์มีโทษอย่างไร",
        expected_law="ประมวลกฎหมายอาญา",
        expected_section="มาตรา 334",
        category="อาญา",
    ),
    EvalQuestion(
        question="ฉ้อโกงมีโทษอย่างไร",
        expected_law="ประมวลกฎหมายอาญา",
        expected_section="มาตรา 341",
        category="อาญา",
    ),
    EvalQuestion(
        question="หมิ่นประมาทมีโทษอย่างไร",
        expected_law="ประมวลกฎหมายอาญา",
        expected_section="มาตรา 326",
        category="อาญา",
    ),
    # --- พ.ร.บ.คุ้มครองแรงงาน ---
    EvalQuestion(
        question="ลูกจ้างมีสิทธิ์ลาป่วยกี่วัน",
        expected_law="พระราชบัญญัติคุ้มครองแรงงาน",
        expected_section="มาตรา 32",
        category="คุ้มครองแรงงาน",
    ),
    EvalQuestion(
        question="เวลาทำงานปกติของลูกจ้างคือเท่าไร",
        expected_law="พระราชบัญญัติคุ้มครองแรงงาน",
        expected_section="มาตรา 23",
        category="คุ้มครองแรงงาน",
    ),
    EvalQuestion(
        question="ค่าชดเชยเลิกจ้างมีอัตราเท่าไร",
        expected_law="พระราชบัญญัติคุ้มครองแรงงาน",
        expected_section="มาตรา 118",
        category="คุ้มครองแรงงาน",
    ),
    EvalQuestion(
        question="วันหยุดประจำสัปดาห์ลูกจ้างมีกี่วัน",
        expected_law="พระราชบัญญัติคุ้มครองแรงงาน",
        expected_section="มาตรา 28",
        category="คุ้มครองแรงงาน",
    ),
    # --- พ.ร.บ.คุ้มครองผู้บริโภค ---
    EvalQuestion(
        question="ผู้บริโภคมีสิทธิ์อะไรบ้าง",
        expected_law="พระราชบัญญัติคุ้มครองผู้บริโภค",
        expected_section="มาตรา 4",
        category="คุ้มครองผู้บริโภค",
    ),
    EvalQuestion(
        question="โฆษณาเป็นเท็จมีโทษอย่างไร",
        expected_law="พระราชบัญญัติคุ้มครองผู้บริโภค",
        expected_section="มาตรา 22",
        category="คุ้มครองผู้บริโภค",
    ),
    # --- ประมวลรัษฎากร ---
    EvalQuestion(
        question="ภาษีเงินได้บุคคลธรรมดาคิดจากอะไร",
        expected_law="ประมวลรัษฎากร",
        expected_section="มาตรา 40",
        category="รัษฎากร",
    ),
    EvalQuestion(
        question="อัตราภาษีมูลค่าเพิ่มคือเท่าไร",
        expected_law="ประมวลรัษฎากร",
        expected_section="มาตรา 80",
        category="รัษฎากร",
    ),
    # --- ประมวลกฎหมายที่ดิน ---
    EvalQuestion(
        question="ที่ดินมือเปล่าคืออะไร",
        expected_law="ประมวลกฎหมายที่ดิน",
        expected_section="มาตรา 1",
        category="ที่ดิน",
    ),
    EvalQuestion(
        question="โฉนดที่ดินคืออะไร",
        expected_law="ประมวลกฎหมายที่ดิน",
        expected_section="มาตรา 3",
        category="ที่ดิน",
    ),
    # --- Mixed everyday scenarios ---
    EvalQuestion(
        question="สัญญากู้ยืมเงินต้องทำอย่างไร",
        expected_law="ประมวลกฎหมายแพ่งและพาณิชย์",
        expected_section="มาตรา 653",
        category="แพ่งฯ",
    ),
    EvalQuestion(
        question="ทำร้ายร่างกายผู้อื่นมีโทษอย่างไร",
        expected_law="ประมวลกฎหมายอาญา",
        expected_section="มาตรา 295",
        category="อาญา",
    ),
]


# ---------------------------------------------------------------------------
# Eval logic
# ---------------------------------------------------------------------------


def _check_hit(
    results: list[object],
    expected_section: str,
) -> tuple[bool, int | None]:
    """Check if expected section appears in results.

    Returns (hit, rank) where rank is 1-based or None if not found.
    """
    for i, r in enumerate(results):
        # RetrievedSection has section_label attribute
        section_label: str = getattr(r, "section_label", "")
        if expected_section in section_label:
            return True, i + 1
    return False, None


async def run_eval() -> None:
    """Run all evaluation questions and print metrics."""
    console.rule("[bold blue]Thai Legal AI — Retrieval Evaluation")
    console.log(f"Running {len(EVAL_QUESTIONS)} questions through retrieval pipeline...")

    hits = 0
    reciprocal_ranks: list[float] = []
    per_question: list[dict[str, str | int | float | None]] = []

    total_start = time.time()

    for idx, eq in enumerate(EVAL_QUESTIONS, start=1):
        console.log(f"[{idx}/{len(EVAL_QUESTIONS)}] {eq.question}")

        retrieval = await hybrid_retrieve(
            query=eq.question,
            top_k=5,
            vector_candidates=20,
            text_candidates=20,
        )

        hit, rank = _check_hit(retrieval.results, eq.expected_section)

        if hit and rank is not None:
            hits += 1
            reciprocal_ranks.append(1.0 / rank)
        else:
            reciprocal_ranks.append(0.0)

        # Collect top-5 section labels for display
        top5_labels = [f"{r.law_name} {r.section_label}" for r in retrieval.results[:5]]

        per_question.append(
            {
                "idx": idx,
                "question": eq.question,
                "category": eq.category,
                "expected": f"{eq.expected_law} {eq.expected_section}",
                "hit": "HIT" if hit else "MISS",
                "rank": rank,
                "top5": "\n".join(top5_labels) if top5_labels else "(empty)",
                "elapsed_ms": retrieval.elapsed_ms,
            }
        )

    total_elapsed = time.time() - total_start

    # --- Compute metrics ---
    hit_rate = hits / len(EVAL_QUESTIONS) * 100
    mrr = sum(reciprocal_ranks) / len(reciprocal_ranks)

    # --- Print summary table ---
    console.print()
    console.rule("[bold green]Metrics Summary")

    summary_table = Table(title="Overall Metrics", show_lines=True)
    summary_table.add_column("Metric", style="cyan")
    summary_table.add_column("Value", style="bold")
    summary_table.add_row("Total questions", str(len(EVAL_QUESTIONS)))
    summary_table.add_row("Hits (top-5)", f"{hits}/{len(EVAL_QUESTIONS)}")
    summary_table.add_row("Hit rate", f"{hit_rate:.1f}%")
    summary_table.add_row("MRR", f"{mrr:.4f}")
    summary_table.add_row("Total time", f"{total_elapsed:.1f}s")
    console.print(summary_table)

    # --- Print per-question table ---
    console.print()
    detail_table = Table(title="Per-Question Results", show_lines=True)
    detail_table.add_column("#", style="dim", width=3)
    detail_table.add_column("Category", width=12)
    detail_table.add_column("Question", width=30)
    detail_table.add_column("Expected", width=30)
    detail_table.add_column("Result", width=6)
    detail_table.add_column("Rank", width=5)
    detail_table.add_column("ms", width=7)

    for pq in per_question:
        result_style = "green" if pq["hit"] == "HIT" else "red"
        rank_str = str(pq["rank"]) if pq["rank"] is not None else "-"
        detail_table.add_row(
            str(pq["idx"]),
            str(pq["category"]),
            str(pq["question"]),
            str(pq["expected"]),
            f"[{result_style}]{pq['hit']}[/{result_style}]",
            rank_str,
            f"{pq['elapsed_ms']:.0f}",
        )

    console.print(detail_table)

    # --- Print top-5 for misses ---
    misses = [pq for pq in per_question if pq["hit"] == "MISS"]
    if misses:
        console.print()
        console.rule("[bold yellow]Miss Details (top-5 retrieved)")
        for pq in misses:
            console.print(
                f"\n[bold]Q{pq['idx']}:[/bold] {pq['question']}\n"
                f"  [dim]Expected:[/dim] {pq['expected']}\n"
                f"  [dim]Got:[/dim]\n    {str(pq['top5']).replace(chr(10), chr(10) + '    ')}"
            )

    # --- Pass/fail based on constraints ---
    console.print()
    if hit_rate >= 70:
        console.print(f"[bold green]PASS[/bold green] — Hit rate {hit_rate:.1f}% >= 70% threshold")
    else:
        console.print(f"[bold red]FAIL[/bold red] — Hit rate {hit_rate:.1f}% < 70% threshold")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    asyncio.run(run_eval())
