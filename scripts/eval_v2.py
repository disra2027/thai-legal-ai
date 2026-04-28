"""Phase 2.0 evaluation — run eval_v2.jsonl through retrieval pipeline."""

import asyncio
import json
import re
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.retrieval import hybrid_retrieve  # noqa: E402

console = Console()

EVAL_PATH = Path("data/eval/eval_v2.jsonl")
RESULTS_PATH = Path("data/eval/results_v2_baseline.jsonl")
DIAGNOSTIC_PATH = Path("data/eval/diagnostic_report.jsonl")

THAI_DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")

# Map law_name patterns to law_id
LAW_NAME_MAP = {
    "แพ่งและพาณิชย์": "civil_commercial",
    "อาญา": "criminal",
    "วิธีพิจารณาความแพ่ง": "civil_procedure",
    "วิธีพิจารณาความอาญา": "criminal_procedure",
    "รัษฎากร": "revenue",
    "ที่ดิน": "land",
    "ยาเสพติด": "narcotics",
    "คุ้มครองแรงงาน": "labor_protection",
    "คุ้มครองผู้บริโภค": "consumer_protection",
    "ข้อสัญญาที่ไม่เป็นธรรม": "unfair_contract",
    "การเช่าที่ดิน": "lease_agriculture",
    "คุ้มครองข้อมูลส่วนบุคคล": "pdpa",
    "การเช่าอสังหาริมทรัพย์": "tenant",
}


def extract_law_id(law_name: str) -> str:
    """Map law_name to law_id."""
    for pattern, law_id in LAW_NAME_MAP.items():
        if pattern in law_name:
            return law_id
    return "unknown"


def extract_section_num(section_label: str) -> int:
    """Extract numeric section number from label like 'มาตรา 575'."""
    match = re.search(r"มาตรา\s+([๐-๙0-9/]+)", section_label)
    if match:
        num_str = match.group(1).translate(THAI_DIGITS).split("/")[0]
        try:
            return int(num_str)
        except ValueError:
            pass
    return -1


def categorize(
    expected_law: str, expected_sections: list[int], retrieved: list[dict],
) -> str:
    """Categorize: hit, near_miss, wrong_law, no_relevant."""
    for r in retrieved:
        if r["section_num"] in expected_sections:
            return "hit"
    if any(r["law_id"] == expected_law for r in retrieved):
        return "near_miss"
    if retrieved:
        return "wrong_law"
    return "no_relevant"


def compute_mrr(expected: list[int], retrieved_nums: list[int]) -> float:
    """Mean Reciprocal Rank."""
    for i, num in enumerate(retrieved_nums):
        if num in expected:
            return 1.0 / (i + 1)
    return 0.0


