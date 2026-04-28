# Phase 2 Plan

> Based on Phase 1 Postmortem findings
> 75-question eval baseline: 38.7% hit rate, 0.29 MRR

---

## Key Findings (from Postmortem)

1. **Text search is dead** — 0/75 queries got text hits. Pipeline is vector-only.
2. **80% find the right law** — problem is section precision, not law recall.
3. **No reranker** — 41% near-misses could be converted with cross-encoder.
4. **Data quality issues** — PDPA wrong law, noisy sections, empty text.
5. **Vocab gap** — colloquial Thai ≠ legal Thai, especially for labor law.

---

## Phase 2.1 — Fix Without GPU (3 days)

**Target: 55-65% hit rate (from 38.7%)**

### Day 1: Fix Data Quality + Text Search

**Task A: Clean data (2 hours)**
- Fix PDPA: re-scrape correct law (คุ้มครองข้อมูลส่วนบุคคล)
- Remove noisy sections (< 30 chars of actual law text)
- Re-run embedding for cleaned sections

**Task B: Replace ILIKE with keyword search (4 hours)**
- Build Thai legal keyword index using simple word matching
- Alternative: use PostgreSQL `to_tsvector('simple', text)` with manually split Thai words
- Or: extract keywords from query, search with `text ILIKE` for each keyword separately
- Goal: text search contributes to at least 30% of queries

**Success criteria:** Text search returns > 0 results for ≥ 50% of queries.

### Day 2: Add Lightweight Reranker

**Task: Implement re-scoring without cross-encoder (CPU-compatible)**
- Option A: BM25 re-scoring on retrieved candidates (rank by term frequency)
- Option B: Bi-encoder re-scoring with a second pass using longer text chunks
- Option C: Simple keyword-overlap scoring as reranker

**Success criteria:** Convert ≥ 10 near-misses to hits.

### Day 3: Query Expansion + Re-eval

**Task A: Thai legal synonym map**
```python
SYNONYMS = {
    "ไล่ออก": ["เลิกจ้าง", "บอกเลิกสัญญาจ้าง"],
    "ค่าชดเชย": ["ค่าจ้าง", "เงินชดเชย", "ค่าตอบแทน"],
    "โกง": ["ฉ้อโกง", "ทุจริต", "หลอกลวง"],
    "ขโมย": ["ลักทรัพย์", "เอาทรัพย์ของผู้อื่น"],
    ...
}
```
- Expand query with synonyms before embedding
- Run both original + expanded through vector search
- Merge results

**Task B: Re-run eval_v2.jsonl**
- Compare with baseline
- Generate Phase 2.1 report

**Success criteria:** Hit rate ≥ 55%, MRR ≥ 0.40

### Stop Conditions
- Day 2 done, hit rate < 45% → reassess approach
- Any change makes results worse → revert immediately

---

## Phase 2.2 — GPU Upgrade (Pending AMD Cloud)

**Target: 75-85% hit rate**

| Task | Details |
|------|---------|
| Upgrade embedding | BGE-M3 (1024d) on MI300X |
| Add cross-encoder | BGE-reranker-v2-m3 |
| Re-scrape laws | Better parsing, more พ.ร.บ. |
| Connect Typhoon-7B | vLLM on MI300X, Thai LLM |
| GGUF quantize | For consumer GPU deployment |
| 100-question eval | Comprehensive benchmark |

---

## Phase 2.3+ — Parking Lot

- Court precedents (คำพิพากษาฎีกา)
- Fine-tuning embedding on Thai legal corpus
- Gradio → HuggingFace Spaces deployment
- Multi-turn conversation
- Document generation (สัญญา templates)

---

## Success Metrics

| Phase | Hit Rate | MRR | Status |
|-------|----------|-----|--------|
| Phase 1 | 38.7% | 0.29 | DONE |
| Phase 2.1 | 55-65% | 0.40+ | PLANNED |
| Phase 2.2 | 75-85% | 0.60+ | PENDING GPU |

---

## Eval Methodology

- Use `data/eval/eval_v2.jsonl` (75 questions) as standard benchmark
- All improvements measured against `data/eval/results_v2_baseline.jsonl`
- No tuning on eval set — eval set is frozen after creation
- New questions go into eval_v3
