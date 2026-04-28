# 01 — Project Identity

## What This Is

Thai Legal AI เป็น open-source RAG system สำหรับ กฎหมายไทย ที่:

- ✅ ตอบคำถามกฎหมายไทยสำหรับชีวิตประจำวัน
- ✅ อ้างอิงตัวบทกฎหมายจริง (cite source ทุกครั้ง)
- ✅ รันได้บน GPU บ้าน (8GB+ VRAM)
- ✅ Privacy-preserving (รัน local, ไม่ส่งข้อมูลออก)
- ✅ ใช้ฟรีตลอดไป (MIT license)

## What This Is NOT

- ❌ ไม่ใช่คำปรึกษาทางกฎหมาย
- ❌ ไม่ใช่ commercial product
- ❌ ไม่ใช่ replacement สำหรับทนายความ
- ❌ ไม่เกี่ยวข้องกับหน่วยงานราชการใด ๆ

## Target User

คนไทยทั่วไปที่:
- มีคำถามกฎหมายในชีวิตประจำวัน
- อยากเข้าใจสิทธิ์ของตัวเอง
- ต้องการ reference ก่อนปรึกษาทนาย
- อยากรัน AI ของตัวเองที่บ้าน (privacy)

## Success Criteria (Phase 1)

- ตอบคำถามกฎหมายในชีวิตประจำวันได้ accurate
- Citation ถูก 100% (ไม่ hallucinate มาตรา)
- รันบน RTX 4080 Super (16GB) ได้
- Demo public ใช้ได้
- คนไทยใช้แล้วรู้สึกว่ามีประโยชน์
