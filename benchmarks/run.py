#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Fetch, SHA-256 verify, and run sprint-bench standard LLM benchmark cards.

  python3 benchmarks/run.py gpqa-diamond --api openai --base-url https://endpoint --model NAME
  python3 benchmarks/run.py --benchmark ifeval --api anthropic --base-url https://endpoint --model NAME
  python3 benchmarks/run.py mmlu-pro --verify-only

Supported benchmarks:
  - mmlu-pro       (TIGER-Lab/MMLU-Pro, 12,032 test + 70 validation CoT exemplars)
  - gpqa-diamond   (idavidrein/gpqa, 198 Diamond questions)
  - aime           (MathArena/aime_2025 + HuggingFaceH4/aime_2024, 30 + 30 problems)
  - ifeval         (google/IFEval, 541 prompts, 25 verifiable instruction classes)
  - livecodebench  (livecodebench/code_generation_lite release_v6, 1,055 problems)

Datasets are never stored in this repository. Each run fetches immutable upstream
files by pinned commit SHA into ~/.cache/sprint-bench/benchmarks (override with
SPRINT_BENCH_CACHE) and verifies exact byte length and SHA-256 before reading a row.
"""

from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import csv
import fcntl
import hashlib
import io
import json
import math
import os
from pathlib import Path
import pickle
import random
import re
import subprocess
import sys
import tempfile
import time
from typing import Any
import urllib.error
import urllib.request
import zipfile
import zlib

ROOT = Path(__file__).resolve().parent.parent
BENCHMARKS_DIR = Path(__file__).resolve().parent

HARNESS_PINS: dict[str, str] = {
    "lm-evaluation-harness": (
        "EleutherAI/lm-evaluation-harness >= 0.4.8 "
        "(tasks: leaderboard_mmlu_pro, gpqa_diamond_cot_zeroshot, aime24, aime25, ifeval)"
    ),
    "mmlu-pro-eval": "TIGER-AI-Lab/MMLU-Pro@f418b116db00b065c2aea046518d8fcf74d39872",
    "livecodebench-runner": "LiveCodeBench/LiveCodeBench@28fef95ea8c9f7a547c8329f2cd3d32b92c1fa24",
}


# ---------------------------------------------------------------------------
# Pinned Artifact Manifest (Immutable URLs + Exact SHA-256 + Byte Counts)
# ---------------------------------------------------------------------------

SOURCES: dict[str, dict[str, dict[str, Any]]] = {
    "mmlu-pro": {
        "test": {
            "url": "https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/resolve/b189ec765aa7ed75c8acfea42df31fdae71f97be/data/test-00000-of-00001.parquet",
            "revision": "b189ec765aa7ed75c8acfea42df31fdae71f97be",
            "filename": "test-00000-of-00001.parquet",
            "sha256": "0e24a191921c2f453518a537a8b2117bd137e7714d4ef1565e9ba06c1ecb9ad8",
            "bytes": 4144185,
        },
        "validation": {
            "url": "https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/resolve/b189ec765aa7ed75c8acfea42df31fdae71f97be/data/validation-00000-of-00001.parquet",
            "revision": "b189ec765aa7ed75c8acfea42df31fdae71f97be",
            "filename": "validation-00000-of-00001.parquet",
            "sha256": "139423c23722e480c807ac4a191409a710cfce4eba744c1d641cf88e730e2078",
            "bytes": 42857,
        },
    },
    "gpqa-diamond": {
        "github_zip": {
            "url": "https://raw.githubusercontent.com/idavidrein/gpqa/56686c06f5e19865c153de0fdb11be3890014df7/dataset.zip",
            "revision": "56686c06f5e19865c153de0fdb11be3890014df7",
            "filename": "dataset.zip",
            "sha256": "461ae7329f15a3e35f8184d2dac24b990f34fdf12f366ca4062d8e6638cd08dc",
            "bytes": 2348038,
            "zip_member": "dataset/gpqa_diamond.csv",
            "zip_password": b"deserted-untie-orchid",
            "member_sha256": "41d1213cd7a4998605a26c2798500652572007161b3a92817ba46b35befcd305",
            "member_bytes": 1373492,
        },
        "hf_csv": {
            "url": "https://huggingface.co/datasets/Idavidrein/gpqa/resolve/83022cefff930aea54f654c0b282e74b9eeda5c6/gpqa_diamond.csv",
            "revision": "83022cefff930aea54f654c0b282e74b9eeda5c6",
            "filename": "gpqa_diamond.csv",
            "sha256": "41d1213cd7a4998605a26c2798500652572007161b3a92817ba46b35befcd305",
            "bytes": 1373492,
            "requires_hf_token": True,
        },
    },
    "aime": {
        "2025": {
            "url": "https://huggingface.co/datasets/MathArena/aime_2025/resolve/c94da77eb22bbd6439e62a323bec18493a421302/data/train-00000-of-00001.parquet",
            "revision": "c94da77eb22bbd6439e62a323bec18493a421302",
            "filename": "aime_2025-train-00000-of-00001.parquet",
            "sha256": "9f9066ff48ad2e31f9bf1b1ac6d5e80693195f987985f2859f89dd25ffa51c2d",
            "bytes": 14313,
        },
        "2024": {
            "url": "https://huggingface.co/datasets/HuggingFaceH4/aime_2024/resolve/2fe88a2f1091d5048c0f36abc874fb997b3dd99a/data/train-00000-of-00001.parquet",
            "revision": "2fe88a2f1091d5048c0f36abc874fb997b3dd99a",
            "filename": "aime_2024-train-00000-of-00001.parquet",
            "sha256": "26139847601a5037c237d5928b195e7260ca8074cf4f264b794af42847f79ccf",
            "bytes": 81670,
        },
    },
    "ifeval": {
        "test": {
            "url": "https://huggingface.co/datasets/google/IFEval/resolve/966cd89545d6b6acfd7638bc708b98261ca58e84/ifeval_input_data.jsonl",
            "revision": "966cd89545d6b6acfd7638bc708b98261ca58e84",
            "filename": "ifeval_input_data.jsonl",
            "sha256": "6a85310ca8ce15eff755aa08a3a4ff931c7e273e7515ebb3c492ea85fd8288f2",
            "bytes": 207111,
        },
    },
    "livecodebench": {
        "v1": {
            "url": "https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test.jsonl",
            "revision": "0fe84c3912ea0c4d4a78037083943e8f0c4dd505",
            "filename": "test.jsonl",
            "sha256": "2bd02b38beb48e8c46b5b9987095d999ff38cd8efc255ea5d58974317c48f63f",
            "bytes": 1252609773,
        },
        "v2": {
            "url": "https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test2.jsonl",
            "revision": "0fe84c3912ea0c4d4a78037083943e8f0c4dd505",
            "filename": "test2.jsonl",
            "sha256": "095df7c5daf15f882c51a9deb84085cff1e073495a5dbcf95015a564d485f3a3",
            "bytes": 713377060,
        },
        "v3": {
            "url": "https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test3.jsonl",
            "revision": "0fe84c3912ea0c4d4a78037083943e8f0c4dd505",
            "filename": "test3.jsonl",
            "sha256": "28ed26cc83363ce3f1fe2d5fad9f8393077beb1907b167a31bd3b32f80801b79",
            "bytes": 623360766,
        },
        "v4": {
            "url": "https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test4.jsonl",
            "revision": "0fe84c3912ea0c4d4a78037083943e8f0c4dd505",
            "filename": "test4.jsonl",
            "sha256": "d711138ddaebfcf5f8ec6a4283ee677298c0f5c5d374a235af92aaf0584510da",
            "bytes": 1204644685,
        },
        "v5": {
            "url": "https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test5.jsonl",
            "revision": "0fe84c3912ea0c4d4a78037083943e8f0c4dd505",
            "filename": "test5.jsonl",
            "sha256": "7f77571c2a6df0c2a72a3277650309f67e01e0008e18117e624633df53f81214",
            "bytes": 557699297,
        },
        "v6": {
            "url": "https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test6.jsonl",
            "revision": "0fe84c3912ea0c4d4a78037083943e8f0c4dd505",
            "filename": "test6.jsonl",
            "sha256": "bb4c364f71921c4495a6ad15abe1a927350b720009f4933e2e71f8af0f6fd1f5",
            "bytes": 134303240,
        },
    },
}

LCB_SPLITS: dict[str, list[str]] = {
    "release_v1": ["v1"],
    "release_v2": ["v1", "v2"],
    "release_v3": ["v1", "v2", "v3"],
    "release_v4": ["v1", "v2", "v3", "v4"],
    "release_v5": ["v1", "v2", "v3", "v4", "v5"],
    "release_v6": ["v1", "v2", "v3", "v4", "v5", "v6"],
    "test": ["v1", "v2", "v3", "v4", "v5", "v6"],
    "all": ["v1", "v2", "v3", "v4", "v5", "v6"],
    "v1": ["v1"],
    "v2": ["v2"],
    "v3": ["v3"],
    "v4": ["v4"],
    "v5": ["v5"],
    "v6": ["v6"],
    "v5_v6": ["v5", "v6"],
    "test.jsonl": ["v1"],
    "test2.jsonl": ["v2"],
    "test3.jsonl": ["v3"],
    "test4.jsonl": ["v4"],
    "test5.jsonl": ["v5"],
    "test6.jsonl": ["v6"],
    "test6": ["v6"],
}


# ---------------------------------------------------------------------------
# Cache, File Locking & Cryptographic SHA-256 Verification
# ---------------------------------------------------------------------------

def default_cache_dir() -> Path:
    env = os.environ.get("SPRINT_BENCH_CACHE") or os.environ.get("SPRINT_CARDS_CACHE")
    if env:
        return Path(env).expanduser() / "benchmarks"
    return Path.home() / ".cache" / "sprint-bench" / "benchmarks"


def sha256_file(path: Path) -> tuple[str, int]:
    h = hashlib.sha256()
    total = 0
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
            total += len(chunk)
    return h.hexdigest(), total


def fetch_verified(benchmark: str, spec: dict[str, Any], cache_root: Path) -> Path:
    dest_dir = cache_root / benchmark / spec["revision"]
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / spec["filename"]
    lock_path = dest_dir / f".{spec['filename']}.lock"

    with lock_path.open("w") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        if dest.exists():
            digest, nbytes = sha256_file(dest)
            if digest == spec["sha256"] and nbytes == spec["bytes"]:
                return dest
            dest.unlink()

        headers = {"User-Agent": "sprint-bench/1.0"}
        hf_token = os.environ.get("HF_TOKEN", "")
        if hf_token and "huggingface.co" in spec["url"]:
            headers["Authorization"] = f"Bearer {hf_token}"

        tmp_path = dest_dir / f".{spec['filename']}.part.{os.getpid()}"
        req = urllib.request.Request(spec["url"], headers=headers)
        h = hashlib.sha256()
        total = 0
        try:
            with urllib.request.urlopen(req, timeout=300) as resp, tmp_path.open("wb") as out:
                while True:
                    chunk = resp.read(1024 * 1024)
                    if not chunk:
                        break
                    out.write(chunk)
                    h.update(chunk)
                    total += len(chunk)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise

        digest = h.hexdigest()
        if digest != spec["sha256"] or total != spec["bytes"]:
            tmp_path.unlink(missing_ok=True)
            raise RuntimeError(
                f"SHA-256 or byte mismatch for {spec['url']}: "
                f"expected sha256={spec['sha256']} ({spec['bytes']} B), "
                f"got sha256={digest} ({total} B)"
            )
        tmp_path.replace(dest)
        return dest


def load_parquet_rows(path: Path) -> list[dict[str, Any]]:
    try:
        import pyarrow.parquet as pq  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            f"Reading {path.name} requires pyarrow (`pip install pyarrow`)."
        ) from exc
    return pq.read_table(path).to_pylist()


# ---------------------------------------------------------------------------
# Endpoint Client (Matches bench.py OpenAI & Anthropic Wire Conventions)
# ---------------------------------------------------------------------------

def normalize_endpoint_url(api: str, base_url: str) -> str:
    base = base_url.rstrip("/")
    if api == "openai" and base.endswith("/v1/chat/completions"):
        return base
    if api == "anthropic" and base.endswith("/v1/messages"):
        return base
    if base.endswith("/v1"):
        base = base[: -len("/v1")]
    if api == "openai":
        return base + "/v1/chat/completions"
    if api == "anthropic":
        return base + "/v1/messages"
    raise ValueError(f"Unsupported api: {api}")


def strip_thinking_tags(text: str) -> str:
    if "</think>" in text:
        return text.split("</think>", 1)[1].strip()
    return text


def call_endpoint(
    api: str,
    base_url: str,
    api_key_env: str,
    model: str,
    user_prompt: str,
    system_prompt: str = "",
    temperature: float = 0.0,
    max_tokens: int = 4096,
    timeout: int = 300,
    max_retries: int = 4,
) -> str:
    url = normalize_endpoint_url(api, base_url)
    key = os.environ.get(api_key_env, "") if api_key_env else ""

    if api == "openai":
        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_prompt})
        payload: dict[str, Any] = {
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": messages,
        }
        headers = {"Content-Type": "application/json", "User-Agent": "sprint-bench/1.0"}
        if key:
            headers["Authorization"] = f"Bearer {key}"
    elif api == "anthropic":
        payload = {
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        if system_prompt:
            payload["system"] = system_prompt
        headers = {
            "Content-Type": "application/json",
            "anthropic-version": os.environ.get("ANTHROPIC_VERSION", "2023-06-01"),
            "User-Agent": "sprint-bench/1.0",
        }
        if key:
            headers["x-api-key"] = key
    else:
        raise ValueError(f"Unsupported api: {api}")

    body = json.dumps(payload).encode("utf-8")
    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if api == "openai":
                return str(data["choices"][0]["message"].get("content") or "")
            return "".join(
                part.get("text", "")
                for part in data.get("content", [])
                if part.get("type", "text") == "text"
            )
        except urllib.error.HTTPError as err:
            if err.code in (429, 500, 502, 503, 504, 529) and attempt + 1 < max_retries:
                time.sleep(min(30.0, 2.0 ** attempt))
                continue
            detail = err.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {err.code} from {url}: {detail[:300]}") from err
        except (urllib.error.URLError, TimeoutError) as err:
            if attempt + 1 < max_retries:
                time.sleep(min(30.0, 2.0 ** attempt))
                continue
            raise RuntimeError(f"Transport error calling {url}: {err}") from err
    raise RuntimeError(f"Exhausted retries calling {url}")


# ---------------------------------------------------------------------------
# 1. MMLU-Pro Prompting & Scorer (TIGER-AI-Lab/MMLU-Pro)
# ---------------------------------------------------------------------------

def mmlu_pro_format_example(question: str, options: list[str], cot_content: str = "") -> str:
    if cot_content == "":
        cot_content = "Let's think step by step."
    if cot_content.startswith("A: "):
        cot_content = cot_content[3:]
    example = f"Question: {question}\nOptions: "
    choice_map = "ABCDEFGHIJ"
    for i, opt in enumerate(options):
        example += f"{choice_map[i]}. {opt}\n"
    example += f"Answer: {cot_content}\n\n"
    return example


def mmlu_pro_build_prompt(
    row: dict[str, Any], val_by_cat: dict[str, list[dict[str, Any]]], shots: int = 5
) -> str:
    category = row["category"]
    prompt = (
        f"The following are multiple choice questions (with answers) about {category}. "
        f'Think step by step and then output the answer in the format of "The answer is (X)" at the end.\n\n'
    )
    for ex in val_by_cat.get(category, [])[:shots]:
        prompt += mmlu_pro_format_example(ex["question"], ex["options"], ex["cot_content"])
    prompt += mmlu_pro_format_example(row["question"], row["options"], "")
    return prompt


def mmlu_pro_extract_answer(raw_text: str) -> str | None:
    text = strip_thinking_tags(raw_text).replace("**", "")
    m = re.search(r"answer is \(?([A-J])\)?", text)
    if m:
        return m.group(1)
    m = re.search(r".*[aA]nswer:\s*([A-J])", text)
    if m:
        return m.group(1)
    m = re.search(r"\b[A-J]\b(?!.*\b[A-J]\b)", text, re.DOTALL)
    if m:
        return m.group(0)
    return None


# ---------------------------------------------------------------------------
# 2. GPQA Diamond Prompting & Scorer (idavidrein/gpqa + simple-evals)
# ---------------------------------------------------------------------------

GPQA_PROMPT_TEMPLATE = """Answer the following multiple choice question. The last line of your response should be of the following format: 'Answer: $LETTER' (without quotes) where LETTER is one of ABCD. Think step by step before answering.

