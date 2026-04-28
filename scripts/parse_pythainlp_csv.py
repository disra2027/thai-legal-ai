"""Parse PyThaiNLP CSV dataset into LawSection JSONL.

Converts civil-and-commercial-datasets.csv / criminal-datasets.csv
from https://github.com/PyThaiNLP/thai-law into our schema.
"""

import csv
import re
import sys
from datetime import date
from pathlib import Path

from rich.console import Console

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.models import LawSection

console = Console()

# Thai numeral to Arabic numeral mapping
THAI_DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")

# Law metadata
LAW_METADATA: dict[str, dict[str, str]] = {
    "civil_commercial": {
        "law_name": "ประมวลกฎหมายแพ่งและพาณิชย์",
        "source_url": "https://searchlaw.ocs.go.th/council-of-state/#/public/doc/Qko1NGNVa1FhMG9hTTNGcU9sTGxydz09",
    },
    "criminal": {
        "law_name": "ประมวลกฎหมายอาญา",
        "source_url": "https://searchlaw.ocs.go.th/council-of-state/#/public/doc/K2dTMURyaDllOXJVWVZqekY0d2c0dz09",
    },
}

# Hierarchy for ประมวลแพ่งฯ (section ranges → บรรพ/ลักษณะ/หมวด)
CIVIL_COMMERCIAL_HIERARCHY: list[dict[str, str | int]] = [
    # บรรพ 1 หลักทั่วไป (1-193)
    {"start": 1, "end": 14, "book": "บรรพ 1 หลักทั่วไป", "title": "ลักษณะ 1 บทเบ็ดเสร็จทั่วไป", "chapter": None},
    {"start": 15, "end": 37, "book": "บรรพ 1 หลักทั่วไป", "title": "ลักษณะ 2 บุคคล", "chapter": "หมวด 1 บุคคลธรรมดา"},
    {"start": 38, "end": 65, "book": "บรรพ 1 หลักทั่วไป", "title": "ลักษณะ 2 บุคคล", "chapter": "หมวด 1 บุคคลธรรมดา"},
    {"start": 66, "end": 77, "book": "บรรพ 1 หลักทั่วไป", "title": "ลักษณะ 2 บุคคล", "chapter": "หมวด 2 นิติบุคคล"},
    {"start": 78, "end": 109, "book": "บรรพ 1 หลักทั่วไป", "title": "ลักษณะ 2 บุคคล", "chapter": "หมวด 2 นิติบุคคล"},
    {"start": 110, "end": 136, "book": "บรรพ 1 หลักทั่วไป", "title": "ลักษณะ 3 ทรัพย์", "chapter": None},
    {"start": 137, "end": 148, "book": "บรรพ 1 หลักทั่วไป", "title": "ลักษณะ 4 นิติกรรม", "chapter": "หมวด 1 การแสดงเจตนา"},
    {"start": 149, "end": 171, "book": "บรรพ 1 หลักทั่วไป", "title": "ลักษณะ 4 นิติกรรม", "chapter": "หมวด 2 โมฆะกรรมและโมฆียะกรรม"},
    {"start": 172, "end": 179, "book": "บรรพ 1 หลักทั่วไป", "title": "ลักษณะ 4 นิติกรรม", "chapter": "หมวด 3 เงื่อนไขและเงื่อนเวลา"},
    {"start": 180, "end": 193, "book": "บรรพ 1 หลักทั่วไป", "title": "ลักษณะ 5 ระยะเวลา", "chapter": None},
    # บรรพ 2 หนี้ (194-452)
    {"start": 194, "end": 213, "book": "บรรพ 2 หนี้", "title": "ลักษณะ 1 บทเบ็ดเสร็จทั่วไป", "chapter": "หมวด 1 วัตถุแห่งหนี้"},
    {"start": 214, "end": 240, "book": "บรรพ 2 หนี้", "title": "ลักษณะ 1 บทเบ็ดเสร็จทั่วไป", "chapter": "หมวด 2 ผลแห่งหนี้"},
    {"start": 241, "end": 290, "book": "บรรพ 2 หนี้", "title": "ลักษณะ 1 บทเบ็ดเสร็จทั่วไป", "chapter": "หมวด 2 ผลแห่งหนี้"},
    {"start": 291, "end": 313, "book": "บรรพ 2 หนี้", "title": "ลักษณะ 1 บทเบ็ดเสร็จทั่วไป", "chapter": "หมวด 3 ลูกหนี้และเจ้าหนี้หลายคน"},
    {"start": 314, "end": 339, "book": "บรรพ 2 หนี้", "title": "ลักษณะ 1 บทเบ็ดเสร็จทั่วไป", "chapter": "หมวด 4 โอนสิทธิเรียกร้อง"},
    {"start": 340, "end": 375, "book": "บรรพ 2 หนี้", "title": "ลักษณะ 1 บทเบ็ดเสร็จทั่วไป", "chapter": "หมวด 5 ความระงับหนี้"},
    {"start": 376, "end": 394, "book": "บรรพ 2 หนี้", "title": "ลักษณะ 2 สัญญา", "chapter": "หมวด 1 ก่อให้เกิดสัญญา"},
    {"start": 395, "end": 405, "book": "บรรพ 2 หนี้", "title": "ลักษณะ 2 สัญญา", "chapter": "หมวด 2 ผลแห่งสัญญา"},
    {"start": 406, "end": 419, "book": "บรรพ 2 หนี้", "title": "ลักษณะ 2 สัญญา", "chapter": "หมวด 3 มัดจำและเบี้ยปรับ"},
    {"start": 420, "end": 437, "book": "บรรพ 2 หนี้", "title": "ลักษณะ 2 สัญญา", "chapter": "หมวด 4 เลิกสัญญา"},
    {"start": 420, "end": 437, "book": "บรรพ 2 หนี้", "title": "ลักษณะ 3 จัดการงานนอกสั่ง", "chapter": None},
    {"start": 438, "end": 452, "book": "บรรพ 2 หนี้", "title": "ลักษณะ 4 ลาภมิควรได้", "chapter": None},
    {"start": 420, "end": 452, "book": "บรรพ 2 หนี้", "title": "ลักษณะ 5 ละเมิด", "chapter": None},
    # บรรพ 3 onwards — simplified grouping
    {"start": 453, "end": 1297, "book": "บรรพ 3 เอกเทศสัญญา", "title": None, "chapter": None},
    {"start": 1298, "end": 1434, "book": "บรรพ 4 ทรัพย์สิน", "title": None, "chapter": None},
    {"start": 1435, "end": 1598, "book": "บรรพ 5 ครอบครัว", "title": None, "chapter": None},
    {"start": 1599, "end": 1755, "book": "บรรพ 6 มรดก", "title": None, "chapter": None},
]

