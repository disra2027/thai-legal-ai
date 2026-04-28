"""Gradio web interface for Thai Legal AI.

Provides a simple Thai-language UI for asking legal questions.
Shows answer, citations with section numbers, and a disclaimer banner.

Usage:
    uv run python scripts/run_gradio.py
"""

import asyncio

import gradio as gr
from rich.console import Console

from app.llm import DISCLAIMER, Citation, QAResponse
from app.qa import ask

console = Console()

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

APP_TITLE = "Thai Legal AI"
APP_DESCRIPTION = "ระบบตอบคำถามกฎหมายไทยแบบ RAG (Retrieval-Augmented Generation) อ้างอิงตัวบทกฎหมายจริง"

DISCLAIMER_HTML = (
    '<div style="background-color: #fff3cd; border: 1px solid #ffc107; '
    "border-radius: 8px; padding: 12px 16px; margin-bottom: 16px; "
    'font-size: 14px; color: #856404;">'
    "<strong>คำเตือน:</strong> " + DISCLAIMER + "</div>"
)

CSS = """
.disclaimer-banner {
    background-color: #fff3cd;
    border: 1px solid #ffc107;
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 16px;
    font-size: 14px;
    color: #856404;
}
.citation-box {
    background-color: #f8f9fa;
    border: 1px solid #dee2e6;
    border-radius: 6px;
    padding: 10px 14px;
    margin: 6px 0;
    font-size: 13px;
}
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def _format_citations(citations: list[Citation]) -> str:
    """Format citations as markdown."""
    if not citations:
        return "*ไม่พบมาตราที่เกี่ยวข้อง*"

    parts: list[str] = []
    for i, c in enumerate(citations, start=1):
        url_link = f"[ดูต้นฉบับ]({c.source_url})" if c.source_url else ""
        parts.append(f"**{i}. {c.law_name} {c.section_label}**\n> {c.text_snippet}...\n{url_link}")
    return "\n\n".join(parts)


def _format_metadata(response: QAResponse) -> str:
    """Format retrieval metadata."""
    llm_label = "LLM" if response.llm_used else "Template"
    return (
        f"**โหมดตอบ:** {llm_label} | "
        f"**เวลาค้นหา:** {response.retrieval_ms:.0f} ms | "
        f"**จำนวนมาตราอ้างอิง:** {len(response.citations)}"
    )


# ---------------------------------------------------------------------------
# Main handler
# ---------------------------------------------------------------------------


async def _handle_question(
    question: str,
    use_llm: bool,
) -> tuple[str, str, str, str]:
    """Process a question and return formatted outputs.

    Returns:
        Tuple of (answer, citations_md, metadata, disclaimer_html)
    """
    if not question or not question.strip():
        return (
            "กรุณาพิมพ์คำถามก่อน",
            "",
            "",
            DISCLAIMER_HTML,
        )

    console.log(f"[bold]Gradio query:[/bold] {question}")

    response = await ask(
        question=question.strip(),
        top_k=5,
        use_llm=use_llm,
    )

    answer = response.answer
    citations_md = _format_citations(response.citations)
    metadata = _format_metadata(response)

    return answer, citations_md, metadata, DISCLAIMER_HTML


def handle_question(
    question: str,
    use_llm: bool,
) -> tuple[str, str, str, str]:
    """Sync wrapper for the async handler (Gradio compatibility)."""
    return asyncio.run(_handle_question(question, use_llm))


# ---------------------------------------------------------------------------
# Build Gradio UI
# ---------------------------------------------------------------------------


def create_app() -> gr.Blocks:
    """Create and configure the Gradio Blocks app."""
    with gr.Blocks(title=APP_TITLE) as demo:
        gr.Markdown(f"# {APP_TITLE}")
        gr.Markdown(APP_DESCRIPTION)

        # Disclaimer banner at top
        gr.HTML(value=DISCLAIMER_HTML)

        with gr.Row():
            with gr.Column(scale=3):
                question_input = gr.Textbox(
                    label="คำถามกฎหมาย",
                    placeholder="เช่น: จ้างแรงงานคืออะไร, ลักทรัพย์มีโทษอย่างไร",
                    lines=2,
                    max_lines=4,
                )
            with gr.Column(scale=1):
                use_llm_checkbox = gr.Checkbox(
                    label="ใช้ LLM ตอบ (ถ้ามี)",
                    value=True,
                )
                submit_btn = gr.Button(
                    "ถามเลย",
                    variant="primary",
                    size="lg",
                )

        # Output sections
        metadata_output = gr.Markdown(label="ข้อมูลการค้นหา")

        with gr.Tabs():
            with gr.TabItem("คำตอบ"):
                answer_output = gr.Markdown(label="คำตอบ")

            with gr.TabItem("มาตราที่อ้างอิง"):
                citations_output = gr.Markdown(label="มาตราที่อ้างอิง")

        # Disclaimer at bottom
        disclaimer_bottom = gr.HTML(value=DISCLAIMER_HTML)

        # Example questions
        gr.Examples(
            examples=[
                ["จ้างแรงงานคืออะไร"],
                ["ลักทรัพย์มีโทษอย่างไร"],
                ["ลูกจ้างมีสิทธิ์ลาป่วยกี่วัน"],
                ["สัญญาซื้อขายคืออะไร"],
                ["ผู้บริโภคมีสิทธิ์อะไรบ้าง"],
            ],
            inputs=[question_input],
            label="ตัวอย่างคำถาม",
        )

        # Wire up the handler
        submit_btn.click(
            fn=handle_question,
            inputs=[question_input, use_llm_checkbox],
            outputs=[answer_output, citations_output, metadata_output, disclaimer_bottom],
        )

        # Also submit on Enter key
        question_input.submit(
            fn=handle_question,
            inputs=[question_input, use_llm_checkbox],
            outputs=[answer_output, citations_output, metadata_output, disclaimer_bottom],
        )

    return demo
