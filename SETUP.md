# 🚀 Setup Guide — ก่อน Day 1

> ทำตามนี้ก่อนเปิด Claude Code พรุ่งนี้

## ✅ Checklist (ใช้เวลา ~30-45 นาที)

### 1. Extract Files

```bash
# ถ้าได้ zip มา
unzip thai-legal-ai.zip
cd thai-legal-ai
```

### 2. Init Git + GitHub

```bash
git init
git add .
git commit -m "chore: initial project scaffold"

# สร้าง GitHub repo (ใช้ gh CLI)
gh repo create thai-legal-ai --public \
  --description "Open-source RAG for Thai laws" \
  --source=. --remote=origin --push

# หรือสร้างเองที่ github.com/new แล้ว:
# git remote add origin https://github.com/YOUR_USERNAME/thai-legal-ai.git
# git branch -M main
# git push -u origin main
```

### 3. Install uv (ถ้ายังไม่มี)

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 4. Setup Python environment

```bash
# Pin Python version
uv python pin 3.12

# Sync dependencies (creates .venv automatically)
uv sync
```

### 5. Setup Database (Docker)

```bash
# Start Postgres + pgvector
docker compose up -d

# Verify
docker compose ps
docker compose logs postgres | tail -20

# Test connection
docker compose exec postgres psql -U dev -d thai_legal -c "SELECT version();"
```

### 6. Setup .env

```bash
cp .env.example .env

# แก้ scraper user agent ใส่ GitHub URL ของพี่
# SCRAPER_USER_AGENT=ThaiLegalAI-Educational-Bot/1.0 (+https://github.com/YOUR_USERNAME/thai-legal-ai)
```

### 7. Test imports

```bash
uv run python -c "from app.config import settings; print(settings.database_url)"
uv run python -c "from app.models import LawSection; print(LawSection.model_json_schema())"
```

### 8. AMD Developer Cloud (สำหรับ Day 5)

```
□ สมัคร AMD AI Developer Program — https://www.amd.com/en/developer
□ สมัคร DigitalOcean (ถ้ายังไม่มี)
□ Request 25-hour MI300X credit ($50 worth)
□ ทดสอบ spin up + DESTROY 1 droplet เพื่อให้แน่ใจว่าใช้งานได้
□ จด credit balance + expiry date
```

---

## 🎯 พรุ่งนี้เช้า (Day 1 Start)

```bash
# 1. เปิด terminal ที่ root ของ project
cd thai-legal-ai

# 2. เปิด Claude Code
claude

# 3. ส่ง initial kick-off prompt (จาก docs/claude-code-prompts.md)
# (ก๊อปจาก section "Initial Kick-off")

# 4. Verify Claude Code เข้าใจตรง

# 5. ส่ง Day 1 prompt
# (ก๊อปจาก section "Day 1: Scraping")

# 6. ลุย!
```

---

## 🆘 Troubleshooting

### Docker ไม่ start
```bash
# Mac/Windows: เปิด Docker Desktop ก่อน
# Linux:
sudo systemctl start docker
```

### Port 5432 ใช้อยู่
```bash
# แก้ docker-compose.yml เปลี่ยน port mapping เป็น "5433:5432"
# แล้วแก้ .env: DATABASE_URL=...localhost:5433/...
```

### uv ไม่เจอ Python 3.12
```bash
uv python install 3.12
uv python pin 3.12
uv sync
```

### gh CLI ไม่มี
```bash
# Mac: brew install gh
# Windows: winget install --id GitHub.cli
# Linux: ดู https://github.com/cli/cli#installation
gh auth login
```

---

## 📋 Daily Workflow

### เช้า
1. `cd thai-legal-ai`
2. `docker compose up -d` (ถ้ายังไม่ได้ start)
3. เปิด Claude Code
4. ดู Day N prompt ใน `docs/claude-code-prompts.md`

### สิ้นวัน
1. ส่ง Daily Check-out prompt
2. Review สิ่งที่ทำได้
3. Git push
4. ปิด Docker (`docker compose down`) ถ้าไม่ใช้แล้ว
5. ปิด AMD Cloud droplet (ถ้าเปิดอยู่) — **DESTROY ไม่ใช่ stop**

---

## 🚨 Stop Conditions

หยุด Phase 1 ถ้า:
- Day 3 จบ ยังไม่ได้ data ที่ใช้ได้
- Day 5 จบ retrieval accuracy < 70%
- Day 6 จบ ติดปัญหา hosting

ไม่ใช่ failure — เป็น learning opportunity → adjust scope

---

โชคดีครับ! 💪