CRIMINAL_HIERARCHY: list[dict[str, str | int]] = [
    {"start": 1, "end": 106, "book": "ภาค 1 บทบัญญัติทั่วไป", "title": None, "chapter": None},
    {"start": 107, "end": 208, "book": "ภาค 2 ความผิด", "title": None, "chapter": None},
    {"start": 209, "end": 287, "book": "ภาค 2 ความผิด", "title": None, "chapter": None},
    {"start": 288, "end": 398, "book": "ภาค 3 ลหุโทษ", "title": None, "chapter": None},
]


def thai_to_arabic(text: str) -> str:
    """Convert Thai numerals to Arabic."""
    return text.translate(THAI_DIGITS)


def extract_section_num(article: str, text: str) -> int | None:
    """Extract section number from article field or text."""
    # Article field is often just a number
    if article.isdigit():
        return int(article)

    # Try to extract from text: "มาตรา ๕๗๕" or "มาตรา 575"
    match = re.search(r"มาตรา\s+([๐-๙0-9]+)", text)
    if match:
        return int(thai_to_arabic(match.group(1)))

    return None


def get_hierarchy(
    section_num: int, law_id: str
) -> dict[str, str | None]:
    """Get hierarchy (บรรพ/ลักษณะ/หมวด) for a section number."""
    hierarchy_map = {
        "civil_commercial": CIVIL_COMMERCIAL_HIERARCHY,
        "criminal": CRIMINAL_HIERARCHY,
    }

    entries = hierarchy_map.get(law_id, [])
    for entry in entries:
        if entry["start"] <= section_num <= entry["end"]:
            return {
                "book": entry.get("book"),
                "title": entry.get("title"),
                "chapter": entry.get("chapter"),
            }

    return {"book": None, "title": None, "chapter": None}