async def main() -> None:
    """Run eval."""
    console.rule("[bold blue]Phase 2.0 — Eval v2 Baseline[/bold blue]")

    questions = []
    with open(EVAL_PATH) as f:
        for line in f:
            if line.strip():
                questions.append(json.loads(line))
    console.log(f"Loaded {len(questions)} questions")

    results = []
    diagnostics = []
    cat_stats: dict[str, dict[str, int]] = {}
    diff_stats: dict[str, dict[str, int]] = {}

    for i, q in enumerate(questions):
        result = await hybrid_retrieve(q["question"], top_k=5)

        retrieved = []
        for s in result.results:
            retrieved.append({
                "law_id": extract_law_id(s.law_name),
                "law_name": s.law_name,
                "section_num": extract_section_num(s.section_label),
                "section_label": s.section_label,
                "score": s.score,
            })

        bucket = categorize(q["expected_law_id"], q["expected_section_nums"], retrieved)
        nums = [r["section_num"] for r in retrieved]
        mrr = compute_mrr(q["expected_section_nums"], nums)

        results.append({
            "id": q["id"], "question": q["question"],
            "category": q["category"], "difficulty": q["difficulty"],
            "expected": f"{q['expected_law_id']} §{q['expected_section_nums']}",
            "retrieved": retrieved, "bucket": bucket, "mrr": mrr,
        })
        diagnostics.append({
            "id": q["id"], "question": q["question"],
            "category": q["category"], "difficulty": q["difficulty"],
            "bucket": bucket, "mrr": mrr,
            "expected_law_id": q["expected_law_id"],
            "expected_sections": q["expected_section_nums"],
            "got_laws": list({r["law_id"] for r in retrieved}),
            "got_sections": nums,
            "section_gap": [abs(n - e) for n in nums for e in q["expected_section_nums"] if n > 0],
        })

        # Stats
        for key, stats in [(q["category"], cat_stats), (q["difficulty"], diff_stats)]:
            if key not in stats:
                stats[key] = {"total": 0, "hit": 0, "near_miss": 0, "wrong_law": 0, "no_relevant": 0}
            stats[key]["total"] += 1
            stats[key][bucket] += 1

        if (i + 1) % 10 == 0:
            console.log(f"  Processed {i+1}/{len(questions)}")

    # Save
    with open(RESULTS_PATH, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(DIAGNOSTIC_PATH, "w", encoding="utf-8") as f:
        for d in diagnostics:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")

    # Overall
    total = len(results)
    hits = sum(1 for r in results if r["bucket"] == "hit")
    near = sum(1 for r in results if r["bucket"] == "near_miss")
    wrong = sum(1 for r in results if r["bucket"] == "wrong_law")
    avg_mrr = sum(r["mrr"] for r in results) / total

    console.print()
    console.rule("[bold]Overall[/bold]")
    console.print(f"  Hit @5:      {hits}/{total} ({hits/total*100:.1f}%)")
    console.print(f"  Near-miss:   {near}/{total} ({near/total*100:.1f}%)")
    console.print(f"  Wrong-law:   {wrong}/{total} ({wrong/total*100:.1f}%)")
    console.print(f"  MRR:         {avg_mrr:.4f}")

    # Category table
    cat_table = Table(title="Per-Category")
    cat_table.add_column("Category")
    cat_table.add_column("N", justify="right")
    cat_table.add_column("Hit", style="green", justify="right")
    cat_table.add_column("Near", style="yellow", justify="right")
    cat_table.add_column("Wrong", style="red", justify="right")
    cat_table.add_column("Rate", style="bold", justify="right")
    for c in sorted(cat_stats):
        s = cat_stats[c]
        cat_table.add_row(c, str(s["total"]), str(s["hit"]), str(s["near_miss"]),
                          str(s["wrong_law"]), f"{s['hit']/s['total']*100:.0f}%")
    console.print(cat_table)

    # Difficulty table
    diff_table = Table(title="Per-Difficulty")
    diff_table.add_column("Diff")
    diff_table.add_column("N", justify="right")
    diff_table.add_column("Hit", style="green", justify="right")
    diff_table.add_column("Rate", style="bold", justify="right")
    for d in ["easy", "medium", "hard"]:
        if d in diff_stats:
            s = diff_stats[d]
            diff_table.add_row(d, str(s["total"]), str(s["hit"]), f"{s['hit']/s['total']*100:.0f}%")
    console.print(diff_table)

    # Failures
    console.print()
    console.rule("[bold red]Failures[/bold red]")
    for d in diagnostics:
        if d["bucket"] != "hit":
            got = [f"§{n}" for n in d["got_sections"][:3]]
            console.print(
                f"  [{d['bucket']:10s}] {d['id']:5s} {d['category']:10s} "
                f"| {d['question'][:35]:35s} "
                f"| want: {d['expected_law_id']}§{d['expected_sections']} "
                f"| got: {' '.join(got)}"
            )

    console.log(f"\nSaved: {RESULTS_PATH}, {DIAGNOSTIC_PATH}")


if __name__ == "__main__":
    asyncio.run(main())
