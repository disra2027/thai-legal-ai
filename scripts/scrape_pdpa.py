"""Re-scrape the correct PDPA law (พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล พ.ศ. 2562).

Phase 2.1 Task A: The original PDPA scrape returned the wrong law
(การประเมินราคาทรัพย์สิน instead of คุ้มครองข้อมูลส่วนบุคคล).
This script fetches the correct law via Playwright and overwrites
data/parsed/pdpa.jsonl.

Usage:
    uv run python scripts/scrape_pdpa.py
"""

import asyncio
import json
import re
import sys
from datetime import date
from pathlib import Path

from playwright.async_api import async_playwright
from rich.console import Console

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings  # noqa: E402

console = Console()

# Correct PDPA encTimelineID from OCS search API
PDPA_ENC_TIMELINE_ID = "RnVUTE4zOWxlNzExbDlEQjRwRCtrUT09"
PDPA_URL = f"https://searchlaw.ocs.go.th/council-of-state/#/public/doc/{PDPA_ENC_TIMELINE_ID}"

THAI_DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")

LAW_ID = "pdpa"
LAW_NAME = "พระราชบัญญัติคุ้มครองข้อมูลส่วนบุคคล พ.ศ. 2562"

OUTPUT_PATH = Path(__file__).resolve().parent.parent / "data" / "parsed" / "pdpa.jsonl"


async def scrape_pdpa_sections() -> list[dict[str, object]]:
    """Scrape PDPA sections from OCS via Playwright."""
    console.log(f"[blue]Navigating to {PDPA_URL}")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        await page.goto(PDPA_URL, wait_until="networkidle", timeout=60000)
        # Wait for dynamic content to render
        await page.wait_for_timeout(5000)

        preview_els = page.locator(".preview-html")
        total_els = await preview_els.count()
        console.log(f"Found {total_els} preview-html elements")

        sections: list[dict[str, object]] = []

        for i in range(total_els):
            text = (await preview_els.nth(i).inner_text()).strip()

            # Only process elements that start with มาตรา + number
            match = re.match(r"มาตรา\s*([๐-๙0-9]+(?:/[๐-๙0-9]+)?)", text)
            if not match:
                continue

            num_str = match.group(1).translate(THAI_DIGITS)
            if "/" in num_str:
                section_num = int(num_str.split("/")[0])
            else:
                section_num = int(num_str)

            # Remove footnote markers like [1], [2]
            clean_text = re.sub(r"\[\d+\]", "", text)
            # Normalize whitespace
            clean_text = re.sub(r"\s+", " ", clean_text).strip()

            section = {
                "law_id": LAW_ID,
                "law_name": LAW_NAME,
                "section_num": section_num,
                "section_label": f"มาตรา {section_num}",
                "text": clean_text,
                "paragraphs": _split_paragraphs(clean_text),
                "source_url": PDPA_URL,
                "scraped_at": str(date.today()),
            }
            sections.append(section)

        await browser.close()

    return sections


def _split_paragraphs(text: str) -> list[str]:
    """Split law text into paragraphs."""
    # Remove the มาตรา prefix
    content = re.sub(r"^มาตรา\s+[๐-๙0-9]+\s*", "", text).strip()
    if not content:
        return []
    return [content]


async def delete_old_pdpa_rows() -> int:
    """Delete existing PDPA rows from the database."""
    from sqlalchemy import text as sql_text

    from app.database import async_session

    async with async_session() as session:
        result = await session.execute(
            sql_text("DELETE FROM law_sections WHERE law_id = :law_id"),
            {"law_id": LAW_ID},
        )
        await session.commit()
        deleted = result.rowcount
    return deleted