def split_paragraphs(text: str) -> list[str]:
    """Split Thai law text into วรรค (paragraphs)."""
    # Remove the "มาตรา X" prefix
    text = re.sub(r"^มาตรา\s+[๐-๙0-9]+\s*", "", text).strip()

    # Split on double spaces, newlines, or indentation patterns
    paragraphs = re.split(r"\n\s*\n|\n(?=\s{2,})", text)
    return [p.strip() for p in paragraphs if p.strip()]


def parse_csv(csv_path: Path, law_id: str) -> list[LawSection]:
    """Parse PyThaiNLP CSV into LawSection objects."""
    meta = LAW_METADATA[law_id]
    sections: list[LawSection] = []

    with open(csv_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            article = row["article"].strip()

            # Skip intro sections and non-numbered articles
            if not article.isdigit():
                continue

            text = row["text"].strip()
            if not text:
                continue

            section_num = extract_section_num(article, text)
            if section_num is None:
                console.log(f"[yellow]Skipping: cannot parse section num from '{article}'")
                continue

            # Skip cancelled sections
            is_cancelled = (row.get("is-cancelled") or "").strip()
            if is_cancelled:
                continue

            hierarchy = get_hierarchy(section_num, law_id)
            paragraphs = split_paragraphs(text)

            section = LawSection(
                law_id=law_id,
                law_name=meta["law_name"],
                section_num=section_num,
                section_label=f"มาตรา {section_num}",
                book=hierarchy["book"],
                title=hierarchy["title"],
                chapter=hierarchy["chapter"],
                division=None,
                heading=None,
                text=text,
                paragraphs=paragraphs,
                source_url=meta["source_url"],
                scraped_at=date.today(),
                last_amended=None,
            )
            sections.append(section)

    return sections


def write_jsonl(sections: list[LawSection], output_path: Path) -> None:
    """Write sections to JSONL file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        for section in sections:
            f.write(section.model_dump_json(ensure_ascii=False) + "\n")


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    raw_dir = project_root / "data" / "raw"
    parsed_dir = project_root / "data" / "parsed"

    datasets = [
        ("civil_commercial_pythainlp.csv", "civil_commercial", "civil_commercial.jsonl"),
        ("criminal_pythainlp.csv", "criminal", "criminal.jsonl"),
    ]

    for csv_name, law_id, jsonl_name in datasets:
        csv_path = raw_dir / csv_name
        if not csv_path.exists():
            console.log(f"[red]Not found: {csv_path}")
            continue

        console.log(f"[blue]Parsing {csv_name}...")
        sections = parse_csv(csv_path, law_id)

        # Sort by section number
        sections.sort(key=lambda s: s.section_num)

        output_path = parsed_dir / jsonl_name
        write_jsonl(sections, output_path)

        console.log(
            f"[green]Done: {len(sections)} sections → {output_path}"
        )

        # Print sample
        if sections:
            sample = sections[0]
            console.log(f"[dim]Sample: {sample.section_label}")
            console.log(f"[dim]  book: {sample.book}")
            console.log(f"[dim]  text: {sample.text[:80]}...")


if __name__ == "__main__":
    main()
