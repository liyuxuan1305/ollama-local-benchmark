"""Benchmark orchestration and report generation."""

from __future__ import annotations

import json
import math
import platform
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import __version__
from .client import OllamaClient, OllamaError

DEFAULT_PROMPT = (
    "Explain in clear, concise language how a reusable rocket reaches orbit. "
    "Mention thrust, gravity, horizontal velocity, and why staging can help."
)


def _number(value: Any) -> float | None:
    try:
        return float(value)
    except (OverflowError, TypeError, ValueError):
        return None


def _response_number(response: dict[str, Any], field: str) -> float | None:
    value = response.get(field)
    if value is None:
        return None
    number = _number(value)
    if number is None or not math.isfinite(number) or number < 0:
        raise OllamaError(f"Ollama returned an invalid {field!r} value")
    return number


def _response_count(response: dict[str, Any], field: str) -> int | None:
    value = _response_number(response, field)
    if value is not None and not value.is_integer():
        raise OllamaError(f"Ollama returned a non-integer {field!r} value")
    return int(value) if value is not None else None


def _summarize(samples: list[dict[str, Any]]) -> dict[str, Any]:
    wall = [s["wall_time_seconds"] for s in samples if s.get("wall_time_seconds") is not None]
    rates = [s["tokens_per_second"] for s in samples if s.get("tokens_per_second") is not None]
    return {
        "successful_runs": len(samples),
        "median_wall_time_seconds": round(statistics.median(wall), 3) if wall else None,
        "median_tokens_per_second": round(statistics.median(rates), 2) if rates else None,
        "mean_tokens_per_second": round(statistics.mean(rates), 2) if rates else None,
    }


def run_benchmark(
    client: OllamaClient,
    models: list[str],
    prompt: str = DEFAULT_PROMPT,
    rounds: int = 3,
    warmup: int = 1,
    num_predict: int = 128,
) -> dict[str, Any]:
    if rounds < 1:
        raise ValueError("rounds must be at least 1")
    if warmup < 0:
        raise ValueError("warmup cannot be negative")
    if num_predict < 1:
        raise ValueError("num_predict must be at least 1")
    if not models or any(not isinstance(model, str) or not model.strip() for model in models):
        raise ValueError("models must contain at least one non-empty model name")

    results: list[dict[str, Any]] = []
    for model in models:
        entry: dict[str, Any] = {"model": model, "runs": [], "warmup_runs": warmup}
        phase = "warmup"
        try:
            for _ in range(warmup):
                client.generate(model, prompt, num_predict=num_predict)
            for run_index in range(1, rounds + 1):
                phase = "measured run"
                started = time.perf_counter()
                response = client.generate(model, prompt, num_predict=num_predict)
                wall_seconds = time.perf_counter() - started
                if not isinstance(response, dict):
                    raise OllamaError("Ollama returned an unexpected generate response")
                eval_count = _response_count(response, "eval_count")
                eval_duration_ns = _response_number(response, "eval_duration")
                prompt_count = _response_count(response, "prompt_eval_count")
                total_duration_ns = _response_number(response, "total_duration")
                rate = None
                if eval_count is not None and eval_duration_ns and eval_duration_ns > 0:
                    rate = eval_count / (eval_duration_ns / 1_000_000_000)
                entry["runs"].append(
                    {
                        "run": run_index,
                        "wall_time_seconds": round(wall_seconds, 4),
                        "prompt_tokens": int(prompt_count) if prompt_count is not None else None,
                        "generated_tokens": eval_count,
                        "generation_time_seconds": round(eval_duration_ns / 1_000_000_000, 4)
                        if eval_duration_ns is not None else None,
                        "tokens_per_second": round(rate, 2) if rate is not None else None,
                        "total_time_seconds": round(total_duration_ns / 1_000_000_000, 4)
                        if total_duration_ns is not None else None,
                    }
                )
            entry["summary"] = _summarize(entry["runs"])
            entry["status"] = "ok"
        except Exception as exc:
            entry["status"] = "error"
            entry["error"] = f"{type(exc).__name__}: {exc}"
            entry["failure_stage"] = phase
            if phase == "measured run":
                entry["failure_run"] = run_index
            entry["summary"] = _summarize(entry["runs"])
        results.append(entry)

    return {
        "benchmark_version": __version__,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ollama_host": client.host,
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
        },
        "settings": {
            "rounds": rounds,
            "warmup_runs": warmup,
            "num_predict": num_predict,
            "temperature": 0,
            "prompt": prompt,
        },
        "results": results,
    }


def write_reports(report: dict[str, Any], output_prefix: str | Path) -> tuple[Path, Path]:
    prefix = Path(output_prefix)
    prefix.parent.mkdir(parents=True, exist_ok=True)
    json_path = prefix.with_suffix(".json")
    md_path = prefix.with_suffix(".md")
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Ollama Local Benchmark Report",
        "",
        f"- **Created:** {report['created_at']}",
        f"- **Ollama host:** `{report['ollama_host']}`",
        f"- **Rounds:** {report['settings']['rounds']} (after {report['settings']['warmup_runs']} warm-up run(s))",
        f"- **Requested output tokens:** {report['settings']['num_predict']}",
        "",
        "## Results",
        "",
        "| Model | Status | Median generation speed (tokens/s) | Median request time (s) | Successful runs |",
        "|---|---:|---:|---:|---:|",
    ]
    for item in report["results"]:
        summary = item.get("summary", {})
        speed = summary.get("median_tokens_per_second")
        wall = summary.get("median_wall_time_seconds")
        lines.append(
            f"| `{item['model']}` | {item['status']} | "
            f"{speed if speed is not None else 'N/A'} | "
            f"{wall if wall is not None else 'N/A'} | {summary.get('successful_runs', 0)} |"
        )
        if item.get("error"):
            stage = item.get("failure_stage")
            run = item.get("failure_run")
            location = f" during {stage}" + (f" {run}" if run else "") if stage else ""
            lines.extend(["", f"> **Error for `{item['model']}`{location}:** {item['error']}"])
    lines.extend(
        [
            "",
            "## Methodology",
            "",
            "Each model is warmed up first, then prompted sequentially for the configured number of measured runs. "
            "Generation speed is calculated as `eval_count / (eval_duration / 1e9)`, using timing fields returned by Ollama. "
            "Median values are reported to reduce the influence of unusually slow or fast runs.",
            "",
            "## Notes",
            "",
            "- Results depend on hardware, model quantization, context length, temperature, and system load.",
            "- Compare models on the same machine with the same settings.",
            "- A model that failed to load or complete a run is marked as `error`; inspect the JSON for details.",
            "",
        ]
    )
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, md_path