{question}

A) {A}
B) {B}
C) {C}
D) {D}"""


def gpqa_load_rows(cache_root: Path, source_mode: str = "github_zip") -> list[dict[str, Any]]:
    if source_mode == "hf_csv":
        csv_path = fetch_verified("gpqa-diamond", SOURCES["gpqa-diamond"]["hf_csv"], cache_root)
        raw_bytes = csv_path.read_bytes()
    else:
        spec = SOURCES["gpqa-diamond"]["github_zip"]
        zip_path = fetch_verified("gpqa-diamond", spec, cache_root)
        with zipfile.ZipFile(zip_path) as zf:
            raw_bytes = zf.read(spec["zip_member"], pwd=spec["zip_password"])
        digest = hashlib.sha256(raw_bytes).hexdigest()
        if digest != spec["member_sha256"] or len(raw_bytes) != spec["member_bytes"]:
            raise RuntimeError(
                f"Extracted gpqa_diamond.csv mismatch: sha256={digest} bytes={len(raw_bytes)}"
            )
    reader = csv.DictReader(io.StringIO(raw_bytes.decode("utf-8")))
    rows = list(reader)
    rng = random.Random(0)
    prepared: list[dict[str, Any]] = []
    for idx, row in enumerate(rows):
        perm = rng.sample(range(4), 4)
        base_choices = [
            row["Correct Answer"].strip(),
            row["Incorrect Answer 1"].strip(),
            row["Incorrect Answer 2"].strip(),
            row["Incorrect Answer 3"].strip(),
        ]
        choices = [base_choices[i] for i in perm]
        gold_letter = "ABCD"[perm.index(0)]
        prompt = GPQA_PROMPT_TEMPLATE.format(
            question=row["Question"].strip(),
            A=choices[0],
            B=choices[1],
            C=choices[2],
            D=choices[3],
        )
        prepared.append({"id": idx, "prompt": prompt, "gold": gold_letter})
    return prepared


def gpqa_extract_answer(raw_text: str) -> str | None:
    text = strip_thinking_tags(raw_text).replace("**", "")
    matches = re.findall(r"(?i)Answer[ \t]*:[ \t]*\$?\(?([A-D])\)?\$?", text)
    if matches:
        return matches[-1].upper()
    matches = re.findall(r"(?i)(?:correct answer is|answer is)[ \t]*\(?([A-D])\)?", text)
    if matches:
        return matches[-1].upper()
    return None


# ---------------------------------------------------------------------------
# 3. AIME (2024 & 2025) Prompting & Scorer
# ---------------------------------------------------------------------------

AIME_PROMPT_TEMPLATE = """Solve the following math problem step by step. Put your final integer answer (between 0 and 999 inclusive) inside \\boxed{{}}.

