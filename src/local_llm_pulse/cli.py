"""Command-line interface."""

from __future__ import annotations

import argparse
import json
import sys

from .core import run_checks


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="local-llm-pulse",
        description="Check a local OpenAI-compatible LLM server (llama.cpp, Ollama, LM Studio...).",
    )
    parser.add_argument("--base-url", default="http://127.0.0.1:8080",
                        help="server base URL without /v1 (default: %(default)s)")
    parser.add_argument("--model", default=None, help="model id for the chat check")
    parser.add_argument("--chat", action="store_true",
                        help="also send a tiny chat completion")
    parser.add_argument("--timeout", type=float, default=5.0,
                        help="timeout in seconds for the models check")
    parser.add_argument("--json", action="store_true", help="print JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    results = run_checks(args.base_url, model=args.model,
                         timeout=args.timeout, chat=args.chat)
    if args.json:
        print(json.dumps([r.to_dict() for r in results], indent=2))
    else:
        for result in results:
            mark = "OK " if result.ok else "FAIL"
            print(f"[{mark}] {result.name}: {result.detail} ({result.latency_ms:.0f} ms)")
    return 0 if all(r.ok for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
