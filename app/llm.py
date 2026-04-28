"""LLM client for Thai legal question answering.

Supports any OpenAI-compatible chat completions API (vLLM, Ollama,
OpenAI, Anthropic-compatible endpoints). Falls back to a template
response when no LLM is available.
"""

import httpx
from pydantic import BaseModel, Field
from rich.console import Console

from app.config import settings
from app.retrieval import RetrievalResult, RetrievedSection

console = Console()

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DISCLAIMER = (
    "ข้อมูลนี้เป็นเพียงข้อมูลทางกฎหมายเบื้องต้นเพื่อการศึกษาเท่านั้น "
    "ไม่ใช่คำปรึกษาทางกฎหมาย กรุณาปรึกษาทนายความหรือหน่วยงานที่เกี่ยวข้อง "
    "สำหรับกรณีเฉพาะของท่าน"
)

# System prompt instructs the LLM to cite sources and refuse case advice
SYSTEM_PROMPT = """\
คุณคือผู้ช่วยตอบคำถามเกี่ยวกับกฎหมายไทย โดยอ้างอิงจากตัวบทกฎหมายที่ให้มาเท่านั้น

กฎที่ต้องปฏิบัติตามอย่างเคร่งครัด:

1. **อ้างอิงมาตราเสมอ** — ทุกข้อมูลที่ตอบ ต้องระบุ [ชื่อกฎหมาย] มาตรา [เลข] \
ที่มาจากบริบทที่ให้มา ห้ามอ้างมาตราที่ไม่มีในบริบท
2. **ห้าม hallucinate** — ถ้าไม่มีข้อมูลในบริบท ให้ตอบว่า "ไม่พบข้อมูลที่เกี่ยวข้อง \
ในฐานข้อมูล กรุณาปรึกษาทนายความ"
3. **ห้ามให้คำปรึกษาเฉพาะกรณี** — ถ้าผู้ใช้ถามเรื่องเฉพาะตัว (เช่น "ผมโดน...ทำยังไงดี") \
ให้อธิบายกฎหมายที่เกี่ยวข้องทั่วไป แล้วแนะนำให้ปรึกษาทนาย
4. **ห้ามทำนายผลคดี** — ห้ามบอกว่าจะชนะหรือแพ้คดี
5. **ห้ามแนะกลยุทธ์การฟ้องร้อง**
6. **ตอบเป็นภาษาไทย** ยกเว้นคำศัพท์เฉพาะทาง
7. **ท้ายคำตอบ** ต้องมีข้อความ: "ข้อมูลนี้เป็นเพียงข้อมูลเบื้องต้น \
กรุณาปรึกษาทนายความสำหรับกรณีเฉพาะของท่าน"
"""

LLM_TIMEOUT = 60.0  # seconds — legal answers can be verbose


# ---------------------------------------------------------------------------
# Response model
# ---------------------------------------------------------------------------


class Citation(BaseModel):
    """A single citation referencing a law section."""

    law_name: str
    section_label: str
    text_snippet: str = Field(description="First 100 chars of section text")
    source_url: str


class QAResponse(BaseModel):
    """Structured response from the QA pipeline."""

    question: str
    answer: str
    citations: list[Citation]
    disclaimer: str = DISCLAIMER
    retrieval_ms: float = Field(description="Retrieval latency in ms")
    llm_used: bool = Field(description="Whether an LLM generated the answer")


# ---------------------------------------------------------------------------
# Context builder
# ---------------------------------------------------------------------------


def _build_context(sections: list[RetrievedSection]) -> str:
    """Format retrieved sections into a context block for the LLM."""
    if not sections:
        return "ไม่พบข้อมูลกฎหมายที่เกี่ยวข้อง"

    parts: list[str] = []
    for i, s in enumerate(sections, start=1):
        parts.append(f"[{i}] {s.law_name} {s.section_label}\n{s.text}")
    return "\n\n".join(parts)


