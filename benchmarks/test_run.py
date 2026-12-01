"""Unit tests for benchmarks/run.py and card/canary parity.

Run: python3 -m unittest discover benchmarks
"""
from __future__ import annotations

import http.server
import json
import os
from pathlib import Path
import socketserver
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run as bench_run  # noqa: E402


class BenchmarkCardAndScorerTest(unittest.TestCase):
    def test_cards_and_canaries_match_manifest(self):
        checked = bench_run.check_cards_integrity()
        self.assertEqual(
            set(checked.keys()),
            {
                "benchmarks/aime/card.md",
                "benchmarks/gpqa-diamond/card.md",
                "benchmarks/ifeval/card.md",
                "benchmarks/livecodebench/card.md",
                "benchmarks/mmlu-pro/card.md",
            },
        )

    def test_base_url_normalization(self):
        self.assertEqual(
            bench_run.normalize_endpoint_url("openai", "https://example.invalid"),
            "https://example.invalid/v1/chat/completions",
        )
        self.assertEqual(
            bench_run.normalize_endpoint_url("openai", "https://example.invalid/v1/"),
            "https://example.invalid/v1/chat/completions",
        )
        self.assertEqual(
            bench_run.normalize_endpoint_url("anthropic", "https://example.invalid/v1"),
            "https://example.invalid/v1/messages",
        )

    def test_answer_extractors_and_scorers(self):
        self.assertEqual(
            bench_run.mmlu_pro_extract_answer("<think>The answer is (B)</think> Step... The answer is (I)."),
            "I",
        )
        self.assertIsNone(bench_run.mmlu_pro_extract_answer("no valid letter here 123"))
        self.assertEqual(bench_run.gpqa_extract_answer("Reasoning...\nAnswer: D"), "D")
        self.assertEqual(bench_run.aime_extract_answer("Thus n = \\boxed{\\text{007}}."), 7)
        self.assertIsNone(bench_run.aime_extract_answer("Thus n = \\boxed{1000}."))

        ifeval_row = {
            "key": 1,
            "prompt": "Write a title and avoid commas.",
            "instruction_id_list": [
                "detectable_format:title",
                "punctuation:no_comma",
                "detectable_format:multiple_sections",
            ],
            "kwargs": [{}, {}, {"section_spliter": "SECTION", "num_sections": 2}],
        }
        res = bench_run.ifeval_score_item(
            ifeval_row, "<<My Title>>\nSECTION 1\nAlpha\nSECTION 2\nBeta"
        )
        self.assertTrue(res["strict_prompt"])

        lcb_row = {
            "question_id": "demo",
            "question_content": "Read an integer and print its square.",
            "starter_code": "",
            "public_test_cases": json.dumps([{"input": "7\n", "output": "49\n", "testtype": "stdin"}]),
            "private_test_cases": json.dumps([{"input": "12\n", "output": "144\n", "testtype": "stdin"}]),
            "metadata": "{}",
        }
        code = bench_run.lcb_extract_code("Here is the code:\n```python\nx = int(input())\nprint(x * x)\n```\n")
        self.assertTrue(bench_run.lcb_grade_solution(lcb_row, code, timeout_sec=5.0))

    def test_openai_and_anthropic_endpoints_with_and_without_key(self):
        seen_headers: list[dict[str, str]] = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):  # noqa: ANN001
                return

            def do_POST(self):  # noqa: N802
                length = int(self.headers.get("Content-Length", "0"))
                _ = json.loads(self.rfile.read(length).decode("utf-8"))
                seen_headers.append({k.lower(): v for k, v in self.headers.items()})
                if self.path == "/v1/chat/completions":
                    payload = {"choices": [{"message": {"content": "Answer: A"}}]}
                elif self.path == "/v1/messages":
                    payload = {"content": [{"type": "text", "text": "\\boxed{42}"}]}
                else:
                    self.send_response(404)
                    self.end_headers()
                    return
                raw = json.dumps(payload).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        srv = socketserver.TCPServer(("127.0.0.1", 0), Handler)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            os.environ.pop("UNSET_BENCH_KEY", None)
            r1 = bench_run.call_endpoint("openai", f"http://127.0.0.1:{port}/v1", "UNSET_BENCH_KEY", "m", "hi")
            self.assertEqual(r1, "Answer: A")
            self.assertNotIn("authorization", seen_headers[-1])

            with tempfile.TemporaryDirectory() as _:
                os.environ["TEMP_ANT_KEY"] = "secret-test-token"
                try:
                    r2 = bench_run.call_endpoint("anthropic", f"http://127.0.0.1:{port}", "TEMP_ANT_KEY", "m", "hi", "sys")
                finally:
                    os.environ.pop("TEMP_ANT_KEY", None)
            self.assertEqual(r2, "\\boxed{42}")
            self.assertEqual(seen_headers[-1].get("x-api-key"), "secret-test-token")
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
