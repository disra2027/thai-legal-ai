"""Start the Thai Legal AI FastAPI server.

Usage:
    uv run python scripts/run_api.py
    uv run python scripts/run_api.py --port 8080
    uv run python scripts/run_api.py --host 0.0.0.0 --port 8080
"""

import sys

import uvicorn


def main() -> None:
    """Parse args and start uvicorn."""
    host = "127.0.0.1"
    port = 8900
    args = sys.argv[1:]

    if "--host" in args:
        idx = args.index("--host")
        if idx + 1 < len(args):
            host = args[idx + 1]

    if "--port" in args:
        idx = args.index("--port")
        if idx + 1 < len(args):
            port = int(args[idx + 1])

    print(f"Starting Thai Legal AI API on {host}:{port}")
    print(f"  Docs: http://{host}:{port}/docs")
    print(f"  Health: http://{host}:{port}/health")

    uvicorn.run(
        "app.api:app",
        host=host,
        port=port,
        reload=True,
    )


if __name__ == "__main__":
    main()