{problem}"""


def extract_last_boxed(text: str) -> str | None:
    idx = text.rfind("\\boxed{")
    tag_len = 7
    if idx == -1:
        idx = text.rfind("\\fbox{")
        tag_len = 6
    if idx == -1:
        return None
    depth = 0
    start = idx + tag_len
    for pos in range(start, len(text)):
        ch = text[pos]
        if ch == "{":
            depth += 1
        elif ch == "}":
            if depth == 0:
                return text[start:pos]
            depth -= 1
    return None


def aime_extract_answer(raw_text: str) -> int | None:
    text = strip_thinking_tags(raw_text)
    candidate = extract_last_boxed(text)
    if candidate is None:
        matches = re.findall(r"(?i)answer\s*(?:is|:)\s*\$?(-?\d+)\$?", text)
        if matches:
            candidate = matches[-1]
    if candidate is None:
        return None
    cleaned = re.sub(r"\\(?:text|mathrm|mathbf|textbf)\{([^{}]*)\}", r"\1", candidate)
    cleaned = cleaned.replace(",", "").replace("$", "").replace(" ", "")
    cleaned = re.sub(r"\^\\?circ$", "", cleaned)
    if re.fullmatch(r"-?\d+", cleaned):
        val = int(cleaned)
        if 0 <= val <= 999:
            return val
    return None


# ---------------------------------------------------------------------------
# 4. IFEval Verifiable Instruction Scorer (All 25 Instruction Classes)
# ---------------------------------------------------------------------------

def _word_count(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text, flags=re.UNICODE))


def _sentence_count(text: str) -> int:
    return len([s.strip() for s in re.split(r"[.!?]+(?:\s+|$)", text.strip()) if s.strip()])


def _compare_relation(val: int, target: int, relation: str) -> bool:
    rel = relation.lower().strip()
    if rel == "less than":
        return val < target
    if rel == "at least":
        return val >= target
    raise ValueError(f"Unknown relation: {relation}")


def ifeval_check_single(inst_id: str, kwargs: dict[str, Any], prompt: str, resp: str) -> bool:
    try:
        kwargs = {k: v for k, v in (kwargs or {}).items() if v is not None}
        if inst_id == "keywords:existence":
            return all(re.search(re.escape(k), resp, re.IGNORECASE) is not None for k in kwargs.get("keywords", []))
        if inst_id == "keywords:frequency":
            cnt = len(re.findall(re.escape(kwargs["keyword"]), resp, re.IGNORECASE))
            return _compare_relation(cnt, int(kwargs["frequency"]), kwargs["relation"])
        if inst_id == "keywords:forbidden_words":
            return all(
                re.search(r"\b" + re.escape(w) + r"\b", resp, re.IGNORECASE) is None
                for w in kwargs.get("forbidden_words", [])
            )
        if inst_id == "keywords:letter_frequency":
            cnt = resp.lower().count(kwargs["letter"].lower())
            return _compare_relation(cnt, int(kwargs["let_frequency"]), kwargs["let_relation"])
        if inst_id == "language:response_language":
            import langdetect  # type: ignore
            return langdetect.detect(resp) == kwargs["language"]
        if inst_id == "length_constraints:number_sentences":
            return _compare_relation(_sentence_count(resp), int(kwargs["num_sentences"]), kwargs["relation"])
        if inst_id == "length_constraints:number_paragraphs":
            paras = [p.strip() for p in re.split(r"\s*\*\*\*\s*", resp.strip()) if p.strip()]
            return len(paras) == int(kwargs["num_paragraphs"]) and all(p != "" for p in paras)
        if inst_id == "length_constraints:number_words":
            return _compare_relation(_word_count(resp), int(kwargs["num_words"]), kwargs["relation"])
        if inst_id == "length_constraints:nth_paragraph_first_word":
            paras = [p.strip() for p in re.split(r"\n\n", resp.strip()) if p.strip()]
            n = int(kwargs["num_paragraphs"])
            nth = int(kwargs["nth_paragraph"])
            if len(paras) != n or nth < 1 or nth > len(paras):
                return False
            words = re.findall(r"[A-Za-z0-9']+", paras[nth - 1])
            return bool(words) and words[0].lower() == kwargs["first_word"].lower()
        if inst_id == "detectable_content:number_placeholders":
            return len(re.findall(r"\[[^\[\]\n]+\]", resp)) >= int(kwargs["num_placeholders"])
        if inst_id == "detectable_content:postscript":
            marker = kwargs.get("postscript_marker", "P.S.")
            if marker == "P.P.S":
                return re.search(r"\bP\.\s*P\.\s*S\.?", resp, re.IGNORECASE) is not None
            if marker == "P.S.":
                return re.search(r"\bP\.\s*S\.", resp, re.IGNORECASE) is not None
            return marker.lower() in resp.lower()
        if inst_id == "detectable_format:number_bullet_lists":
            bullets = re.findall(r"^\s*\*[^\*].*$|^\s*-\s+.*$", resp, flags=re.MULTILINE)
            return len(bullets) == int(kwargs["num_bullets"])
        if inst_id == "detectable_format:constrained_response":
            allowed = ("My answer is yes.", "My answer is no.", "My answer is maybe.")
            stripped = resp.strip()
            return any(opt in stripped for opt in allowed)
        if inst_id == "detectable_format:number_highlighted_sections":
            highlights = re.findall(r"\*[^\n\*]+\*|\*\*[^\n\*]+\*\*", resp)
            return len(highlights) >= int(kwargs["num_highlights"])
        if inst_id == "detectable_format:multiple_sections":
            raw_splitter = kwargs.get("section_spliter") or kwargs.get("section_splitter") or "Section"
            splitter = re.escape(raw_splitter)
            sections = re.split(rf"\s*{splitter}\s*\d+\s*", resp)
            return (len(sections) - 1) >= int(kwargs["num_sections"])
        if inst_id == "detectable_format:json_format":
            cleaned = resp.strip()
            for prefix in ("```json", "```JSON", "```"):
                if cleaned.startswith(prefix):
                    cleaned = cleaned[len(prefix):].strip()
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3].strip()
            json.loads(cleaned)
            return True
        if inst_id == "detectable_format:title":
            titles = re.findall(r"<<[^\n<>]+>>", resp)
            return any(t[2:-2].strip() != "" for t in titles)
        if inst_id == "combination:two_responses":
            parts = resp.split("******")
            valid = [p.strip() for p in parts if p.strip()]
            return len(parts) == 2 and len(valid) == 2 and valid[0] != valid[1]
        if inst_id == "combination:repeat_prompt":
            target = kwargs.get("prompt_to_repeat", prompt).strip().lower()
            return resp.strip().lower().startswith(target)
        if inst_id == "startend:end_checker":
            phrase = kwargs["end_phrase"].strip().lower()
            return resp.strip().strip('"').lower().endswith(phrase)
        if inst_id == "change_case:capital_word_frequency":
            caps = sum(1 for w in re.findall(r"\b[A-Za-z]+\b", resp) if w.isupper())
            return _compare_relation(caps, int(kwargs["capital_frequency"]), kwargs["capital_relation"])
        if inst_id == "change_case:english_capital":
            letters = [c for c in resp if c.isalpha()]
            return bool(letters) and all(c.isupper() for c in letters)
        if inst_id == "change_case:english_lowercase":
            letters = [c for c in resp if c.isalpha()]
            return bool(letters) and all(c.islower() for c in letters)
        if inst_id == "punctuation:no_comma":
            return "," not in resp
        if inst_id == "startend:quotation":
            s = resp.strip()
            return len(s) >= 2 and s[0] == '"' and s[-1] == '"'
    except Exception:
        # Per card rule: a checker error counts that instruction as failed, never passed.
        return False
    return False


def ifeval_score_item(row: dict[str, Any], raw_response: str) -> dict[str, Any]:
    # Per IFEval card: score exact reply text as returned.
    response = raw_response
    inst_ids: list[str] = row["instruction_id_list"]
    kwargs_list: list[dict[str, Any]] = row["kwargs"]
    prompt: str = row["prompt"]

    strict_list = [
        bool(response.strip()) and ifeval_check_single(inst_id, kwargs_list[idx], prompt, response)
        for idx, inst_id in enumerate(inst_ids)
    ]

    lines = response.split("\n")
    r_rm_first = "\n".join(lines[1:]).strip()
    r_rm_last = "\n".join(lines[:-1]).strip()
    r_rm_both = "\n".join(lines[1:-1]).strip()
    variants = [
        response,
        response.replace("*", ""),
        r_rm_first,
        r_rm_last,
        r_rm_both,
        r_rm_first.replace("*", ""),
        r_rm_last.replace("*", ""),
        r_rm_both.replace("*", ""),
    ]
    loose_list = [
        any(bool(v.strip()) and ifeval_check_single(inst_id, kwargs_list[idx], prompt, v) for v in variants)
        for idx, inst_id in enumerate(inst_ids)
    ]

    return {
        "strict_prompt": all(strict_list),
        "strict_insts": strict_list,
        "loose_prompt": all(loose_list),
        "loose_insts": loose_list,
    }


# ---------------------------------------------------------------------------
# 5. LiveCodeBench Prompting, Code Extraction & Test Execution
# ---------------------------------------------------------------------------

LCB_SYSTEM_PROMPT = (
    "You are an expert Python programmer. You will be given a question (problem specification) "
    "and will generate a correct Python program that matches the specification and passes all tests."
)


def lcb_build_prompt(row: dict[str, Any]) -> str:
    starter = row.get("starter_code") or ""
    q = row["question_content"]
    if starter.strip():
        fmt = (
            "You will use the following starter code to write the solution to the problem "
            "and enclose your code within delimiters."
        )
        return (
            f"### Question:\n{q}\n\n"
            f"### Format: {fmt}\n```python\n{starter}\n```\n\n"
            f"### Answer: (use the provided format with backticks)\n\n"
        )
    fmt = (
        "Read the inputs from stdin solve the problem and write the answer to stdout "
        "(do not directly test on the sample inputs). Enclose your code within delimiters as follows. "
        "Ensure that when the python program runs, it reads the inputs, runs the algorithm and writes output to STDOUT."
    )
    return (
        f"### Question:\n{q}\n\n"
        f"### Format: {fmt}\n```python\n# YOUR CODE HERE\n```\n\n"
        f"### Answer: (use the provided format with backticks)\n\n"
    )


def lcb_extract_code(raw_text: str) -> str:
    text = strip_thinking_tags(raw_text)
    lines = text.split("\n")
    fences = [i for i, line in enumerate(lines) if "```" in line]
    if len(fences) < 2:
        return ""
    return "\n".join(lines[fences[0] + 1 : fences[1]])


def lcb_decode_tests(row: dict[str, Any]) -> list[dict[str, Any]]:
    tests: list[dict[str, Any]] = json.loads(row["public_test_cases"])
    priv_raw = row["private_test_cases"]
    try:
        priv = json.loads(priv_raw)
    except ValueError:
        priv = json.loads(pickle.loads(zlib.decompress(base64.b64decode(priv_raw.encode("utf-8")))))
    tests.extend(priv)
    return tests


def _outputs_match(actual: str, expected: str) -> bool:
    a_lines = [ln.rstrip() for ln in actual.rstrip().splitlines()]
    e_lines = [ln.rstrip() for ln in expected.rstrip().splitlines()]
    if a_lines == e_lines:
        return True
    a_toks = actual.split()
    e_toks = expected.split()
    if len(a_toks) != len(e_toks):
        return False
    for at, et in zip(a_toks, e_toks):
        if at == et:
            continue
        try:
            if not math.isclose(float(at), float(et), rel_tol=1e-6, abs_tol=1e-6):
                return False
        except ValueError:
            return False
    return True


def lcb_grade_solution(row: dict[str, Any], code: str, timeout_sec: float = 6.0) -> bool:
    if not code.strip():
        return False
    tests = lcb_decode_tests(row)
    meta = json.loads(row.get("metadata") or "{}")
    func_name = meta.get("func_name")

    with tempfile.TemporaryDirectory(prefix="sprint-bench-lcb-") as tmpdir:
        sol_path = Path(tmpdir) / "solution.py"
        preamble = (
            "from typing import *\nimport sys, math, collections, heapq, bisect, itertools, functools\n"
            "sys.setrecursionlimit(10**6)\n"
        )
        sol_path.write_text(preamble + code + "\n", encoding="utf-8")

        for tc in tests:
            if tc.get("testtype") == "functional" and func_name:
                harness = Path(tmpdir) / "harness.py"
                harness.write_text(
                    "import json, sys\nimport solution\n"
                    "raw_in, raw_exp, fn_name = sys.argv[1], sys.argv[2], sys.argv[3]\n"
                    "args = [json.loads(line) for line in raw_in.splitlines() if line.strip()]\n"
                    "expected = json.loads(raw_exp)\n"
                    "target = getattr(solution.Solution(), fn_name) if hasattr(solution, 'Solution') else getattr(solution, fn_name)\n"
                    "got = target(*args)\n"
                    "sys.exit(0 if got == expected else 1)\n",
                    encoding="utf-8",
                )
                try:
                    proc = subprocess.run(
                        [sys.executable, "-I", str(harness), tc["input"], tc["output"], func_name],
                        cwd=tmpdir,
                        capture_output=True,
                        text=True,
                        timeout=timeout_sec,
                    )
                    if proc.returncode != 0:
                        return False
                except subprocess.TimeoutExpired:
                    return False
            else:
                try:
                    proc = subprocess.run(
                        [sys.executable, "-I", str(sol_path)],
                        cwd=tmpdir,
                        input=tc["input"],
                        capture_output=True,
                        text=True,
                        timeout=timeout_sec,
                    )
                    if proc.returncode != 0 or not _outputs_match(proc.stdout, tc["output"]):
                        return False
                except subprocess.TimeoutExpired:
                    return False
    return True


# ---------------------------------------------------------------------------
# Card & Canary Integrity Check
# ---------------------------------------------------------------------------

REQUIRED_FRONT_MATTER_KEYS: tuple[str, ...] = (
    "name",
    "benchmark_version",
    "harness_version",
    "dataset_sources",
    "dataset_license",
    "split",
    "items",
    "metric",
    "canary",
)


def check_cards_integrity(repo_root: Path = ROOT) -> dict[str, str]:
    canaries_file = repo_root / "canaries.json"
    canaries = json.loads(canaries_file.read_text(encoding="utf-8"))
    bench_dir = repo_root / "benchmarks"
    on_disk = {f"benchmarks/{p.parent.name}/card.md" for p in bench_dir.glob("*/card.md")}
    expected_rels = {f"benchmarks/{name}/card.md" for name in SOURCES}
    if on_disk != expected_rels:
        raise RuntimeError(
            f"Card set mismatch between benchmarks/*/card.md ({sorted(on_disk)}) "
            f"and SOURCES ({sorted(expected_rels)})"
        )

    checked: dict[str, str] = {}
    for bench_name, spec_map in sorted(SOURCES.items()):
        rel = f"benchmarks/{bench_name}/card.md"
        card_path = repo_root / rel
        if not card_path.is_file():
            raise RuntimeError(f"Missing card file: {rel}")
        if rel not in canaries:
            raise RuntimeError(f"Missing canary entry in canaries.json for {rel}")
        expected_canary = canaries[rel]
        if not expected_canary.startswith("sprint-cards-"):
            raise RuntimeError(f"{rel}: invalid canary prefix {expected_canary!r}")
        text = card_path.read_text(encoding="utf-8")
        if not text.startswith("---\n") or "\n---\n" not in text[4:]:
            raise RuntimeError(f"{rel}: missing YAML front matter")
        front, body = text[4:].split("\n---\n", 1)

        for key in REQUIRED_FRONT_MATTER_KEYS:
            m_key = re.search(rf"^{re.escape(key)}:(.*)$", front, re.M)
            if not m_key:
                raise RuntimeError(f"{rel}: missing required front-matter field {key!r}")
            if key != "dataset_sources" and not m_key.group(1).strip():
                raise RuntimeError(f"{rel}: empty front-matter field {key!r}")

        m_name = re.search(r"^name:\s*(\S+)\s*$", front, re.M)
        if not m_name or m_name.group(1).strip('"') != bench_name:
            raise RuntimeError(f"{rel}: front-matter name mismatch (expected {bench_name!r})")

        m_items = re.search(r"^items:\s*(\d+)\s*$", front, re.M)
        if not m_items or int(m_items.group(1)) <= 0:
            raise RuntimeError(f"{rel}: front-matter items must be a positive integer")

        redist = re.findall(r"^\s*redistribution:\s*(\S+)\s*$", front, re.M)
        if len(redist) < len(spec_map) or any(r.strip('"') != "download-only" for r in redist):
            raise RuntimeError(f"{rel}: all dataset_sources must declare redistribution: download-only")

        m_front = re.search(r"^canary:\s*(\S+)\s*$", front, re.M)
        if not m_front or m_front.group(1).strip('"') != expected_canary:
            raise RuntimeError(f"{rel}: front-matter canary mismatch against canaries.json")
        last_nonempty = [ln.strip() for ln in body.splitlines() if ln.strip()][-1]
        if last_nonempty != f"canary: {expected_canary}":
            raise RuntimeError(f"{rel}: trailing canary line {last_nonempty!r} != 'canary: {expected_canary}'")
        for spec in spec_map.values():
            if spec["sha256"] not in front or spec["url"] not in front:
                raise RuntimeError(f"{rel}: missing pinned source URL or sha256 for {spec['filename']}")
        checked[rel] = expected_canary
    return checked


# ---------------------------------------------------------------------------
# Benchmark Driver & CLI
# ---------------------------------------------------------------------------

def verify_benchmark(benchmark: str, subset: str | None, gpqa_source: str, cache_root: Path) -> dict[str, Any]:
    verified_files: list[dict[str, Any]] = []
    if benchmark == "mmlu-pro":
        for key in ("test", "validation"):
            spec = SOURCES["mmlu-pro"][key]
            p = fetch_verified("mmlu-pro", spec, cache_root)
            verified_files.append({"role": key, "path": str(p), "sha256": spec["sha256"], "bytes": spec["bytes"]})
    elif benchmark == "gpqa-diamond":
        spec = SOURCES["gpqa-diamond"][gpqa_source]
        p = fetch_verified("gpqa-diamond", spec, cache_root)
        rows = gpqa_load_rows(cache_root, gpqa_source)
        verified_files.append({"role": gpqa_source, "path": str(p), "sha256": spec["sha256"], "bytes": spec["bytes"], "items": len(rows)})
    elif benchmark == "aime":
        years = ["2025", "2024"] if (subset in (None, "", "all")) else [subset]
        for yr in years:
            spec = SOURCES["aime"][yr]
            p = fetch_verified("aime", spec, cache_root)
            verified_files.append({"role": yr, "path": str(p), "sha256": spec["sha256"], "bytes": spec["bytes"]})
    elif benchmark == "ifeval":
        spec = SOURCES["ifeval"]["test"]
        p = fetch_verified("ifeval", spec, cache_root)
        verified_files.append({"role": "test", "path": str(p), "sha256": spec["sha256"], "bytes": spec["bytes"]})
    elif benchmark == "livecodebench":
        split_name = subset or "release_v6"
        if split_name not in LCB_SPLITS:
            raise RuntimeError(
                f"Unknown livecodebench subset {split_name!r}; expected one of {sorted(LCB_SPLITS)}"
            )
        for shard in LCB_SPLITS[split_name]:
            spec = SOURCES["livecodebench"][shard]
            p = fetch_verified("livecodebench", spec, cache_root)
            verified_files.append({"role": shard, "path": str(p), "sha256": spec["sha256"], "bytes": spec["bytes"]})
    return {"benchmark": benchmark, "verified": verified_files, "verdict": "verified"}


def run_evaluation(args: argparse.Namespace) -> dict[str, Any]:
    if args.check_cards:
        checked = check_cards_integrity()
        return {"checked_cards": len(checked), "canaries": checked, "verdict": "ok"}

    if args.benchmark_pos and args.benchmark_opt and args.benchmark_pos != args.benchmark_opt:
        raise RuntimeError(
            f"Conflicting benchmark arguments: {args.benchmark_pos!r} vs --benchmark {args.benchmark_opt!r}"
        )
    benchmark = args.benchmark_pos or args.benchmark_opt
    if not benchmark:
        raise RuntimeError("Specify a benchmark name (e.g. `gpqa-diamond` or `--benchmark gpqa-diamond`).")

    cache_root = Path(args.cache_dir).expanduser()
    if args.verify_only:
        return verify_benchmark(benchmark, args.subset, args.gpqa_source, cache_root)

    api = args.api
    if not api or not args.model:
        raise RuntimeError("--api (openai|anthropic) and --model are required unless --verify-only is set.")
    base_url = args.base_url
    if not base_url:
        base_url = (
            os.environ.get("OPENAI_BASE_URL", "https://api.openai.com")
            if api == "openai"
            else os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com")
        )
    api_key_env = args.api_key_env or ("OPENAI_API_KEY" if api == "openai" else "ANTHROPIC_API_KEY")

    tasks: list[dict[str, Any]] = []
    system_prompt = ""
    primary_metric = "exact_match"

    if benchmark == "mmlu-pro":
        test_path = fetch_verified("mmlu-pro", SOURCES["mmlu-pro"]["test"], cache_root)
        val_path = fetch_verified("mmlu-pro", SOURCES["mmlu-pro"]["validation"], cache_root)
        test_rows = load_parquet_rows(test_path)
        val_rows = load_parquet_rows(val_path)
        val_by_cat: dict[str, list[dict[str, Any]]] = {}
        for vr in val_rows:
            val_by_cat.setdefault(vr["category"], []).append(vr)
        for r in test_rows:
            tasks.append({
                "id": f"mmlu_pro_{r['question_id']}",
                "prompt": mmlu_pro_build_prompt(r, val_by_cat, shots=args.shots),
                "gold": r["answer"],
                "category": r["category"],
            })

    elif benchmark == "gpqa-diamond":
        primary_metric = "accuracy"
        rows = gpqa_load_rows(cache_root, args.gpqa_source)
        for rep in range(args.repeats):
            for r in rows:
                tasks.append({"id": f"gpqa_{r['id']}_r{rep}", "prompt": r["prompt"], "gold": r["gold"]})

    elif benchmark == "aime":
        subset = args.subset or "all"
        years = ["2025", "2024"] if subset == "all" else [subset]
        for yr in years:
            p = fetch_verified("aime", SOURCES["aime"][yr], cache_root)
            rows = load_parquet_rows(p)
            for idx, r in enumerate(rows):
                gold_int = int(str(r["answer"]).strip())
                for rep in range(args.repeats):
                    tasks.append({
                        "id": f"aime_{yr}_{idx}_r{rep}",
                        "year": yr,
                        "prompt": AIME_PROMPT_TEMPLATE.format(problem=r["problem"]),
                        "gold": gold_int,
                    })

    elif benchmark == "ifeval":
        primary_metric = "prompt-level strict"
        p = fetch_verified("ifeval", SOURCES["ifeval"]["test"], cache_root)
        with p.open("r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    tasks.append({"id": f"ifeval_{r['key']}", "prompt": r["prompt"], "row": r})

    elif benchmark == "livecodebench":
        primary_metric = "pass@1"
        system_prompt = LCB_SYSTEM_PROMPT
        split_name = args.subset or "release_v6"
        if split_name not in LCB_SPLITS:
            raise RuntimeError(
                f"Unknown livecodebench subset {split_name!r}; expected one of {sorted(LCB_SPLITS)}"
            )
        for shard in LCB_SPLITS[split_name]:
            if args.limit and args.limit > 0 and len(tasks) >= args.limit:
                break
            spec = SOURCES["livecodebench"][shard]
            p = fetch_verified("livecodebench", spec, cache_root)
            with p.open("r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    r = json.loads(line)
                    cdate = (r.get("contest_date") or r.get("question_date") or "")[:10]
                    if args.start_date and cdate < args.start_date:
                        continue
                    if args.end_date and cdate > args.end_date:
                        continue
                    tasks.append({
                        "id": f"lcb_{r['question_id']}",
                        "shard": spec["filename"],
                        "difficulty": r.get("difficulty", "unknown"),
                        "prompt": lcb_build_prompt(r),
                        "row": r,
                    })
                    if args.limit and args.limit > 0 and len(tasks) >= args.limit:
                        break

    if args.limit and args.limit > 0:
        tasks = tasks[: args.limit]

    out_path = (
        Path(args.out)
        if args.out
        else (cache_root / benchmark / f"results-{re.sub(r'[^A-Za-z0-9._-]+', '_', args.model)}.jsonl")
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)

    def _call_one(item: dict[str, Any]) -> tuple[str, str]:
        reply = call_endpoint(
            api=api,
            base_url=base_url,
            api_key_env=api_key_env,
            model=args.model,
            user_prompt=item["prompt"],
            system_prompt=system_prompt,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
        )
        return item["id"], reply

    started = time.time()
    with ThreadPoolExecutor(max_workers=args.width) as pool:
        pairs = list(pool.map(_call_one, tasks))
    wall_s = round(time.time() - started, 1)
    responses = dict(pairs)

    with out_path.open("w", encoding="utf-8") as f:
        for t in tasks:
            f.write(json.dumps({"id": t["id"], "response": responses[t["id"]]}) + "\n")

    sampling_note = "greedy" if args.temperature == 0.0 else f"temperature={args.temperature}"

    if benchmark == "mmlu-pro":
        by_cat: dict[str, list[int]] = {}
        correct = 0
        for t in tasks:
            ok = int(mmlu_pro_extract_answer(responses[t["id"]]) == t["gold"])
            correct += ok
            by_cat.setdefault(t["category"], []).append(ok)
        score = correct / len(tasks) if tasks else 0.0
        return {
            "benchmark": "mmlu-pro",
            "api": api,
            "model": args.model,
            "width": args.width,
            "sampling": sampling_note,
            "shots": args.shots,
            "items": len(tasks),
            "primary_metric": primary_metric,
            "score": round(score, 6),
            "by_category": {k: round(sum(v) / len(v), 6) for k, v in sorted(by_cat.items())},
            "wall_seconds": wall_s,
            "results_file": str(out_path),
            "verdict": "ok",
        }

    if benchmark == "gpqa-diamond":
        correct = sum(1 for t in tasks if gpqa_extract_answer(responses[t["id"]]) == t["gold"])
        score = correct / len(tasks) if tasks else 0.0
        return {
            "benchmark": "gpqa-diamond",
            "api": api,
            "model": args.model,
            "width": args.width,
            "sampling": sampling_note,
            "repeats": args.repeats,
            "items": len(tasks),
            "primary_metric": primary_metric,
            "score": round(score, 6),
            "correct": correct,
            "wall_seconds": wall_s,
            "results_file": str(out_path),
            "verdict": "ok",
        }

    if benchmark == "aime":
        by_year: dict[str, list[int]] = {}
        correct = 0
        for t in tasks:
            ok = int(aime_extract_answer(responses[t["id"]]) == t["gold"])
            correct += ok
            by_year.setdefault(t["year"], []).append(ok)
        score = correct / len(tasks) if tasks else 0.0
        return {
            "benchmark": "aime",
            "subset": args.subset or "all",
            "api": api,
            "model": args.model,
            "width": args.width,
            "sampling": sampling_note,
            "repeats": args.repeats,
            "items": len(tasks),
            "primary_metric": primary_metric,
            "score": round(score, 6),
            "by_year": {yr: round(sum(v) / len(v), 6) for yr, v in sorted(by_year.items())},
            "correct": correct,
            "wall_seconds": wall_s,
            "results_file": str(out_path),
            "verdict": "ok",
        }

    if benchmark == "ifeval":
        sp, lp, si_ok, li_ok, total_inst = 0, 0, 0, 0, 0
        for t in tasks:
            res = ifeval_score_item(t["row"], responses[t["id"]])
            sp += int(res["strict_prompt"])
            lp += int(res["loose_prompt"])
            si_ok += sum(int(x) for x in res["strict_insts"])
            li_ok += sum(int(x) for x in res["loose_insts"])
            total_inst += len(res["strict_insts"])
        n_p = len(tasks) or 1
        n_i = total_inst or 1
        metrics = {
            "prompt-level strict": round(sp / n_p, 6),
            "instruction-level strict": round(si_ok / n_i, 6),
            "prompt-level loose": round(lp / n_p, 6),
            "instruction-level loose": round(li_ok / n_i, 6),
        }
        for label, val in metrics.items():
            print(f"{label}: {val:.4f}", file=sys.stderr)
        return {
            "benchmark": "ifeval",
            "api": api,
            "model": args.model,
            "width": args.width,
            "sampling": sampling_note,
            "items": len(tasks),
            "instructions": total_inst,
            "primary_metric": primary_metric,
            "score": metrics["prompt-level strict"],
            "metrics": metrics,
            "wall_seconds": wall_s,
            "results_file": str(out_path),
            "verdict": "ok",
        }

    # livecodebench
    passed = 0
    by_diff: dict[str, list[int]] = {}
    by_file: dict[str, list[int]] = {}
    for t in tasks:
        code = lcb_extract_code(responses[t["id"]])
        ok = int(lcb_grade_solution(t["row"], code, timeout_sec=args.exec_timeout))
        passed += ok
        by_diff.setdefault(t["difficulty"], []).append(ok)
        by_file.setdefault(t["shard"], []).append(ok)
    score = passed / len(tasks) if tasks else 0.0
    by_diff_acc = {k: round(sum(v) / len(v), 6) for k, v in sorted(by_diff.items())}
    print(f"pass@1: {score:.4f} (by_difficulty={by_diff_acc})", file=sys.stderr)
    return {
        "benchmark": "livecodebench",
        "subset": args.subset or "release_v6",
        "api": api,
        "model": args.model,
        "width": args.width,
        "sampling": sampling_note,
        "items": len(tasks),
        "primary_metric": primary_metric,
        "score": round(score, 6),
        "passed": passed,
        "by_difficulty": by_diff_acc,
        "by_file": {k: round(sum(v) / len(v), 6) for k, v in sorted(by_file.items())},
        "wall_seconds": wall_s,
        "results_file": str(out_path),
        "verdict": "ok",
    }


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("benchmark_pos", nargs="?", choices=sorted(SOURCES.keys()), metavar="benchmark",
                   help="benchmark card to run: " + ", ".join(sorted(SOURCES.keys())))
    p.add_argument("--benchmark", dest="benchmark_opt", choices=sorted(SOURCES.keys()),
                   help="benchmark card to run (flag form, equivalent to positional argument)")
    p.add_argument("--verify-only", action="store_true",
                   help="download and verify pinned SHA-256 digests without calling an endpoint")
    p.add_argument("--check-cards", action="store_true",
                   help="verify card front matter, trailing canaries, and canaries.json parity")
    p.add_argument("--api", "--provider", dest="api", choices=("openai", "anthropic"),
                   help="endpoint style: openai (/v1/chat/completions) or anthropic (/v1/messages)")
    p.add_argument("--base-url", default="",
                   help="endpoint root, with or without a trailing /v1 (both accepted)")
    p.add_argument("--api-key-env", default="",
                   help="environment variable holding the API key (default OPENAI_API_KEY or "
                        "ANTHROPIC_API_KEY); when unset, no auth header is sent (local endpoints)")
    p.add_argument("--model", default="", help="model identifier sent to the endpoint")
    p.add_argument("--width", "--concurrency", dest="width", type=int, default=8,
                   help="concurrent requests in flight (default 8)")
    p.add_argument("--limit", type=int, default=0,
                   help="only the first N items (default 0 = full split)")
    p.add_argument("--subset", "--split", dest="subset", default="",
                   help="subset selector (aime: 2025|2024|all; livecodebench: release_v6|v6|test6.jsonl|release_v5)")
    p.add_argument("--shots", type=int, default=5,
                   help="validation CoT exemplars per category for mmlu-pro (default 5; 0 for zero-shot)")
    p.add_argument("--repeats", type=int, default=1,
                   help="samples per item for gpqa-diamond / aime (default 1)")
    p.add_argument("--gpqa-source", choices=("github_zip", "hf_csv"), default="github_zip",
                   help="artifact source for gpqa-diamond (default github_zip; hf_csv uses HF_TOKEN)")
    p.add_argument("--start-date", default="", help="inclusive YYYY-MM-DD filter for livecodebench")
    p.add_argument("--end-date", default="", help="inclusive YYYY-MM-DD filter for livecodebench")
    p.add_argument("--temperature", type=float, default=0.0,
                   help="sampling temperature (default 0.0 = greedy)")
    p.add_argument("--max-tokens", type=int, default=4096)
    p.add_argument("--exec-timeout", type=float, default=6.0,
                   help="per-test subprocess timeout in seconds for livecodebench (default 6.0)")
    p.add_argument("--out", default="",
                   help="per-row JSONL output path (default: beside dataset cache)")
    p.add_argument("--cache-dir", default=str(default_cache_dir()))
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    result = run_evaluation(args)
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
