# 05 — Critical Constraints

## Data Scraping

### MUST DO

- **Respect robots.txt** — check ก่อน scrape ทุกครั้ง
- **Rate limit:** อย่างน้อย 1 request per 2 seconds
- **User-Agent:** ระบุชัดว่าเป็น educational bot พร้อม contact URL
- **Cache aggressively** — ไม่ fetch ซ้ำถ้ามีอยู่แล้ว
- **Save raw HTML** — ใน `data/raw/` สำหรับ debugging

### MUST NOT

- ❌ Bypass authentication / paywalls
- ❌ Overload server (parallel requests, no delay)
- ❌ Scrape PII or restricted content
- ❌ Distribute raw scraped HTML (เก็บ local เท่านั้น)

### Source Priority

1. **krisdika.go.th** (primary) — สำนักงานคณะกรรมการกฤษฎีกา
2. **ratchakitcha.soc.go.th** (secondary) — ราชกิจจานุเบกษา
3. **rd.go.th** (specific) — กรมสรรพากร (สำหรับภาษี)

## Legal Compliance

### Disclaimer Requirements

ทุก output ที่ user เห็นต้องมี disclaimer:

- README — มี section ใหญ่
- Web UI — banner ทุกหน้า
- LLM system prompt — refuse legal advice
- API response — include disclaimer field

### Citation Requirements

LLM **ต้อง** cite มาตราจริงทุกครั้ง:

- ห้าม hallucinate มาตรา
- ถ้าไม่มีใน retrieved context → ตอบ "ไม่พบข้อมูล"
- รูปแบบ: `[ชื่อกฎหมาย] มาตรา [เลข]: "[ข้อความจริง]"`
- Link ไป source URL ถ้ามี

### Refuse to Provide

LLM ต้อง refuse:

- ❌ คำปรึกษา specific case ("ผมโดน...ทำยังไงดี")
- ❌ การตีความ ambiguous กฎหมาย
- ❌ การ forecast ผลคำพิพากษา
- ❌ Strategy การฟ้องร้อง

แทนที่จะตอบ → แนะนำให้ปรึกษาทนาย/หน่วยงานที่เกี่ยวข้อง

## Privacy

- **ไม่เก็บ personal data** ของ user
- **ไม่ log query** ที่มี PII (ชื่อ, เลขบัตร, ที่อยู่)
- **Rate limit** ที่ API level เพื่อกัน abuse
- **No analytics tracking** — keep it simple

## Security

- **Secrets ใน .env** เท่านั้น — ห้ามใส่ในโค้ด
- **API keys ห้าม commit** — ใช้ .env ที่ gitignored
- **Input validation** — ทุก user input ผ่าน Pydantic
- **SQL injection prevention** — ใช้ SQLAlchemy parameterized queries
- **Rate limiting** ทั้งระดับ IP และ user

## Hosting / Deployment

### Free tier preferred

- Gradio Spaces (HuggingFace) — primary demo
- Railway $5/month — fallback
- Vercel — สำหรับ static (ถ้าต้องการ)

### NOT acceptable

- ❌ Heroku free tier (ปิดแล้ว)
- ❌ Self-hosted on home network (unstable)
- ❌ Paid hosting > $20/month (เกิน budget)

## Performance Targets

- **Query latency p95:** < 5 seconds (acceptable for legal Q&A)
- **Citation accuracy:** > 95% (no hallucinated มาตรา)
- **Retrieval recall@5:** > 80%
- **Concurrent users:** ≥ 10 (for demo)
