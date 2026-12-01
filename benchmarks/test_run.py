"""Unit tests for benchmarks/run.py and card/canary parity.

Run: python3 -m unittest discover benchmarks
"""
from __future__ import annotations

import contextlib
import hashlib
import http.server
import io
import json
import os
from pathlib import Path
import socketserver
import sys
import tempfile
import threading
import unittest
from unittest import mock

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
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = bench_run.main(["--check-cards"])
        self.assertEqual(rc, 0)
        summary = json.loads(out.getvalue().strip())
        self.assertEqual(summary["checked_cards"], 5)
        self.assertEqual(summary["verdict"], "ok")

    def test_cli_flags_match_card_invocations(self):
        parser = bench_run.build_arg_parser()
        args_ifeval = parser.parse_args([
            "--benchmark", "ifeval",
            "--api", "openai",
            "--base-url", "https://example.invalid",
            "--api-key-env", "OPENAI_API_KEY",
            "--model", "demo-model",
            "--limit", "10",
        ])
        self.assertEqual(args_ifeval.benchmark_opt, "ifeval")
        self.assertEqual(args_ifeval.api, "openai")
        self.assertEqual(args_ifeval.limit, 10)

        args_lcb = parser.parse_args([
            "--benchmark", "livecodebench",
            "--api", "anthropic",
            "--base-url", "https://example.invalid/v1",
            "--api-key-env", "ANTHROPIC_API_KEY",
            "--model", "demo-model",
            "--split", "test6.jsonl",
            "--limit", "10",
        ])
        self.assertEqual(args_lcb.benchmark_opt, "livecodebench")
        self.assertEqual(args_lcb.subset, "test6.jsonl")

        bad_args = parser.parse_args(["aime", "--benchmark", "ifeval", "--verify-only"])
        with self.assertRaises(RuntimeError):
            bench_run.run_evaluation(bad_args)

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
            bench_run.normalize_endpoint_url("openai", "https://example.invalid/v1/chat/completions"),
            "https://example.invalid/v1/chat/completions",
        )
        self.assertEqual(
            bench_run.normalize_endpoint_url("anthropic", "https://example.invalid/v1"),
            "https://example.invalid/v1/messages",
        )
        self.assertEqual(
            bench_run.normalize_endpoint_url("anthropic", "https://example.invalid/v1/messages/"),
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
        empty_res = bench_run.ifeval_score_item(ifeval_row, "")
        self.assertFalse(empty_res["strict_prompt"])
        self.assertFalse(empty_res["loose_prompt"])

        lcb_row = {
            "question_id": "demo",
            "question_content": "Read an integer and print its square.",
            "starter_code": "",
            "public_test_cases": json.dumps([{"input": "7\n", "output": "49\n", "testtype": "stdin"}]),
            "private_test_cases": json.dumps([{"input": "12\n", "output": "144\n", "testtype": "stdin"}]),
            "metadata": "{}",
        }
        reply_with_trailing_fence = (
            "Here is the code:\n```python\nx = int(input())\nprint(x * x)\n```\n"
            "Example I/O:\n```\n7 -> 49\n```\n"
        )
        code = bench_run.lcb_extract_code(reply_with_trailing_fence)
        self.assertEqual(code, "x = int(input())\nprint(x * x)")
        self.assertTrue(bench_run.lcb_grade_solution(lcb_row, code, timeout_sec=5.0))
        self.assertEqual(bench_run.lcb_extract_code("no fence here"), "")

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

    def test_ifeval_and_livecodebench_limit_slices(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):  # noqa: ANN001
                return

            def do_POST(self):  # noqa: N802
                length = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                user_msg = body["messages"][-1]["content"]
                if "### Question:" in user_msg:
                    text = "```python\nprint(int(input()) + 1)\n```"
                else:
                    text = "<<Synthetic Title>>\nNo commas here."
                raw = json.dumps({"choices": [{"message": {"content": text}}]}).encode("utf-8")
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
            with tempfile.TemporaryDirectory() as td:
                td_path = Path(td)
                ifeval_jsonl = td_path / "synthetic_ifeval.jsonl"
                ifeval_rows = [
                    {
                        "key": 10,
                        "prompt": "Include a title and no commas.",
                        "instruction_id_list": ["detectable_format:title", "punctuation:no_comma"],
                        "kwargs": [{}, {}],
                    },
                    {
                        "key": 11,
                        "prompt": "Wrap in quotes.",
                        "instruction_id_list": ["startend:quotation"],
                        "kwargs": [{}],
                    },
                ]
                ifeval_jsonl.write_text(
                    "\n".join(json.dumps(r) for r in ifeval_rows) + "\n", encoding="utf-8"
                )

                lcb_jsonl = td_path / "synthetic_lcb.jsonl"
                lcb_rows = [
                    {
                        "question_id": f"syn_{i}",
                        "question_title": "Add One",
                        "question_content": "Read an integer n and print n + 1.",
                        "platform": "synthetic",
                        "question_date": "2025-02-01T00:00:00",
                        "starter_code": "",
                        "difficulty": "easy",
                        "public_test_cases": json.dumps([{"input": "4\n", "output": "5\n", "testtype": "stdin"}]),
                        "private_test_cases": json.dumps([{"input": "9\n", "output": "10\n", "testtype": "stdin"}]),
                        "metadata": "{}",
                    }
                    for i in range(3)
                ]
                lcb_jsonl.write_text(
                    "\n".join(json.dumps(r) for r in lcb_rows) + "\n", encoding="utf-8"
                )

                fetched_shards: list[str] = []

                def fake_fetch(benchmark: str, spec: dict, cache_root: Path) -> Path:
                    fetched_shards.append(f"{benchmark}:{spec['filename']}")
                    return ifeval_jsonl if benchmark == "ifeval" else lcb_jsonl

                with mock.patch.object(bench_run, "fetch_verified", side_effect=fake_fetch):
                    err_buf = io.StringIO()
                    with contextlib.redirect_stderr(err_buf):
                        ifeval_res = bench_run.run_evaluation(
                            bench_run.build_arg_parser().parse_args([
                                "--benchmark", "ifeval",
                                "--api", "openai",
                                "--base-url", f"http://127.0.0.1:{port}",
                                "--api-key-env", "UNSET_BENCH_KEY",
                                "--model", "syn-model",
                                "--limit", "1",
                                "--cache-dir", str(td_path / "cache"),
                            ])
                        )
                    self.assertEqual(ifeval_res["primary_metric"], "prompt-level strict")
                    self.assertEqual(ifeval_res["score"], 1.0)
                    self.assertIn("prompt-level strict", err_buf.getvalue())
                    self.assertTrue(Path(ifeval_res["results_file"]).is_file())

                    fetched_shards.clear()
                    err_lcb = io.StringIO()
                    with contextlib.redirect_stderr(err_lcb):
                        lcb_res = bench_run.run_evaluation(
                            bench_run.build_arg_parser().parse_args([
                                "--benchmark", "livecodebench",
                                "--api", "openai",
                                "--base-url", f"http://127.0.0.1:{port}",
                                "--api-key-env", "UNSET_BENCH_KEY",
                                "--model", "syn-model",
                                "--limit", "2",
                                "--cache-dir", str(td_path / "cache"),
                            ])
                        )
                    self.assertEqual(fetched_shards, ["livecodebench:test.jsonl"])
                    self.assertEqual(lcb_res["items"], 2)
                    self.assertEqual(lcb_res["score"], 1.0)
                    self.assertEqual(lcb_res["by_difficulty"], {"easy": 1.0})
                    self.assertIn("pass@1:", err_lcb.getvalue())
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
