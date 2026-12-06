import unittest

from ollama_bench.benchmark import _summarize, run_benchmark
from ollama_bench.client import OllamaClient
from ollama_bench.client import OllamaError


class FakeClient:
    host = "http://127.0.0.1:11434"

    def __init__(self):
        self.calls = 0

    def generate(self, model, prompt, num_predict=128):
        self.calls += 1
        return {
            "eval_count": 100,
            "eval_duration": 2_000_000_000,
            "prompt_eval_count": 20,
            "total_duration": 2_500_000_000,
        }


class BenchmarkTests(unittest.TestCase):
    def test_summarize_uses_median(self):
        summary = _summarize([
            {"wall_time_seconds": 1.0, "tokens_per_second": 10.0},
            {"wall_time_seconds": 3.0, "tokens_per_second": 30.0},
            {"wall_time_seconds": 2.0, "tokens_per_second": 20.0},
        ])
        self.assertEqual(summary["median_wall_time_seconds"], 2.0)
        self.assertEqual(summary["median_tokens_per_second"], 20.0)
        self.assertEqual(summary["successful_runs"], 3)

    def test_run_benchmark_excludes_warmups(self):
        client = FakeClient()
        report = run_benchmark(client, ["tiny-model"], rounds=2, warmup=1)
        item = report["results"][0]
        self.assertEqual(client.calls, 3)
        self.assertEqual(item["status"], "ok")
        self.assertEqual(len(item["runs"]), 2)
        self.assertEqual(item["summary"]["median_tokens_per_second"], 50.0)

    def test_invalid_rounds_rejected(self):
        with self.assertRaises(ValueError):
            run_benchmark(FakeClient(), ["tiny-model"], rounds=0)

    def test_failed_model_does_not_stop_later_models(self):
        class PartiallyFailingClient(FakeClient):
            def generate(self, model, prompt, num_predict=128):
                if model == "broken-model":
                    raise OllamaError("model not found")
                return super().generate(model, prompt, num_predict)

        report = run_benchmark(
            PartiallyFailingClient(), ["broken-model", "tiny-model"], rounds=1, warmup=1
        )
        self.assertEqual([item["status"] for item in report["results"]], ["error", "ok"])
        self.assertIn("model not found", report["results"][0]["error"])
        self.assertEqual(report["results"][0]["failure_stage"], "warmup")

    def test_invalid_timing_metadata_marks_model_failed(self):
        class InvalidMetadataClient(FakeClient):
            def generate(self, model, prompt, num_predict=128):
                result = super().generate(model, prompt, num_predict)
                result["eval_duration"] = float("nan")
                return result

        report = run_benchmark(InvalidMetadataClient(), ["tiny-model"], rounds=1, warmup=0)
        self.assertEqual(report["results"][0]["status"], "error")
        self.assertIn("eval_duration", report["results"][0]["error"])
        self.assertEqual(report["results"][0]["failure_run"], 1)

    def test_empty_model_list_rejected(self):
        with self.assertRaisesRegex(ValueError, "models"):
            run_benchmark(FakeClient(), [], rounds=1, warmup=0)


if __name__ == "__main__":
    unittest.main()
