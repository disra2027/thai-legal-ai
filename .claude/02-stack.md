# 02 — Tech Stack

## Core

- **Language:** Python 3.12+
- **Package manager:** `uv` (NOT pip — always use `uv add`, `uv sync`, `uv run`)
- **Web framework:** FastAPI (backend), Gradio (UI)
- **Database:** PostgreSQL 17 + pgvector extension

## AI Stack

- **LLM (development):** Typhoon-7B via vLLM on AMD MI300X cloud
- **LLM (production):** Same model quantized to Q4_K_M GGUF for consumer GPU
- **Embedding:** BGE-M3 (multilingual, Thai-strong)
- **Reranker:** BGE-reranker-v2-m3
- **Vector store:** pgvector (NOT Pinecone, NOT Chroma)
- **Inference engines:** vLLM (cloud), llama.cpp (local)

## Why These Choices

### Why uv over pip
- 10-100x faster
- Built-in lock file
- Better dependency resolution

### Why pgvector over Pinecone/Chroma
- Already running Postgres for business data
- Single source of truth (data + vectors)
- No external service to manage
- pi/Cosine/L2 distance built-in

### Why BGE-M3
- Multilingual (Thai included)
- Better than mBERT for Thai retrieval
- Free, open weights

### Why Typhoon-7B
- Best-in-class Thai LLM (open weights)
- Qwen2.5 base = strong instruction following
- Tool calling support
- Quantizable to GGUF

## Dependencies

ดู `pyproject.toml` สำหรับ list ครบ. Key dependencies:

```toml
fastapi, uvicorn, gradio       # web
httpx, beautifulsoup4, lxml    # scraping
pydantic, pydantic-settings    # validation
asyncpg, sqlalchemy, pgvector  # database
sentence-transformers          # embedding
FlagEmbedding                  # BGE-M3
rich                          # logging
```

## DO NOT add dependencies without asking user first

ถ้าต้องการ library ใหม่ — **ถามก่อนเสมอ** อย่า `uv add` เอง