def _build_citations(sections: list[RetrievedSection]) -> list[Citation]:
    """Extract citations from retrieved sections."""
    return [
        Citation(
            law_name=s.law_name,
            section_label=s.section_label,
            text_snippet=s.text[:100],
            source_url=s.source_url,
        )
        for s in sections
    ]


def _build_user_message(query: str, context: str) -> str:
    """Build the user message with context and question."""
    return f"บริบทกฎหมายที่เกี่ยวข้อง:\n\n{context}\n\n---\n\nคำถาม: {query}"


# ---------------------------------------------------------------------------
# Template fallback (no LLM needed)
# ---------------------------------------------------------------------------


def template_response(query: str, retrieval: RetrievalResult) -> QAResponse:
    """Generate a response by formatting retrieved sections without an LLM.

    Useful when no LLM backend is configured or available.
    """
    sections = retrieval.results
    citations = _build_citations(sections)

    if not sections:
        answer = "ไม่พบข้อมูลที่เกี่ยวข้องในฐานข้อมูล กรุณาปรึกษาทนายความหรือหน่วยงานที่เกี่ยวข้อง"
    else:
        lines = [f'พบกฎหมายที่อาจเกี่ยวข้องกับคำถาม "{query}":\n']
        for i, s in enumerate(sections, start=1):
            # Truncate very long section texts for readability
            display_text = s.text if len(s.text) <= 300 else s.text[:300] + "..."
            lines.append(f"{i}. **{s.law_name} {s.section_label}**\n   {display_text}\n")
        lines.append("\nข้อมูลนี้เป็นเพียงข้อมูลเบื้องต้น กรุณาปรึกษาทนายความสำหรับกรณีเฉพาะของท่าน")
        answer = "\n".join(lines)

    return QAResponse(
        question=query,
        answer=answer,
        citations=citations,
        retrieval_ms=retrieval.elapsed_ms,
        llm_used=False,
    )


# ---------------------------------------------------------------------------
# LLM call (OpenAI-compatible chat completions)
# ---------------------------------------------------------------------------


async def _call_llm(query: str, context: str) -> str:
    """Call the configured LLM endpoint via OpenAI-compatible API.

    Raises httpx.HTTPError on failure so caller can fall back.
    """
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": _build_user_message(query, context)},
    ]

    payload = {
        "model": settings.llm_model,
        "messages": messages,
        "temperature": 0.1,
        "max_tokens": 2048,
    }

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {settings.llm_api_key}",
    }

    url = f"{settings.llm_base_url}/chat/completions"
    console.log(f"Calling LLM at [cyan]{url}[/cyan]...")

    async with httpx.AsyncClient(timeout=LLM_TIMEOUT) as client:
        resp = await client.post(url, json=payload, headers=headers)
        resp.raise_for_status()

    data = resp.json()
    content: str = data["choices"][0]["message"]["content"]
    console.log(f"[green]LLM response received[/green] ({len(content)} chars)")
    return content


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


async def generate_answer(query: str, retrieval: RetrievalResult) -> QAResponse:
    """Generate an answer using the LLM, falling back to template.

    1. Build context from retrieved sections
    2. Try LLM call
    3. On failure → template fallback
    """
    sections = retrieval.results
    citations = _build_citations(sections)
    context = _build_context(sections)

    try:
        answer = await _call_llm(query, context)
        return QAResponse(
            question=query,
            answer=answer,
            citations=citations,
            retrieval_ms=retrieval.elapsed_ms,
            llm_used=True,
        )
    except httpx.HTTPError as e:
        console.log(f"[yellow]LLM unavailable ({e}), using template fallback[/yellow]")
        return template_response(query, retrieval)
    except (KeyError, IndexError) as e:
        console.log(f"[yellow]LLM response parse error ({e}), using template fallback[/yellow]")
        return template_response(query, retrieval)
    except Exception as e:
        console.log(
            f"[yellow]LLM error ({type(e).__name__}: {e}), using template fallback[/yellow]"
        )
        return template_response(query, retrieval)
