"""Start the Thai Legal AI Gradio web interface.

Usage:
    uv run python scripts/run_gradio.py
    uv run python scripts/run_gradio.py --port 7860
    uv run python scripts/run_gradio.py --share
"""

import sys

import gradio as gr
from rich.console import Console

from app.gradio_ui import CSS, create_app

console = Console()


def main() -> None:
    """Parse args and launch Gradio."""
    port = 7860
    share = False
    args = sys.argv[1:]

    if "--port" in args:
        idx = args.index("--port")
        if idx + 1 < len(args):
            port = int(args[idx + 1])

    if "--share" in args:
        share = True

    console.print("[bold]Starting Thai Legal AI Gradio UI[/bold]")
    console.print(f"  Local: http://127.0.0.1:{port}")
    if share:
        console.print("  Share: enabled (will generate public URL)")

    app = create_app()
    app.launch(
        server_name="0.0.0.0",
        server_port=port,
        share=share,
        show_error=True,
        theme=gr.themes.Soft(),
        css=CSS,
    )


if __name__ == "__main__":
    main()
