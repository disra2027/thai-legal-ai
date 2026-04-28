# Phase 1 Postmortem — Retrieval Diagnostic

> Eval v2: 75 questions (60 structured + 15 real-world)
> Date: 2026-04-28

---

## Overall Metrics

| Metric | Value |
|--------|-------|
| Hit @5 | 29/75 (38.7%) |
| Near-miss | 31/75 (41.3%) |
| Wrong-law | 15/75 (20.0%) |
| MRR | 0.2889 |
| Target | 70% hit rate |

---

## Bucket Distribution

```
Hit (exact section found):     29 (39%)  — system works
Near-miss (right law, wrong §): 31 (41%)  — close but imprecise
Wrong-law (different law):      15 (20%)  — semantic confusion
```

**Key insight: 80% of queries find the right law.** The primary problem is *section-level precision*, not law-level recall.

---

## Root Cause Analysis (Evidence-Based)

### Root Cause #1: Text Search is Dead (Impact: HIGH)

**Evidence:** Text search returned **0 hits for all 75 queries**.

The hybrid pipeline is effectively vector-only. ILIKE substring matching fails because:
- Thai queries use colloquial language ("ไล่ออก") that doesn't substring-match legal text ("เลิกจ้าง")
- Thai lacks word boundaries, making ILIKE unreliable
- The GIN trigram index is unused

**Impact if fixed:** Would provide exact keyword matches for ~20-30% of queries, especially easy/direct questions.

**Fix:** Replace ILIKE with Thai-aware full-text search (e.g., query expansion with synonyms, or Thai word segmentation + tsvector).

### Root Cause #2: Small Embedding Model (Impact: HIGH)

**Evidence:** multilingual-e5-small (118M params, 384d) vs BGE-M3 (568M params, 1024d).

Per-difficulty breakdown shows degradation:
- Easy: 56% hit → should be 90%+ with better embeddings
- Medium: 34% hit
- Hard: 32% hit

Near-misses often have section gaps of 1-5 positions, suggesting the model understands the topic but lacks discriminative power for fine-grained section matching.

**Impact if fixed:** Estimated +15-25% hit rate based on model benchmarks.

**Fix:** Upgrade to BGE-M3 or multilingual-e5-large on GPU.

### Root Cause #3: No Reranker (Impact: MEDIUM)

**Evidence:** 31 near-misses (41%) — the right law is retrieved but wrong section ranks higher.

A cross-encoder reranker would re-score the top-20 vector results and promote the correct section.

**Impact if fixed:** Could convert 50-70% of near-misses to hits → +15-20% hit rate.

**Fix:** Add BGE-reranker-v2-m3 or a lightweight cross-encoder.

### Root Cause #4: Scraped Text Quality (Impact: MEDIUM)

**Evidence:** Some sections contain navigation text, footnote markers, and amendment references mixed into the legal text. Examples:
- Labor protection มาตรา 49: contains only "หมายเหตุ ชื่อกฎหมาย ฉบับที่ 2"
- Revenue มาตรา 46: starts with amendment reference, not actual law text
- PDPA law_id: contains wrong law entirely (การประเมินราคาทรัพย์สิน instead of คุ้มครองข้อมูลส่วนบุคคล)

**Impact if fixed:** Would improve embedding quality for ~10-15% of sections.

**Fix:** Re-scrape with better parsing, clean noisy sections, fix PDPA data.

### Root Cause #5: No Query Expansion (Impact: MEDIUM)

**Evidence:** Wrong-law cases show semantic confusion:
- "จ้างแรงงาน" → labor_protection instead of civil_commercial (vocab overlap)
- "เกษียณ" → revenue (เกษียณ ≈ retirement ≈ tax?)
- "เช็คเด้ง" → criminal §335 instead of §341 (different crime)

The model can't bridge the gap between colloquial Thai and legal terminology.

**Impact if fixed:** Would help 5-10% of queries.

**Fix:** Add Thai legal synonym mapping or query expansion.

---

## Per-Category Analysis

| Category | Hit Rate | Primary Failure Mode |
|----------|----------|---------------------|
| civil | 36% (8/22) | Near-miss (10), section gap often 1-10 |
| criminal | 50% (6/12) | Near-miss (3), sometimes wrong crime category |
| labor | 14% (2/14) | Near-miss (8), มาตรา 118 (ค่าชดเชย) never found |
| tax | 71% (5/7) | Best category, near-misses on adjacent sections |
| consumer | 40% (2/5) | Wrong-law (2), gets revenue/civil instead |
| land | 40% (2/5) | Near-miss (3), right topic wrong section |
| narcotics | 33% (2/6) | Near-miss (4), gets nearby sections |
| lease | 0% (0/2) | Wrong-law — gets land code instead |
| unfair_contract | 100% (2/2) | Perfect — small law, easy to match |

### Labor Deep-Dive (14% — Worst Category)

มาตรา 118 (ค่าชดเชยเลิกจ้าง) is the most asked-about section but **never appears in top-5**. Investigation:

1. The section exists in DB (verified)
2. Vector search returns มาตรา 17, 75, 108, 116 — all related labor sections
3. The embedding for "ค่าชดเชย" is closer to general labor terms than the specific table in มาตรา 118
4. มาตรา 118 text is a long enumerated list (ค่าจ้าง 30/90/180/240/300 วัน) — the embedding captures "compensation table" but not "severance pay"

**Root cause:** Vocabulary gap between colloquial "ค่าชดเชย" and the legal text structure.

### Tax (71% — Best Category)

Tax questions work well because:
1. Tax vocabulary is specific and distinctive
2. Revenue code sections use clear, unique terms
3. Only 127 sections → lower competition for ranking

---

## Data Quality Issues Found

1. **PDPA is wrong law** — scraped การประเมินราคาทรัพย์สิน instead of คุ้มครองข้อมูลส่วนบุคคล
2. **Some sections are empty/noise** — amendment references, footnotes only
3. **Section number parsing issues** — ทวิ/ตรี/จัตวา variants sometimes merge with base number

---

## Recommendations (Priority Order)

| # | Fix | Impact | Effort | Phase |
|---|-----|--------|--------|-------|
| 1 | Fix text search (Thai word segmentation or synonym expansion) | HIGH | LOW | 2.1 |
| 2 | Clean scraped data (remove noise, fix PDPA) | MEDIUM | LOW | 2.1 |
| 3 | Add reranker (cross-encoder or lightweight) | HIGH | MEDIUM | 2.1 |
| 4 | Upgrade embedding model (BGE-M3 or e5-large) | HIGH | HIGH (GPU) | 2.2 |
| 5 | Add query expansion (Thai legal synonyms) | MEDIUM | MEDIUM | 2.1 |
| 6 | Re-scrape with better parsing | MEDIUM | MEDIUM | 2.2 |

**Phase 2.1 target (no GPU needed): Fix #1, #2, #3, #5 → estimated 55-65% hit rate**
**Phase 2.2 target (GPU): Fix #4, #6 → estimated 75-85% hit rate**
