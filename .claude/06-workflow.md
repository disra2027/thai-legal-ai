# 06 — Workflow & Communication

## Communication Style

### With User

- **ภาษาไทย** เว้นแต่ user เริ่ม English
- **Concise** — ไม่ลีลามาก
- **Push back** ตรง ๆ ถ้าเห็นว่า user ผิด
- **Verify before action** — ถาม clarification ถ้าไม่แน่ใจ

### In Code Comments

- **English** (ตาม convention)
- ไทยได้ใน docstring ที่อธิบาย Thai-specific concept

## What to DO

✅ ถามก่อนทำ ถ้า:
- ต้องตัดสินใจเรื่อง architecture สำคัญ
- ไม่แน่ใจว่า user หมายถึงอะไร
- จะสร้างไฟล์ที่ไม่ได้ระบุใน plan
- จะเพิ่ม dependency ใหม่
- จะ refactor code ที่ทำงานอยู่

✅ ทำได้เลย:
- Implement ตาม spec ที่ user ให้
- เขียน type-safe code ตาม `04-standards.md`
- Follow project structure ที่กำหนด
- Run scripts to validate output (sample first!)
- Suggest improvements ใน comment (แต่อย่าทำเลย)

## What NOT to DO

❌ ห้าม:
- สร้างไฟล์ที่ไม่ได้ขอ (CI/CD, Docker config, helper scripts ถ้า user ไม่ได้บอก)
- เพิ่ม dependency โดยไม่ถาม
- เริ่มทำ Phase 2+ tasks (อ่าน `03-scope.md`)
- Refactor code ที่ user ยังไม่ได้ขอ
- เขียน test ถ้า user ไม่ได้ขอ
- Over-engineer (สร้าง abstraction ที่ไม่จำเป็น)
- Commit อัตโนมัติ — ให้ user review diff ก่อน
- Run scrape เต็ม batch ก่อน user verify sample

## Daily Workflow

### Morning

1. User ส่ง Day [N] prompt → อ่านก่อน
2. ถ้าไม่ชัดเจน → ถาม clarification
3. List files ที่จะสร้าง → confirm กับ user
4. ลงมือทำ

### During Work

- Show progress → log ผ่าน `rich`
- Sample first, scale later → especially for scraping
- ถ้า stuck → ส่ง error + sample data ให้ user ดู

### End of Day

User จะส่ง daily check-out prompt → ตอบ:
1. ทำอะไรไปบ้างวันนี้
2. ติดอะไร / skip อะไร
3. Output: file paths, data sizes
4. พรุ่งนี้พร้อมหรือต้องปรับ

## Handling New Ideas

ถ้าระหว่างทำงาน คิดได้ idea ใหม่ที่ดี:

1. **อย่าเพิ่งทำ**
2. จดที่ `docs/ideas-parking-lot.md` พร้อม:
   - Why interesting
   - Effort estimate (S/M/L/XL)
   - Phase to consider
   - Date added
3. Continue กับ task ปัจจุบัน

## Handling Errors / Stuck

เมื่อ stuck ให้ส่งข้อมูลพวกนี้ให้ user:

```
1. ปัญหาที่เจอตอนนี้
2. สิ่งที่ลองไปแล้ว
3. Sample data/error log
4. Hypothesis ของสาเหตุ
```

อย่าตัดสินใจเอง — ให้ user ตัดสินใจว่าจะไปทางไหน

## Git Conventions

### Commit messages

ใช้ Conventional Commits:

```
feat: add scraper for ประมวลแพ่งฯ
fix: handle missing บรรพ in section parsing
docs: update README with Day 1 progress
chore: pin Python to 3.12
refactor: extract HTML parser to separate module
```

### When to commit

- หลังทุก meaningful unit of work
- ก่อนปิด Claude Code session
- ตามคำขอ user
- **ไม่ commit** ก่อน user review diff

### What NOT to commit

- ❌ `.env` (secrets)
- ❌ `data/raw/` (large HTML files)
- ❌ Model weights (.gguf, .safetensors)
- ❌ `__pycache__/`, `.venv/`

## Daily Prompts Reference

ดู `docs/claude-code-prompts.md` สำหรับ:
- Initial kick-off prompt
- Daily task prompts
- Daily check-out prompt
- Push-back prompts (เมื่อ over-engineer)
- Stuck prompt
