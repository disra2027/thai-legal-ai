"""Scrape Thai law metadata and content from ocs.go.th search API.

Uses the public search API at www.ocs.go.th/searchlaw/indexs/list_table_search
to discover laws and extract section-level content.
"""

import asyncio
import json
import re
import sys
from pathlib import Path

import httpx
from rich.console import Console

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings

console = Console()

SEARCH_URL = "https://www.ocs.go.th/searchlaw/indexs/list_table_search"
VIEWER_BASE = "https://searchlaw.ocs.go.th/council-of-state/#/public/doc"

# Thai numeral to Arabic
THAI_DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")

# Rate limit: at least 2 seconds between requests
RATE_LIMIT = max(settings.scraper_rate_limit_seconds, 2.0)


async def search_laws(
    client: httpx.AsyncClient,
    query: str = "",
    law_category: str = "1D",
    page: int = 1,
    per_page: int = 10,
) -> dict:
    """Search for laws using the OCS API."""
    data = {
        "pagination[page]": str(page),
        "pagination[perpage]": str(per_page),
        "query[tab_type]": "law",
        "query[type_view]": "law",
        "query[q]": query,
        "query[topic]": "1",
        "query[content]": "0",
        "query[lawCategoryName]": law_category,
        "query[stateName]": "01,02",
        "query[sort]": "default",
    }

    response = await client.post(
        SEARCH_URL,
        data=data,
        headers={"User-Agent": settings.scraper_user_agent},
    )
    response.raise_for_status()
    return response.json()


async def search_with_content(
    client: httpx.AsyncClient,
    query: str,
    law_category: str = "1B,1C,1D",
    page: int = 1,
    per_page: int = 10,
) -> dict:
    """Search with content matching enabled (returns text snippets)."""
    data = {
        "pagination[page]": str(page),
        "pagination[perpage]": str(per_page),
        "query[tab_type]": "law",
        "query[type_view]": "law",
        "query[q]": query,
        "query[topic]": "1",
        "query[content]": "1",
        "query[sublaw]": "0",
        "query[lawCategoryName]": law_category,
        "query[stateName]": "01,02",
        "query[sort]": "default",
    }

    response = await client.post(
        SEARCH_URL,
        data=data,
        headers={"User-Agent": settings.scraper_user_agent},
    )
    response.raise_for_status()
    return response.json()


def clean_html(text: str) -> str:
    """Remove HTML tags from text."""
    return re.sub(r"<[^>]+>", "", text)


async def list_all_pramuanl(client: httpx.AsyncClient) -> list[dict]:
    """List all ประมวลกฎหมาย (law codes)."""
    result = await search_laws(client, query="", law_category="1D", per_page=20)
    laws = []
    for item in result.get("data", []):
        laws.append({
            "law_code": item["lawCode"],
            "law_name": clean_html(item["lawNameTh"]),
            "enc_timeline_id": item["encTimelineID"],
            "publish_date": item.get("publishDate", ""),
            "viewer_url": f"{VIEWER_BASE}/{item['encTimelineID']}",
        })
    return laws


async def list_key_acts(
    client: httpx.AsyncClient, keywords: list[str]
) -> list[dict]:
    """Search for key พ.ร.บ. (acts) by keyword."""
    all_acts = []
    for keyword in keywords:
        await asyncio.sleep(RATE_LIMIT)
        result = await search_laws(
            client, query=keyword, law_category="1B", per_page=5
        )
        for item in result.get("data", []):
            name = clean_html(item["lawNameTh"])
            if keyword in name:
                all_acts.append({
                    "law_code": item["lawCode"],
                    "law_name": name,
                    "enc_timeline_id": item["encTimelineID"],
                    "viewer_url": f"{VIEWER_BASE}/{item['encTimelineID']}",
                })
    return all_acts


async def main() -> None:
    """Main entry point — list available laws."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        console.log("[blue]Listing all ประมวลกฎหมาย...")
        codes = await list_all_pramuanl(client)
        console.log(f"[green]Found {len(codes)} ประมวลกฎหมาย:")
        for code in codes:
            console.log(f"  {code['law_name']}")
            console.log(f"    viewer: {code['viewer_url']}")

        await asyncio.sleep(RATE_LIMIT)

        console.log("\n[blue]Searching key พ.ร.บ....")
        key_acts = [
            "พระราชบัญญัติคุ้มครองแรงงาน",
            "พระราชบัญญัติคุ้มครองผู้บริโภค",
            "พระราชบัญญัติการเช่าที่ดินเพื่อเกษตรกรรม",
            "พระราชบัญญัติว่าด้วยข้อสัญญาที่ไม่เป็นธรรม",
            "พระราชบัญญัติความรับผิดต่อความเสียหายที่เกิดขึ้นจากสินค้าที่ไม่ปลอดภัย",
        ]
        acts = await list_key_acts(client, key_acts)
        console.log(f"[green]Found {len(acts)} key พ.ร.บ.:")
        for act in acts:
            console.log(f"  {act['law_name']}")

        # Save metadata
        output_path = Path("data/raw/law_index.json")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        all_laws = {"codes": codes, "key_acts": acts}
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(all_laws, f, ensure_ascii=False, indent=2)
        console.log(f"\n[green]Saved law index to {output_path}")


if __name__ == "__main__":
    asyncio.run(main())
