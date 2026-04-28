# `.claude/` — Context Modules

โฟลเดอร์นี้เก็บ context modules สำหรับ Claude Code

## Structure

```
.claude/
├── README.md              # This file
├── 01-project.md          # Project identity & goals
├── 02-stack.md            # Tech stack & dependencies
├── 03-scope.md            # Phase 1 scope & parking lot rules
├── 04-standards.md        # Coding standards
├── 05-constraints.md      # Critical do's and don'ts
├── 06-workflow.md         # How to work with Claude Code
└── 07-expectations.md     # Quality bar & calibration signals
```

## Why split modules?

แทนที่จะมี monolithic CLAUDE.md ใหญ่ ๆ:

✅ **Token efficient** — Claude Code โหลดเฉพาะ module ที่ต้องการ
✅ **Easier to update** — แก้ section หนึ่งไม่กระทบอย่างอื่น
✅ **Focused signal** — แต่ละ module มี purpose ชัด
✅ **Reusable** — `04-standards.md`, `06-workflow.md` ใช้ข้าม project ได้
✅ **Better diffs** — git review ง่ายขึ้น

## How Claude Code reads these

`CLAUDE.md` ใน project root อ้างอิง modules เหล่านี้ผ่าน `@import` syntax:

```markdown
@.claude/01-project.md
@.claude/02-stack.md
...
```

Claude Code จะอ่านทั้งหมดในตอนเริ่ม session

## Update Cadence

| Module | Update frequency |
|---|---|
| 01-project | Rarely (เปลี่ยนเมื่อ pivot จริง) |
| 02-stack | Sometimes (เปลี่ยนเมื่อ swap library) |
| 03-scope | Often (เปลี่ยนทุก phase) |
| 04-standards | Rarely (มี learning ใหม่) |
| 05-constraints | Sometimes |
| 06-workflow | Rarely |
| 07-expectations | Sometimes (calibrate ตาม learning) |

## Adding new modules

ถ้าต้องการ context ใหม่:

1. สร้างไฟล์ `.claude/0X-name.md`
2. เพิ่ม `@.claude/0X-name.md` ใน CLAUDE.md
3. Update README นี้
4. Commit
