# 🇹🇭 Thai Legal AI

> Open-source RAG system สำหรับกฎหมายไทย — รันได้บน GPU บ้าน

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Status: Phase 1 — In Development](https://img.shields.io/badge/status-Phase%201%20WIP-orange)]()

## ⚠️ ข้อความปฏิเสธความรับผิดชอบ

ระบบนี้เป็น **เครื่องมือเพื่อการศึกษาและอ้างอิงเท่านั้น** ไม่ใช่คำปรึกษาทางกฎหมาย
สำหรับเรื่องสำคัญ โปรดปรึกษาทนายความหรือหน่วยงานที่เกี่ยวข้อง

อ่านรายละเอียดที่ [DISCLAIMER.md](./DISCLAIMER.md)

## 🎯 Project Goal

สร้าง AI ที่ตอบคำถามกฎหมายไทยสำหรับชีวิตประจำวัน โดย:

- ✅ **อ้างอิงตัวบทกฎหมายจริง** (ไม่ hallucinate)
- ✅ **รันได้บน GPU บ้าน** (8GB+ VRAM)
- ✅ **ใช้ฟรีตลอดไป** (open source, MIT license)
- ✅ **ภาษาไทยธรรมดา** (เข้าใจง่าย)
- ✅ **Privacy-preserving** (รันใน local, ไม่ส่งข้อมูลออก)

## 🚧 สถานะปัจจุบัน

**Phase 1 (Week 1):** กำลัง build RAG pipeline พื้นฐาน

- [ ] Day 1: Scrape Thai laws
- [ ] Day 2: Parse + structure
- [ ] Day 3: Embedding + indexing
- [ ] Day 4: Retrieval pipeline
- [ ] Day 5: LLM integration
- [ ] Day 6: Eval + polish
- [ ] Day 7: Ship + blog post

## 🛠️ Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.12+ |
| LLM | Typhoon-7B (Q4_K_M GGUF) |
| Embedding | BGE-M3 |
| Reranker | BGE-reranker-v2-m3 |
| Vector DB | PostgreSQL + pgvector |
| Backend | FastAPI |
| UI | Gradio |
| Inference | vLLM (cloud) / llama.cpp (local) |

## 🚀 Quickstart

> 🚧 ยังไม่พร้อมใช้ — กลับมาดูใน Day 7

```bash
# จะอัปเดตเมื่อ Phase 1 เสร็จ
```

## 📚 Data Source

กฎหมายไทยทุกฉบับเป็น **public domain** ตาม
มาตรา 7 พ.ร.บ.ลิขสิทธิ์ พ.ศ. 2537

แหล่งข้อมูลหลัก:
- [krisdika.go.th](https://www.krisdika.go.th) — สำนักงานคณะกรรมการกฤษฎีกา

## 🤝 Contributing

โปรเจกต์นี้ open ต่อทุกคน หลังจาก Phase 1 เสร็จ จะมีไกด์ contribution

## 📜 License

MIT License — see [LICENSE](./LICENSE)

## ⚖️ Legal

โปรเจกต์นี้ไม่มีความเกี่ยวข้องกับหน่วยงานราชการใด ๆ
ข้อมูลที่ใช้เป็น public domain ตามกฎหมายไทย

อ่านรายละเอียดที่ [DISCLAIMER.md](./DISCLAIMER.md)
