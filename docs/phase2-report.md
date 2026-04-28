# Phase 2 Report — Thai Legal AI

> Retrieval improvement cycle
> Date: 2026-04-28

---

## Summary

Phase 2 focused on diagnosing and fixing retrieval quality through systematic evaluation, root cause analysis, and targeted interventions — including a GPU upgrade to BGE-M3.

**Result: Hit@5 improved from 38.7% to 45.3% (+17% relative), wrong-law errors dropped from 20% to 14.7%.**

---

## Eval v2 Benchmark

75 questions: 60 structured (8 categories, 3 difficulty levels) + 15 real-world scenarios.

### Progress Table

| Phase | Change | Hit@5 | Wrong-law | MRR | Easy |
|-------|--------|-------|-----------|-----|------|
| Phase 1 baseline | e5-small 384d, ILIKE text search | 38.7% | 20.0% | 0.29 | 56% |
| +Fix text search | Multi-keyword ILIKE | 40.0% | 18.7% | 0.32 | 61% |
| +Reranker | BM25 boost on RRF candidates | 45.3% | 18.7% | 0.32 | 61% |
| +BGE-M3 GPU | 1024d on RTX 3070 | **45.3%** | **14.7%** | **0.33** | **78%** |

### Per-Category Final

| Category | Questions | Hit Rate | Change from Baseline |
|----------|-----------|----------|---------------------|
| civil | 22 | 50% | +14pp |
| criminal | 12 | 50% | same |
| labor | 14 | 36% | +22pp |
| tax | 7 | 71% | same |
| consumer | 5 | 20% | -20pp |
| land | 5 | 20% | -20pp |
| narcotics | 6 | 33% | same |
| lease | 2 | 50% | +50pp |
| unfair_contract | 2 | 100% | same |

### Per-Difficulty Final

| Difficulty | Hit Rate | Change |
|------------|----------|--------|
| Easy | 78% | +22pp |
| Medium | 31% | -3pp |
| Hard | 40% | +8pp |

---

## Interventions Applied

### 1. Fixed Text Search (Impact: +1.3pp)
- **Problem:** ILIKE with full Thai query returned 0 hits for all 75 queries
- **Fix:** Multi-keyword extraction with Thai stopword removal (48 stopwords)
- **Result:** Text search now returns hits for ~85% of queries

### 2. Added BM25 Reranker (Impact: +5.3pp)
- **Problem:** 41% near-misses (right law, wrong section)
- **Fix:** Dual-source boost + keyword coverage scoring on RRF candidates
- **Result:** Converted 4 near-misses to hits, 0 regressions

### 3. Upgraded to BGE-M3 on GPU (Impact: -5.3pp wrong-law)
- **Problem:** e5-small (118M params) lacks discriminative power
- **Fix:** BAAI/bge-m3 (568M params, 1024d) on RTX 3070 Laptop GPU (8GB VRAM)
- **Result:** Wrong-law errors dropped 20% → 14.7%, easy questions 56% → 78%

### 4. Fixed PDPA Data
- **Problem:** PDPA law_id contained wrong law (ประเมินราคาทรัพย์สิน)
- **Fix:** Re-scraped correct law (คุ้มครองข้อมูลส่วนบุคคล), 96 sections

### 5. Cleaned Noisy Sections
- **Problem:** 62 sections had < 50 chars of text (parsing artifacts)
- **Fix:** Removed from database, 3,530 sections remain

---

## Root Causes Identified (Postmortem)

| # | Root Cause | Status |
|---|-----------|--------|
| 1 | Text search dead (0 hits) | FIXED |
| 2 | Small embedding model | FIXED (BGE-M3) |
| 3 | No reranker | FIXED (BM25 boost) |
| 4 | Dirty data + wrong PDPA | FIXED |
| 5 | Vocab gap (colloquial→legal) | OPEN — needs query expansion |

---

## Remaining Gap Analysis

Current: 45.3% hit rate. Target: 70%.

**Why still below target:**
- 30 near-misses (40%) — right law, wrong section. Cross-encoder reranker would help.
- 11 wrong-law (14.7%) — semantic confusion between similar laws
- Labor มาตรา 118 (ค่าชดเชย) still not retrieved — vocabulary gap
- Medium difficulty only 31% — colloquial→legal translation is the bottleneck

**What would close the gap:**
1. Query expansion with Thai legal synonyms (+5-10%)
2. Cross-encoder reranker on GPU (+10-15%)
3. Better chunking (section + context window) (+5%)
4. Fine-tuned Thai legal embedding model (+10%)

---

## Technical State

| Component | Value |
|-----------|-------|
| Sections in DB | 3,530 |
| Laws covered | 13 (7 codes + 6 acts) |
| Embedding model | BAAI/bge-m3 (1024d) |
| Embedding device | CUDA (RTX 3070 8GB) |
| Vector index | IVFFlat (59 lists, cosine) |
| Text search | Multi-keyword ILIKE |
| Reranker | BM25 boost (CPU) |
| LLM | Template fallback (no LLM connected) |
| API | FastAPI on port 8900 |
| UI | Gradio on port 7860 |

---

## Files Changed in Phase 2

```
Modified:
  app/retrieval.py      — text search fix + reranker + BGE-M3 prefix
  app/database.py       — vector(384) → vector(1024)
  .env                  — BGE-M3, CUDA, 1024d

Created:
  scripts/eval_v2.py         — 75-question eval runner
  scripts/scrape_pdpa.py     — correct PDPA scraper
  scripts/clean_noisy_sections.py — remove noisy DB rows
  data/eval/eval_v2.jsonl    — 75 test questions
  data/eval/results_v2_baseline.jsonl
  data/eval/diagnostic_report.jsonl
  docs/phase1-postmortem.md
  docs/phase2-plan.md
  docs/phase2-report.md
```

---

## Git History

```
bc941fd feat: upgrade to BGE-M3 (1024d) on RTX 3070 GPU
5b5d754 feat: Phase 2.0 — eval v2 (75 questions) + postmortem + phase 2 plan
023b7c2 feat: Day 6-7 — eval script + Gradio UI
39cc2ed feat: Day 5 — end-to-end QA pipeline
9726963 feat: Day 4 — hybrid retrieval pipeline
6f75b7f feat: Day 3 — embeddings + IVFFlat index
459081e feat: Day 2 — SQLAlchemy schema + data loading
7f8e052 feat: Day 1 — scrape 7 ประมวลกฎหมาย + 6 พ.ร.บ.
```

---

*Report generated: 2026-04-28*
