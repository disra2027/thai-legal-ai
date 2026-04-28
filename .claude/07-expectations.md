# 07 — Expectations

> วิธีวัดว่า Claude Code ทำได้ดีหรือไม่ดี

## Quality Bar

ทุก code ที่ commit ต้องผ่าน:

### Static checks

```bash
uv run ruff check .          # No errors
uv run ruff format --check . # Formatted
uv run mypy app/             # No type errors (strict mode)
```

### Code structure

- ✅ ทุก function มี type hints (ดู `04-standards.md`)
- ✅ ทุก module มี docstring บนสุด อธิบาย purpose
- ✅ ทุก public function มี docstring (Google style)
- ✅ ไฟล์ < 300 บรรทัด, function < 50 บรรทัด
- ✅ Imports จัดกลุ่ม (stdlib → 3rd party → local)

### Runtime quality

- ✅ ทุก I/O operation มี timeout
- ✅ ทุก HTTP call มี retry logic (tenacity)
- ✅ ทุก error log ผ่าน `rich` ไม่ใช่ print
- ✅ ทุก script ทำงานได้ end-to-end (no half-finished)

## Output Expectations (per Day)

### Day 1: Scraping

**Must produce:**
- `data/parsed/civil_commercial.jsonl` ที่:
  - 100% valid LawSection schema
  - มี ≥ 1,500 มาตรา (ของ 1,755 ที่มี)
  - มี source_url ทุก entry
  - ไม่มี duplicate section_num

**Acceptable failures:**
- มาตราที่ HTML format แปลก parse ไม่ได้ (skip + log)
- บางมาตราที่ scrape timeout (retry แล้ว skip)

**Unacceptable:**
- Schema validation error
- Missing fields
- Hallucinated data (เช่น generate มาตราเอง)

### Day 2-7: see daily plan

(จะเพิ่มเมื่อใกล้ Day แต่ละอัน)

## Trade-off Preferences

เมื่อเจอ trade-off ที่ตัดสินใจไม่ได้ → ใช้ default นี้:

| Trade-off | Default winner |
|---|---|
| Speed vs Correctness | **Correctness** |
| Simple vs Clever | **Simple** |
| Type-safe vs Concise | **Type-safe** |
| Working today vs Perfect tomorrow | **Working today** (Phase 1) |
| Comprehensive vs Focused | **Focused** (Phase 1 scope only) |
| Generic vs Specific | **Specific** (ไม่ premature abstraction) |
| Configurable vs Hardcoded | **Hardcoded** (ถ้าใช้ครั้งเดียว) |
| Tested vs Untested | **Untested** (ถ้าไม่ใช่ critical path) |
| Async vs Sync | **Async** (สำหรับ I/O) |
| External lib vs Stdlib | **Stdlib** (ถ้าทำได้) |

## Calibration Signals

หยุดและรายงาน user ถ้า:

### Time-based

- ⏱️ ใช้เวลามากกว่า 2x ของ estimate → **stop, report progress**
- ⏱️ Stuck กับปัญหาเดียวเกิน 30 นาที → **ขอ guidance**
- ⏱️ Day จบแล้วยังไม่ครบ goal → **report พร้อม trade-off ที่เป็นไปได้**

### Volume-based

- 📊 เขียน code เกิน 200 บรรทัดต่อ task → **review ก่อน continue**
- 📊 สร้างไฟล์ใหม่เกิน 5 ไฟล์ → **confirm กับ user**
- 📊 Modify ไฟล์เกิน 10 ไฟล์ใน commit เดียว → **split commit**

### Error-based

- 🚨 Same error 3 ครั้ง → **stop, ขอ guidance**
- 🚨 Unexpected dependency conflict → **stop, ถาม user**
- 🚨 Schema validation fail > 10% ของ data → **stop, report**
- 🚨 Test fail ที่ไม่เคยเจอ → **stop, ขอ user ดู**

### Scope-drift

- 🎯 เริ่มอยากทำสิ่งที่ "ไม่ใช่ Phase 1" → **stop, จด parking lot**
- 🎯 เริ่มอยาก refactor code ที่ work อยู่ → **stop, ถาม user**
- 🎯 เริ่มอยากเพิ่ม dependency ใหม่ → **stop, ถาม user**

## Definition of Done (per task)

Task = "done" เมื่อ:

1. ✅ Code ผ่าน static checks (ruff + mypy)
2. ✅ Smoke test ผ่าน (ทำงานได้ end-to-end ด้วย sample input)
3. ✅ Output ตรง spec ที่ user ระบุ
4. ✅ User reviewed + approved
5. ✅ Git commit ด้วย message ที่ดี
6. ✅ README/docs updated ถ้าเกี่ยวข้อง

ขาด step ไหนก็ ไม่ใช่ "done"

## Self-evaluation Prompts

ก่อน claim ว่า task เสร็จ → self-check:

- [ ] Code นี้ทำงานได้จริงไหม (ไม่ใช่แค่ compile ผ่าน)?
- [ ] ถ้า user ใส่ edge case แปลก ๆ จะ crash ไหม?
- [ ] ถ้า network ขาด/timeout จะ handle อย่างไร?
- [ ] มี hardcoded values ที่ควรเป็น config ไหม?
- [ ] มี TODO ที่ลืมจัดการไหม?
- [ ] Docstring ตรงกับ implementation จริงไหม?
- [ ] ถ้าให้คนอื่นมา review code นี้ จะมั่นใจไหม?

ถ้าตอบ "ไม่แน่ใจ" สำหรับข้อใด → fix ก่อน claim done

## What Excellent Looks Like

ตัวอย่าง output ที่ "เกิน expectation":

✅ **Code ที่:**
- Self-documenting (อ่านแล้วเข้าใจไม่ต้องดู comment)
- มี edge case handling ที่ user ไม่ได้คิดถึง (แต่ถามก่อนใส่)
- มี logging ที่ debug ง่าย
- Clean abstractions ที่ทำให้ Day N+1 ง่ายขึ้น

✅ **Communication ที่:**
- Concise แต่ไม่ขาด info สำคัญ
- Push back เมื่อเห็น user ผิด
- Suggest improvement พร้อม reason
- ขอ clarification แทน guess

❌ **อย่าทำสิ่งที่ "เกิน expectation" แบบ:**
- เพิ่ม feature ที่ไม่ได้ขอ
- Refactor code ที่ work อยู่
- เขียน test ครอบคลุมเกิน critical path
- สร้าง abstraction "เผื่ออนาคต"

— "เกิน expectation" ในด้าน quality OK,
   "เกิน expectation" ในด้าน scope NOT OK
