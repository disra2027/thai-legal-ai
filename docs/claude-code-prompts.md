# Claude Code Kick-off Prompts

> เก็บ prompts ที่จะใช้กับ Claude Code ทุก ๆ Day

---

## Initial Kick-off (ส่งครั้งแรก)

```
อ่าน CLAUDE.md ก่อน จากนั้นตอบกลับด้วย:

1. สรุป project ในย่อหน้าเดียว (เช็คว่าเข้าใจถูก)
2. ระบุ Day 1 task หลัก ๆ ที่จะทำ
3. รายชื่อไฟล์ที่ต้องสร้างสำหรับ Day 1 (ห้ามสร้าง Day อื่น)
4. คำถามที่อยากถามก่อนเริ่ม (ถ้ามี)

อย่าเพิ่งเริ่มเขียน code ใด ๆ จนกว่าจะ confirm เข้าใจตรงกัน
```

---

## Day 1: Scraping (ส่งหลัง confirm plan)

```
เริ่ม Day 1: Scraping Thai Laws

Task: Build scraper สำหรับ krisdika.go.th 
เริ่มที่ ประมวลกฎหมายแพ่งและพาณิชย์ (1,755 มาตรา)

ขั้นตอน:
1. ก่อน scrape ใด ๆ — อ่าน robots.txt ของ krisdika.go.th
2. Recon: หา URL pattern + HTML structure ของหน้าแสดงมาตรา
3. ทดสอบ fetch 1 มาตรา → parse → output JSONL ตาม schema (app/models.py)
4. แสดงผลให้ดูก่อน scale up
5. ถ้าผมอนุมัติ → scrape ทั้ง ประมวลแพ่งฯ
6. Rate limit: 2 seconds per request minimum

Constraints:
- ห้าม start scrape เต็ม batch จนกว่าผมจะดู sample ก่อน
- Use httpx (async) + beautifulsoup4 + tenacity (retry)
- Cache HTML files ใน data/raw/civil_commercial/
- Output JSONL ที่ data/parsed/civil_commercial.jsonl
- Logging ผ่าน rich

ติด stop ถ้า:
- robots.txt block scraping
- HTML structure ซับซ้อนเกินกว่า parse ได้ในวันนี้
- Rate limit ทำให้ใช้เวลา > 4 ชม.

เริ่มจากขั้น 1: อ่าน robots.txt และรายงานผลให้ผมดู
```

---

## Daily Check-out Prompt (ส่งทุกสิ้นวัน)

```
สรุป Day [N]:

1. ทำอะไรไปบ้างวันนี้
2. ติดอะไรหรือมีอะไรที่ skip ไป
3. Output ได้อะไร (file path, data size, etc.)
4. พรุ่งนี้ Day [N+1] ตามแผนเดิม OK ไหม หรือต้องปรับ

จากนั้น:
- Update README ส่วน "สถานะปัจจุบัน"
- Update CLAUDE.md ถ้ามี learning ใหม่
- Git commit ด้วย commit message ที่ดี (conventional commits)
- Push ขึ้น GitHub
```

---

## Push-back Prompt (ใช้เมื่อ Claude Code over-engineer)

```
หยุดก่อน — รื้อ [thing] ออก

CLAUDE.md บอกว่า Phase 1 ไม่ต้อง [thing]
เอาแบบ flat / minimal ก่อน
เก็บ idea ไว้ใน docs/ideas-parking-lot.md ถ้าน่าสนใจ
```

---

## Stuck Prompt (ใช้เมื่อ Claude Code stuck)

```
หยุดทำ — แสดง:
1. ปัญหาที่เจอตอนนี้
2. สิ่งที่ลองไปแล้ว
3. Sample data/error ที่เกี่ยวข้อง

ผมจะช่วยตัดสินใจว่าจะไปทางไหนต่อ
```

---

## Tips

- ตอบ Claude Code สั้น ๆ ตรงประเด็น
- Verify output ก่อน approve เสมอ
- Push back ตรง ๆ เมื่อ over-engineer
- ใช้ daily check-out ทุกวัน เพื่อ track progress
- Update CLAUDE.md ทุก 2-3 วัน เมื่อเรียนรู้ pattern ใหม่
