"""Command-line interface."""

from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

from . import __version__
from .benchmark import DEFAULT_PROMPT, run_benchmark, write_reports
from .client import OllamaClient, OllamaError


def _positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def _nonnegative_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if number < 0:
        raise argparse.ArgumentTypeError("must be zero or greater")
    return number


def _positive_float(value: str) -> float:
    try:
        number = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a number") from exc
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("must be a finite number greater than 0")
    return number


def _client(args: argparse.Namespace) -> OllamaClient:
    host = args.host or os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
    return OllamaClient(host=host, timeout=args.timeout)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ollama-bench",
        description="Benchmark locally installed Ollama models and export reports.",
    )
    parser.add_argument("--version", action="version", version=f"ollama-bench {__version__}")
    parser.add_argument("--host", help="Ollama base URL (default: OLLAMA_HOST or http://127.0.0.1:11434)")
    parser.add_argument("--timeout", type=_positive_float, default=300.0, help="HTTP timeout in seconds (default: 300)")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list", help="List models installed in Ollama")

    run_parser = subparsers.add_parser("run", help="Run the benchmark")
    run_parser.add_argument("--models", help="Comma-separated model names; default is all installed models")
    run_parser.add_argument("--rounds", type=_positive_int, default=3, help="Measured runs per model (default: 3)")
    run_parser.add_argument("--warmup", type=_nonnegative_int, default=1, help="Warm-up runs per model (default: 1)")
    run_parser.add_argument("--num-predict", type=_positive_int, default=128, help="Maximum generated tokens per run (default: 128)")
    run_parser.add_argument("--prompt", default=DEFAULT_PROMPT, help="Prompt used for every model")
    run_parser.add_argument("--output", default="reports/benchmark", help="Output file prefix (default: reports/benchmark)")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        client = _client(args)
        if args.command == "list":
            models = client.list_models()
            if not models:
                print("No local models found. Pull one first, e.g. ollama pull qwen2.5:3b")
                return 0
            print(f"Found {len(models)} model(s):")
            for item in models:
                name = item.get("name", "(unknown name)")
                size = item.get("size")
                size_text = f" ({size / (1024 ** 3):.2f} GiB)" if isinstance(size, (int, float)) else ""
                print(f"- {name}{size_text}")
            return 0

        available = client.list_models()
        installed_names = [str(item["name"]) for item in available if item.get("name")]
        if args.models:
            requested = [name.strip() for name in args.models.split(",") if name.strip()]
            if not requested:
                parser.error("--models did not contain any model names")
            models = requested
        else:
            models = installed_names
        if not models:
            print("No local models found. Pull a model first, e.g. ollama pull qwen2.5:3b", file=sys.stderr)
            return 1

        print(f"Benchmarking {len(models)} model(s): {', '.join(models)}")
        report = run_benchmark(
            client,
            models,
            prompt=args.prompt,
            rounds=args.rounds,
            warmup=args.warmup,
            num_predict=args.num_predict,
        )
        json_path, md_path = write_reports(report, Path(args.output))
        print("\nResults:")
        for item in report["results"]:
            summary = item["summary"]
            speed = summary.get("median_tokens_per_second")
            speed_text = f"{speed} tokens/s" if speed is not None else "N/A"
            print(f"- {item['model']}: {item['status']} — {speed_text}")
            if item.get("error"):
                print(f"  Error: {item['error']}")
        print(f"\nJSON report: {json_path}")
        print(f"Markdown report: {md_path}")
        return 0 if any(item["status"] == "ok" for item in report["results"]) else 1
    except (OllamaError, OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
