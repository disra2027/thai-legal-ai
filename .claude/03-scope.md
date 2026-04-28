# 03 — Scope (Phase 1)

## Current Phase: Phase 1 — Week 1 (Day 1-7)

ONLY Phase 1 work allowed. Anything else → parking lot (`docs/ideas-parking-lot.md`)

## Phase 1 Goals

- ✅ Scrape 5 ประมวล + ~30 พ.ร.บ. หลัก (~3,500 มาตรา)
- ✅ Build RAG pipeline (BM25 + vector + reranker)
- ✅ Hosted demo (public access)
- ✅ Reproducible GitHub repo
- ✅ 100-question eval set
- ✅ Blog post (Thai)

## Daily Plan

| Day | Task | Output |
|-----|------|--------|
| 1 | Scrape Thai laws | JSONL ~3,500 มาตรา |
| 2 | Parse + structure | Validated dataset |
| 3 | Embedding + indexing | pgvector populated |
| 4 | Retrieval pipeline | Hybrid search working |
| 5 | LLM integration | End-to-end QA |
| 6 | Eval + polish | Metrics report |
| 7 | Ship + content | Demo live + blog |

## NOT in Phase 1

ห้ามทำสิ่งเหล่านี้ (จดใน parking lot ถ้าน่าสนใจ):

- ❌ Fine-tuning (Phase 2)
- ❌ Medium/Heavy stacks (Phase 3-4)
- ❌ Mobile app
- ❌ Court cases (คำพิพากษาฎีกา)
- ❌ Multi-language UI
- ❌ User accounts / authentication
- ❌ Payment / monetization
- ❌ Analytics / tracking
- ❌ Email / notification
- ❌ Multi-tenant architecture

## Stop Conditions (when to halt Phase 1)

หยุดและ reassess ถ้า:

- Day 3 จบ ยังไม่ได้ data ที่ใช้ได้
- Day 5 จบ retrieval accuracy < 70%
- Day 6 จบ ติดปัญหา hosting

ไม่ใช่ failure — เป็น signal ให้ปรับ scope

## Phase 2+ (Future — DO NOT WORK ON)

- Phase 2: Fine-tune Typhoon-7B with synthetic Q&A
- Phase 3: Medium stack (Llama-8B variant)
- Phase 4: Heavy stack (Llama-70B variant)
- Future: Court precedents, mobile, voice, doc generation

ไม่ต้องเริ่มจน Phase 1 ship แล้ว