async def load_pdpa_sections(sections: list[dict[str, object]]) -> int:
    """Load PDPA sections into the database."""
    from datetime import date as date_cls

    from sqlalchemy import text as sql_text

    from app.database import async_session

    upsert_sql = sql_text("""
        INSERT INTO law_sections (
            law_id, law_name, section_num, section_label,
            book, title, chapter, division,
            heading, text, paragraphs,
            source_url, scraped_at, last_amended
        ) VALUES (
            :law_id, :law_name, :section_num, :section_label,
            :book, :title, :chapter, :division,
            :heading, :text, :paragraphs,
            :source_url, :scraped_at, :last_amended
        )
        ON CONFLICT (law_id, section_num)
        DO UPDATE SET
            law_name = EXCLUDED.law_name,
            section_label = EXCLUDED.section_label,
            text = EXCLUDED.text,
            paragraphs = EXCLUDED.paragraphs,
            source_url = EXCLUDED.source_url,
            scraped_at = EXCLUDED.scraped_at,
            embedding = NULL
    """)

    count = 0
    async with async_session() as session:
        for data in sections:
            await session.execute(upsert_sql, {
                "law_id": data["law_id"],
                "law_name": data["law_name"],
                "section_num": data["section_num"],
                "section_label": data["section_label"],
                "book": None,
                "title": None,
                "chapter": None,
                "division": None,
                "heading": None,
                "text": data["text"],
                "paragraphs": data.get("paragraphs", []),
                "source_url": data["source_url"],
                "scraped_at": date_cls.fromisoformat(str(data["scraped_at"])),
                "last_amended": None,
            })
            count += 1
        await session.commit()

    return count


async def regenerate_pdpa_embeddings() -> int:
    """Re-generate embeddings for PDPA sections (sets them to NULL first)."""
    from sqlalchemy import text as sql_text

    from app.database import async_session

    # Embeddings were set to NULL in the upsert, so just count
    async with async_session() as session:
        result = await session.execute(
            sql_text(
                "SELECT COUNT(*) FROM law_sections "
                "WHERE law_id = :law_id AND embedding IS NULL"
            ),
            {"law_id": LAW_ID},
        )
        null_count = result.scalar()

    return null_count or 0


async def main() -> None:
    """Main entry point: scrape, save, reload, re-embed."""
    console.rule("[bold blue]Phase 2.1 — Fix PDPA Data[/bold blue]")

    # Step 1: Scrape correct PDPA law
    console.log("[blue]Step 1: Scraping correct PDPA law via Playwright...")
    sections = await scrape_pdpa_sections()
    console.log(f"[green]Scraped {len(sections)} sections")

    # Verify it's the correct law
    if sections:
        first_text = sections[0]["text"]
        if "คุ้มครองข้อมูลส่วนบุคคล" in str(first_text):
            console.log("[green]Verified: correct PDPA law!")
        else:
            console.log(f"[red]WARNING: First section doesn't mention PDPA: {first_text}")
            return

    # Step 2: Save to JSONL (overwrite)
    console.log("[blue]Step 2: Saving to data/parsed/pdpa.jsonl...")
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        for section in sections:
            f.write(json.dumps(section, ensure_ascii=False) + "\n")
    console.log(f"[green]Saved {len(sections)} sections to {OUTPUT_PATH}")

    # Step 3: Delete old PDPA rows from DB
    console.log("[blue]Step 3: Deleting old PDPA rows from database...")
    deleted = await delete_old_pdpa_rows()
    console.log(f"[green]Deleted {deleted} old PDPA rows")

    # Step 4: Load correct sections into DB
    console.log("[blue]Step 4: Loading correct PDPA sections into database...")
    loaded = await load_pdpa_sections(sections)
    console.log(f"[green]Loaded {loaded} PDPA sections")

    # Step 5: Check embedding status
    null_count = await regenerate_pdpa_embeddings()
    console.log(f"[yellow]{null_count} PDPA sections need embeddings (will be generated separately)")

    from app.database import engine
    await engine.dispose()

    console.rule("[bold green]PDPA Fix Complete[/bold green]")


if __name__ == "__main__":
    asyncio.run(main())
