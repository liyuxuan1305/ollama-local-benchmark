# Ollama Local Benchmark

A small command-line tool for measuring the generation speed of models installed in [Ollama](https://ollama.com/). It discovers local models, runs the same prompt against each model, and exports JSON and Markdown reports.

**No third-party Python dependencies are required.** The project uses Python's standard library and Ollama's local HTTP API.

## Features

- List models available in a local Ollama server.
- Benchmark one, several, or all installed models.
- Run configurable warm-up and measured rounds.
- Record request time, prompt token count, generated token count, generation time, and tokens per second.
- Export machine-readable JSON and a Markdown summary.
- Continue to the next model when one model fails.

## Requirements

- Python 3.10 or newer
- [Ollama](https://ollama.com/) installed and running
- At least one model downloaded in Ollama

## Quick start (Windows 11)

Install the CLI from the project folder. The package has no third-party runtime dependencies; pip uses setuptools to build it.

```powershell
python -m pip install .
```

Then open PowerShell in any folder and run:

```powershell
# 1. Check that Python is installed
python --version

# 2. Check that Ollama is responding
ollama list

# 3. List models detected by this tool
python -m ollama_bench list

# 4. Benchmark all installed models
python -m ollama_bench run
```

The installed command is also available as `ollama-bench`.

The default report files are written to `reports/benchmark.json` and `reports/benchmark.md`.

## Examples

Benchmark one model:

```powershell
python -m ollama_bench run --models qwen2.5:3b
```

Compare multiple models:

```powershell
python -m ollama_bench run --models qwen2.5:3b,llama3.2:3b --rounds 5 --warmup 1
```

Use a shorter generation for a quick test:

```powershell
python -m ollama_bench run --models qwen2.5:3b --rounds 2 --num-predict 64
```

Use a custom prompt and report name:

```powershell
python -m ollama_bench run --prompt "Explain orbital mechanics in simple terms." --output reports/orbit-test
```

Use a non-default Ollama server:

```powershell
python -m ollama_bench --host http://192.168.1.20:11434 run
```

The host can also be supplied through the `OLLAMA_HOST` environment variable.

The host must be reachable from this machine. The client only contacts the configured Ollama HTTP endpoint; it does not send benchmark data to a telemetry service.

## How the speed is calculated

Ollama returns `eval_count` (generated tokens) and `eval_duration` (generation duration in nanoseconds). The tool calculates:

```text
tokens_per_second = eval_count / (eval_duration / 1,000,000,000)
```

The report uses the median across successful measured runs. Warm-up runs are excluded from the results to reduce first-load effects.
Request wall time includes client/server request overhead; generation speed uses Ollama's `eval_duration` only. Very short generations can produce unstable rates, so use a larger `--num-predict` value when comparing models.

## Interpreting results

Benchmark results are hardware- and workload-dependent. GPU/CPU offload, available memory, model quantization, context length, background processes, and thermal limits can all affect speed. Compare models on the same machine with the same prompt and settings. This tool measures local generation performance; it is not a general measure of model intelligence or answer quality.

## Development and tests

Run the test suite with:

```powershell
python -m unittest discover -s tests -v
```

GitHub Actions runs this suite on Windows, Linux, and macOS with Python 3.10–3.14.

## Limitations

- Models are tested sequentially, not concurrently.
- This first version measures generation performance, not answer quality.
- The tool expects a local Ollama-compatible `/api/tags` and `/api/generate` API.
- A run marked `error` is retained in the report; the benchmark continues with the next model.

## License

MIT. See [LICENSE](LICENSE).
