# Phase 1 Report — Thai Legal AI

> Open-source RAG system for Thai laws
> Phase 1 completed: 2026-04-28

---

## Executive Summary

Built a working end-to-end RAG (Retrieval-Augmented Generation) system for Thai legal Q&A in 1 day (7 development phases). The system scrapes Thai law text from official government sources, embeds it into a vector database, and answers legal questions in Thai with proper citations to actual law sections.

**Key numbers:**
- 3,534 law sections indexed from 13 Thai laws
- 384-dimensional embeddings (multilingual-e5-small)
- 55% retrieval hit rate on 20-question eval set
- Full stack: FastAPI REST API + Gradio web UI
- Runs entirely on CPU (no GPU required for inference)

---

## Architecture

```
User Question
     |
     v
[Hybrid Retrieval]
  |-- Vector Search (pgvector, cosine similarity)
  |-- Text Search (PostgreSQL GIN trigram index)
  |-- Reciprocal Rank Fusion (k=60)
     |
     v
[LLM Generation] (or template fallback)
     |
     v
Answer + Citations + Disclaimer
```

### Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.12 |
| Package Manager | uv |
| Database | PostgreSQL 17 + pgvector |
| Embedding | intfloat/multilingual-e5-small (384d) |
| Vector Index | IVFFlat (59 lists, cosine) |
| Text Index | GIN trigram (pg_trgm) |
| Web Framework | FastAPI (API) + Gradio (UI) |
| ORM | SQLAlchemy async + asyncpg |
| LLM | OpenAI-compatible endpoint (configurable) |

---

## Data Coverage

### 7 Codes (ประมวลกฎหมาย)

| Law | Sections | Source |
|-----|----------|--------|
| ประมวลกฎหมายแพ่งและพาณิชย์ | 1,717 | PyThaiNLP CSV |
| ประมวลกฎหมายอาญา | 397 | PyThaiNLP CSV |
| ประมวลกฎหมายวิธีพิจารณาความแพ่ง | 437 | Playwright scrape |
| ประมวลกฎหมายวิธีพิจารณาความอาญา | 307 | Playwright scrape |
| ประมวลรัษฎากร | 252 | Playwright scrape |
| ประมวลกฎหมายที่ดิน | 115 | Playwright scrape |
| ประมวลกฎหมายยาเสพติด | 179 | Playwright scrape |

### 6 Acts (พ.ร.บ.)

| Law | Sections |
|-----|----------|
| พ.ร.บ.คุ้มครองแรงงาน พ.ศ. 2541 | 184 |
| พ.ร.บ.คุ้มครองผู้บริโภค พ.ศ. 2522 | 95 |
| พ.ร.บ.การเช่าที่ดินเพื่อเกษตรกรรม พ.ศ. 2524 | 79 |
| พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล พ.ศ. 2562 | 38 |
| พ.ร.บ.ว่าด้วยข้อสัญญาที่ไม่เป็นธรรม พ.ศ. 2540 | 15 |
| พ.ร.บ.การเช่าอสังหาริมทรัพย์เพื่อพาณิชยกรรมฯ พ.ศ. 2542 | 11 |

**Total: 3,534 unique sections in database**

---

## Data Sources & Scraping

### Primary: PyThaiNLP/thai-law (GitHub)
- Section-level CSV for ประมวลแพ่งฯ and ประมวลอาญา
- Public domain data (พ.ร.บ.ลิขสิทธิ์ มาตรา 7)
- Pre-structured with article numbers

### Secondary: searchlaw.ocs.go.th (สำนักงานคณะกรรมการกฤษฎีกา)
- Official government law viewer (Angular SPA)
- Scraped via Playwright headless browser
- No robots.txt restrictions (404 on both ocs.go.th and searchlaw.ocs.go.th)
- Rate limited at 3+ seconds between requests

### Discovery API: ocs.go.th/searchlaw/indexs/list_table_search
- Form-encoded POST API for law search/listing
- Used to discover encTimelineIDs for all 8 ประมวลกฎหมาย and key พ.ร.บ.
- Returns metadata: law name, law code, publish date, sub-law tree

---

## Evaluation

### Methodology
- 20 Thai legal questions across 6 law categories
- Each question has an expected มาตรา that should appear in top-5 retrieval results
- Metrics: Hit Rate (exact section in top-5) and MRR (Mean Reciprocal Rank)

### Results

| Metric | Value | Target |
|--------|-------|--------|
| Hit Rate @5 | 55% (11/20) | 70% |
| MRR | 0.42 | — |

### Per-Category Breakdown

| Category | Hit Rate | Notes |
|----------|----------|-------|
| ป.แพ่งฯ | 3/5 (60%) | Finds right law, sometimes adjacent section |
| ป.อาญา | 4/5 (80%) | Best performing category |
| คุ้มครองแรงงาน | 1/4 (25%) | Gets right law but wrong section |
| คุ้มครองผู้บริโภค | 1/2 (50%) | — |
| รัษฎากร | 0/2 (0%) | Gets adjacent sections (off by 1-2) |
| ที่ดิน | 1/2 (50%) | — |

### Analysis

The system consistently finds the **correct law** but sometimes retrieves adjacent sections rather than the exact target. This is expected given:

1. **Small embedding model** — multilingual-e5-small (118M params) vs BGE-M3 (568M params)
2. **No reranker** — cross-encoder reranking would significantly improve precision
3. **Thai language challenges** — Thai lacks word boundaries, making trigram matching less effective
4. **Section granularity** — neighboring sections often share similar vocabulary

---

## Project Structure

```
thai-legal-ai/
├── app/
│   ├── __init__.py
│   ├── api.py          # FastAPI endpoints (POST /api/ask, GET /health)
│   ├── config.py       # Pydantic settings from .env
│   ├── database.py     # SQLAlchemy async engine + ORM model
│   ├── gradio_ui.py    # Gradio web interface
│   ├── llm.py          # LLM client + template fallback
│   ├── models.py       # Pydantic data models (LawSection)
│   ├── qa.py           # QA orchestrator (retrieve → generate)
│   └── retrieval.py    # Hybrid search (vector + text + RRF)
├── scripts/
│   ├── eval.py              # 20-question evaluation
│   ├── generate_embeddings.py  # Batch embedding generation
│   ├── init-db.sql          # pgvector + pg_trgm extensions
│   ├── load_jsonl.py        # JSONL → PostgreSQL loader
│   ├── parse_pythainlp_csv.py  # CSV → JSONL converter
│   ├── run_api.py           # FastAPI server launcher
│   ├── run_gradio.py        # Gradio UI launcher
│   ├── scrape_ocs.py        # OCS API law discovery
│   ├── test_qa.py           # CLI QA tester
│   └── test_retrieval.py    # CLI retrieval tester
├── data/
│   ├── parsed/         # 13 JSONL files (3,826 sections)
│   ├── raw/            # Source CSVs + law index (gitignored)
│   └── eval/           # Evaluation data
├── docker-compose.yml  # PostgreSQL + pgvector
├── pyproject.toml      # Dependencies + config
└── .env.example        # Environment template
```

---

## API Endpoints

### REST API (FastAPI, port 8900)

```bash
# Health check
GET /health
→ {"status": "ok", "version": "0.1.0"}

# Ask a legal question
POST /api/ask
Body: {"question": "สมรสแล้วหย่า แบ่งทรัพย์สินอย่างไร", "top_k": 5}
→ {
    "answer": "...",
    "citations": [
      {"law_name": "ประมวลกฎหมายแพ่งและพาณิชย์", "section_label": "มาตรา 1532", ...}
    ],
    "disclaimer": "..."
  }
```

### Gradio UI (port 7860)
- Thai-language interface with disclaimer banner
- Text input → answer with citations
- Example questions pre-loaded

---

## What Works Well

1. **Correct law identification** — the system almost always finds the right law for a given question
2. **Citation accuracy** — all citations reference real มาตรา (no hallucination)
3. **Thai text handling** — embedding model handles Thai well despite being multilingual
4. **Template fallback** — works without LLM, just shows relevant sections
5. **Idempotent scripts** — all scripts safe to re-run

## Known Limitations

1. **Hit rate below target** — 55% vs 70% goal, primarily due to small embedding model
2. **No reranker** — cross-encoder would improve precision significantly
3. **No LLM integration tested** — template fallback only, no Thai LLM connected
4. **Limited พ.ร.บ. coverage** — only 6 acts vs ~30 planned
5. **Playwright scraper text quality** — some sections have noise from page navigation elements
6. **No court precedents** — only statutory law, no คำพิพากษาฎีกา

---

## Phase 2 Plan (Pending AMD MI300X Cloud)

| Task | Impact |
|------|--------|
| Upgrade to BGE-M3 (1024d) on GPU | +15-20% hit rate expected |
| Add BGE-reranker-v2-m3 cross-encoder | +10-15% precision |
| Serve Typhoon-7B via vLLM | Natural Thai answers with reasoning |
| Quantize to GGUF (Q4_K_M) | Run on consumer GPU (RTX 4080 Super) |
| Scrape remaining ~24 พ.ร.บ. | Broader coverage |
| Deploy to HuggingFace Spaces | Public demo |
| 100-question eval set | Rigorous benchmarking |

---

## How to Run

```bash
# 1. Setup
cp .env.example .env
uv sync
docker compose up -d

# 2. Load data
uv run python scripts/load_jsonl.py

# 3. Generate embeddings (~2 min on CPU)
uv run python scripts/generate_embeddings.py

# 4. Run evaluation
uv run python scripts/eval.py

# 5. Start API server
uv run python scripts/run_api.py

# 6. Start Gradio UI
uv run python scripts/run_gradio.py

# 7. Test from CLI
uv run python scripts/test_qa.py "จ้างแรงงานคืออะไร"
```

---

## Git History

```
023b7c2 feat: Day 6-7 — eval script + Gradio UI
39cc2ed feat: Day 5 — end-to-end QA pipeline
9726963 feat: Day 4 — hybrid retrieval pipeline
6f75b7f feat: Day 3 — embeddings + IVFFlat index
459081e feat: Day 2 — SQLAlchemy schema + data loading
7f8e052 feat: Day 1 — scrape 7 ประมวลกฎหมาย + 6 พ.ร.บ.
```

---

## License

MIT — law text is public domain per พ.ร.บ.ลิขสิทธิ์ พ.ศ. 2537 มาตรา 7

---

*Report generated: 2026-04-28*
*Phase 1 duration: 1 day (7 development phases)*
