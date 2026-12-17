#!/usr/bin/env python3
"""Run an A-B pilot evaluation directly on local .gguf models (without LM Studio).

Supports two local backends (auto-detected):
  1. `llama-server` (from llama.cpp) if available on PATH (recommended on Windows).
  2. `llama-cpp-python` (`pip install llama-cpp-python`) if installed.

Usage examples (Windows PowerShell / CMD):
  # List all .gguf models found in the default directory:
  python pilot_evaluator/run_local_gguf.py --list

  # Run a single model by keyword match (1-by-1):
  python pilot_evaluator/run_local_gguf.py --match qwen --model qwen3.6-35b-a3b
  python pilot_evaluator/run_local_gguf.py --match flint --model flint
  python pilot_evaluator/run_local_gguf.py --match gemma --model gemma-4-31b-qat
  python pilot_evaluator/run_local_gguf.py --match bonsai --model bonsai-27b

  # Or pass an explicit .gguf file path:
  python pilot_evaluator/run_local_gguf.py --gguf "C:\\Users\\franc\\.lmstudio\\models\\lmstudio-community\\...\\model.gguf" --model my-model
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from evaluate import evaluate_repo

DEFAULT_PILOT_REPO = SCRIPT_DIR.parent / "pilot_repo"
PROMPTS_DIR = SCRIPT_DIR / "prompts"
RUNS_DIR = SCRIPT_DIR / "runs"
DEFAULT_MODELS_DIRS = [
    Path(r"C:\Users\franc\.lmstudio\models\lmstudio-community"),
    Path(r"D:\LLM_folder\lmstudio-community"),
]

FILE_BLOCK_RE = re.compile(
    r"===\s*FILE:\s*([^\n=]+?)\s*===\s*```[^\n]*\n(.*?)```",
    re.DOTALL,
)


def _git_head(repo: Path) -> str:
    res = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout.strip()


def _git_diff(repo: Path) -> str:
    subprocess.run(["git", "add", "-N", "."], cwd=repo, check=False)
    res = subprocess.run(
        ["git", "diff", "HEAD"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout


_SPLIT_SHARD_RE = re.compile(r"-(\d{5})-of-(\d{5})\.gguf$", re.IGNORECASE)


def _find_gguf_files(models_dirs: list[Path]) -> list[Path]:
    found: list[Path] = []
    seen: set[Path] = set()
    for models_dir in models_dirs:
        if not models_dir.exists():
            continue
        for p in sorted(models_dir.rglob("*.gguf")):
            if "mmproj" in p.name.lower():
                continue
            m_shard = _SPLIT_SHARD_RE.search(p.name)
            if m_shard and int(m_shard.group(1)) > 1:
                continue
            resolved = p.resolve()
            if resolved not in seen:
                seen.add(resolved)
                found.append(p)
    return found


def _collect_repo_context(repo: Path) -> str:
    parts: list[str] = []
    for path in sorted(repo.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(repo).as_posix()
        if any(seg in {".git", "__pycache__"} for seg in path.parts) or path.suffix == ".pyc":
            continue
        content = path.read_text(encoding="utf-8", errors="replace")
        parts.append(f"=== FILE: {rel} ===\n```\n{content}\n```")
    return "\n\n".join(parts)


def _build_messages(task_prompt: str, repo_context: str) -> list[dict[str, str]]:
    system_msg = (
        "You are an expert Python software engineer. "
        "You will be given a small repository and a task. "
        "Output ONLY the modified or newly created files using this exact format for each file:\n\n"
        "=== FILE: relative/path/to/file.py ===\n"
        "```python\n"
        "<full updated file content>\n"
        "```\n\n"
        "Do not omit any lines with placeholders. Output complete file contents for every file you change."
    )
    user_msg = (
        f"## Task\n\n{task_prompt.strip()}\n\n"
        f"## Repository Files\n\n{repo_context}\n\n"
        "Return ONLY the updated/created files in the exact `=== FILE: ... ===` format."
    )
    return [
        {"role": "system", "content": system_msg},
        {"role": "user", "content": user_msg},
    ]


def _apply_file_blocks(response_text: str, work_repo: Path) -> list[str]:
    written: list[str] = []
    work_root = work_repo.resolve()
    for match in FILE_BLOCK_RE.finditer(response_text):
        rel_path = match.group(1).strip().lstrip("./").replace("\\", "/")
        content = match.group(2)
        target = (work_root / rel_path).resolve()
        if not str(target).startswith(str(work_root)):
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        written.append(rel_path)
    return written


class LlamaServerBackend:
    """Runs llama-server directly on a .gguf file and queries its local HTTP API."""

    def __init__(
        self,
        gguf_path: Path,
        ctx_size: int,
        ngl: int | None,
        port: int,
        log_path: Path,
        load_mode: str | None = None,
    ) -> None:
        self.gguf_path = gguf_path
        self.ctx_size = ctx_size
        self.ngl = ngl
        self.port = port
        self.log_path = log_path
        self.load_mode = load_mode
        self.proc: subprocess.Popen[str] | None = None
        self._log_file: Any = None

    def _tail_log(self, lines: int = 25) -> str:
        try:
            text = self.log_path.read_text(encoding="utf-8", errors="replace")
            return "\n".join(text.splitlines()[-lines:])
        except Exception:
            return ""

    def __enter__(self) -> "LlamaServerBackend":
        cmd = [
            "llama-server",
            "-m", str(self.gguf_path),
            "-c", str(self.ctx_size),
            "--host", "127.0.0.1",
            "--port", str(self.port),
        ]
        if self.load_mode:
            cmd.extend(["--load-mode", self.load_mode])
        if self.ngl is not None:
            cmd.extend(["-ngl", str(self.ngl)])
        print(f"Starting llama-server: {' '.join(cmd)}")
        print(f"Server log: {self.log_path}")
        self._log_file = self.log_path.open("w", encoding="utf-8", errors="replace")
        self.proc = subprocess.Popen(
            cmd,
            stdout=self._log_file,
            stderr=subprocess.STDOUT,
            text=True,
        )
        health_url = f"http://127.0.0.1:{self.port}/health"
        t_start = time.perf_counter()
        deadline = time.time() + 900
        try:
            while time.time() < deadline:
                if self.proc.poll() is not None:
                    self._log_file.flush()
                    tail = self._tail_log()
                    raise RuntimeError(
                        f"llama-server exited early with code {self.proc.returncode}.\n"
                        f"--- llama-server log ---\n{tail}"
                    )
                try:
                    with urllib.request.urlopen(health_url, timeout=2) as resp:
                        if resp.status == 200:
                            elapsed = time.perf_counter() - t_start
                            print(f"\rModel loaded and ready in {elapsed:.1f}s.{' ' * 30}")
                            return self
                except Exception:
                    elapsed = time.perf_counter() - t_start
                    print(f"\rLoading model... {elapsed:.0f}s elapsed", end="", flush=True)
                    time.sleep(1.0)
            self._log_file.flush()
            tail = self._tail_log()
            raise TimeoutError(
                "Timed out waiting for llama-server to become ready (900s).\n"
                f"--- llama-server log ---\n{tail}"
            )
        except Exception:
            self.__exit__(None, None, None)
            raise

    def chat(
        self,
        messages: list[dict[str, str]],
        max_tokens: int,
        temperature: float,
        progress_prefix: str = "",
        est_tokens: int = 1200,
        timeout: int = 600,
    ) -> str:
        url = f"http://127.0.0.1:{self.port}/v1/chat/completions"
        payload = json.dumps({
            "model": self.gguf_path.name,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": True,
        }).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        chunks: list[str] = []
        token_count = 0
        t0 = time.perf_counter()
        last_print = 0.0
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            for raw_line in resp:
                line = raw_line.decode("utf-8", errors="replace").strip()
                if not line.startswith("data:"):
                    continue
                data_str = line[5:].strip()
                if data_str == "[DONE]":
                    break
                try:
                    event = json.loads(data_str)
                except json.JSONDecodeError:
                    continue
                delta = event.get("choices", [{}])[0].get("delta", {})
                piece = delta.get("content") or delta.get("reasoning_content") or ""
                if delta.get("content"):
                    chunks.append(delta["content"])
                if piece:
                    token_count += 1
                    now = time.perf_counter()
                    if now - last_print >= 0.5:
                        elapsed = now - t0
                        tps = token_count / elapsed if elapsed > 0 else 0.0
                        pct = min(99, int((token_count / max(est_tokens, 1)) * 100))
                        rem_toks = max(0, est_tokens - token_count)
                        eta_s = rem_toks / tps if tps > 0 else 0.0
                        print(
                            f"\r{progress_prefix} ~{pct:2d}% | {token_count} tok | {tps:.1f} tok/s | "
                            f"elapsed {elapsed:.0f}s | ETA ~{eta_s:.0f}s   ",
                            end="",
                            flush=True,
                        )
                        last_print = now
        elapsed = time.perf_counter() - t0
        tps = token_count / elapsed if elapsed > 0 else 0.0
        print(
            f"\r{progress_prefix} 100% | {token_count} tok | {tps:.1f} tok/s | "
            f"elapsed {elapsed:.1f}s{' ' * 20}"
        )
        return "".join(chunks)

    def __exit__(self, *_: Any) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        if self._log_file:
            try:
                self._log_file.close()
            except Exception:
                pass


class LlamaCppPythonBackend:
    """Runs a .gguf file directly in-process using llama-cpp-python."""

    def __init__(self, gguf_path: Path, ctx_size: int, ngl: int | None) -> None:
        self.gguf_path = gguf_path
        self.ctx_size = ctx_size
        self.ngl = ngl
        self.llm: Any = None

    def __enter__(self) -> "LlamaCppPythonBackend":
        from llama_cpp import Llama  # type: ignore

        ngl = self.ngl if self.ngl is not None else -1
        print(f"Loading GGUF with llama-cpp-python (n_gpu_layers={ngl}): {self.gguf_path}")
        self.llm = Llama(
            model_path=str(self.gguf_path),
            n_ctx=self.ctx_size,
            n_gpu_layers=ngl,
            verbose=False,
        )
        return self

    def chat(
        self,
        messages: list[dict[str, str]],
        max_tokens: int,
        temperature: float,
        progress_prefix: str = "",
        est_tokens: int = 1200,
    ) -> str:
        chunks: list[str] = []
        token_count = 0
        t0 = time.perf_counter()
        last_print = 0.0
        stream = self.llm.create_chat_completion(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            stream=True,
        )
        for event in stream:
            delta = event.get("choices", [{}])[0].get("delta", {})
            piece = delta.get("content") or ""
            if piece:
                chunks.append(piece)
                token_count += 1
                now = time.perf_counter()
                if now - last_print >= 0.5:
                    elapsed = now - t0
                    tps = token_count / elapsed if elapsed > 0 else 0.0
                    pct = min(99, int((token_count / max(est_tokens, 1)) * 100))
                    rem_toks = max(0, est_tokens - token_count)
                    eta_s = rem_toks / tps if tps > 0 else 0.0
                    print(
                        f"\r{progress_prefix} ~{pct:2d}% | {token_count} tok | {tps:.1f} tok/s | "
                        f"elapsed {elapsed:.0f}s | ETA ~{eta_s:.0f}s   ",
                        end="",
                        flush=True,
                    )
                    last_print = now
        elapsed = time.perf_counter() - t0
        tps = token_count / elapsed if elapsed > 0 else 0.0
        print(
            f"\r{progress_prefix} 100% | {token_count} tok | {tps:.1f} tok/s | "
            f"elapsed {elapsed:.1f}s{' ' * 20}"
        )
        return "".join(chunks)

    def __exit__(self, *_: Any) -> None:
        self.llm = None


def _select_backend(args: argparse.Namespace, gguf_path: Path, run_dir: Path) -> Any:
    if args.backend == "llama-server" or (args.backend == "auto" and shutil.which("llama-server")):
        return LlamaServerBackend(gguf_path, args.ctx_size, args.ngl, args.port, run_dir / "llama_server.log")
    try:
        import llama_cpp  # noqa: F401
        return LlamaCppPythonBackend(gguf_path, args.ctx_size, args.ngl)
    except ImportError:
        print(
            "Error: neither `llama-server` (llama.cpp) on PATH nor `llama-cpp-python` is available.\n"
            "Install one of them:\n"
            "  - winget install ggml.llamacpp   (provides llama-server)\n"
            "  - pip install llama-cpp-python",
            file=sys.stderr,
        )
        sys.exit(2)


def _run_condition(
    condition: str,
    pair_position: int,
    run_dir: Path,
    args: argparse.Namespace,
    starting_commit: str,
    backend: Any,
) -> dict[str, Any]:
    prompt_file = (
        PROMPTS_DIR / "prompt_A_prose.txt"
        if condition == "A"
        else PROMPTS_DIR / "prompt_B_structured.txt"
    )
    prompt_text = prompt_file.read_text(encoding="utf-8")

    work_repo = run_dir / f"repo_{condition}"
    if work_repo.exists():
        shutil.rmtree(work_repo)
    shutil.copytree(
        args.repo,
        work_repo,
        ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"),
    )
    subprocess.run(["git", "init"], cwd=work_repo, check=True, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=work_repo, check=True, capture_output=True)
    subprocess.run(
        [
            "git",
            "-c", "user.name=pilot",
            "-c", "user.email=pilot@local",
            "commit", "-m", "baseline",
        ],
        cwd=work_repo,
        check=True,
        capture_output=True,
    )

    repo_context = _collect_repo_context(work_repo)
    messages = _build_messages(prompt_text, repo_context)

    patch_file = run_dir / f"patch_{condition}.diff"
    eval_file = run_dir / f"eval_{condition}.json"
    log_file = run_dir / f"agent_{condition}.log"

    error_desc: str | None = None
    written_files: list[str] = []
    t0 = time.perf_counter()
    try:
        response_text = backend.chat(
            messages,
            max_tokens=args.max_tokens,
            temperature=args.temperature,
            progress_prefix=f"[{args.model}] Cond {condition} ({pair_position}/2)",
            timeout=args.timeout,
        )
        log_file.write_text(response_text, encoding="utf-8")
        written_files = _apply_file_blocks(response_text, work_repo)
    except Exception as exc:
        error_desc = f"{type(exc).__name__}: {exc}"
        log_file.write_text(error_desc + "\n", encoding="utf-8")
    elapsed_agent_s = round(time.perf_counter() - t0, 4)

    patch_text = _git_diff(work_repo)
    patch_file.write_text(patch_text, encoding="utf-8")

    eval_report = evaluate_repo(work_repo)
    eval_file.write_text(json.dumps(eval_report, indent=2), encoding="utf-8")

    if error_desc:
        trial_classification = "infrastructure_failure"
    elif not patch_text.strip():
        trial_classification = "no_patch"
    elif eval_report["independent_all_passed"]:
        trial_classification = "valid_pass"
    else:
        trial_classification = "valid_fail"

    shutil.rmtree(work_repo, ignore_errors=True)

    record = {
        "identification": {
            "run_id": f"{run_dir.name}_{condition}",
            "pair_id": run_dir.name,
            "format": condition,
            "pair_position": pair_position,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "repository_commit": starting_commit,
        },
        "environment": {
            "agent_environment": f"local_gguf_{type(backend).__name__}",
            "model_identifier": args.model,
            "gguf_file": str(args.gguf),
            "written_files": written_files,
        },
        "outcomes": {
            "trial_classification": trial_classification,
            "all_passed": eval_report["all_passed"],
            "independent_all_passed": eval_report["independent_all_passed"],
            "elapsed_agent_s": elapsed_agent_s,
            "elapsed_evaluator_s": eval_report["elapsed_s"],
        },
        "anomalies": {
            "error_description": error_desc,
            "patch_evaluable": bool(patch_text.strip()),
            "included_in_analysis": trial_classification in {"valid_pass", "valid_fail", "no_patch"},
        },
    }
    (run_dir / f"record_{condition}.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description="Run A-B pilot directly on a local .gguf model.")
    parser.add_argument(
        "--models-dir",
        type=Path,
        action="append",
        default=None,
        help="Directory to scan for .gguf files (can be passed multiple times). Defaults to C: and D: lmstudio-community folders.",
    )
    parser.add_argument("--list", action="store_true", help="List available .gguf files and exit.")
    parser.add_argument("--gguf", type=Path, default=None, help="Explicit path to a .gguf model file.")
    parser.add_argument("--match", default="", help="Case-insensitive substring to pick a .gguf from --models-dir.")
    parser.add_argument("--model", default="", help="Model name label for the run folder and summary.")
    parser.add_argument("--repo", type=Path, default=DEFAULT_PILOT_REPO, help="Path to clean pilot_repo.")
    parser.add_argument("--order", choices=["AB", "BA"], default="AB", help="Execution order.")
    parser.add_argument("--backend", choices=["auto", "llama-server", "llama-cpp-python"], default="auto")
    parser.add_argument("--ctx-size", type=int, default=8192, help="Context size (default 8192).")
    parser.add_argument("--ngl", type=int, default=None, help="GPU layers to offload (default: auto-fit by llama-server).")
    parser.add_argument("--max-tokens", type=int, default=4096, help="Max generation tokens.")
    parser.add_argument("--temperature", type=float, default=0.0, help="Sampling temperature.")
    parser.add_argument("--port", type=int, default=18080, help="Local port for llama-server.")
    parser.add_argument("--timeout", type=int, default=600, help="Per-run inference timeout in seconds (default 600).")
    args = parser.parse_args()

    models_dirs: list[Path] = args.models_dir if args.models_dir else DEFAULT_MODELS_DIRS

    if args.list:
        files = _find_gguf_files(models_dirs)
        if not files:
            print(f"No .gguf files found under: {', '.join(str(d) for d in models_dirs)}")
        for f in files:
            print(f)
        return

    gguf_path: Path | None = args.gguf
    if gguf_path is None:
        if not args.match:
            print("Error: specify either --gguf <path> or --match <keyword> (or use --list).", file=sys.stderr)
            sys.exit(2)
        candidates = [
            f for f in _find_gguf_files(models_dirs)
            if args.match.lower() in str(f).lower()
        ]
        if not candidates:
            print(
                f"Error: no .gguf file matching '{args.match}' in {', '.join(str(d) for d in models_dirs)}",
                file=sys.stderr,
            )
            sys.exit(2)
        if len(candidates) > 1:
            print(f"Multiple .gguf files matched '{args.match}'. Picking first: {candidates[0]}")
        gguf_path = candidates[0]

    if not gguf_path.exists():
        print(f"Error: GGUF file not found: {gguf_path}", file=sys.stderr)
        sys.exit(2)

    args.gguf = gguf_path.resolve()
    args.repo = args.repo.resolve()
    if not args.model:
        args.model = gguf_path.stem

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    model_slug = "".join(c if c.isalnum() or c in "._-" else "_" for c in args.model).strip("_")
    run_dir = RUNS_DIR / f"local_{stamp}_{model_slug}_{args.order}"
    run_dir.mkdir(parents=True, exist_ok=True)

    starting_commit = _git_head(args.repo)
    records: list[dict[str, Any]] = []

    with _select_backend(args, args.gguf, run_dir) as backend:
        for idx, cond in enumerate(list(args.order), start=1):
            print(f"[{args.model}] Running condition {cond} ({idx}/2)...")
            rec = _run_condition(cond, idx, run_dir, args, starting_commit, backend)
            records.append(rec)
            print(
                f"[{args.model}] Condition {cond}: {rec['outcomes']['trial_classification']} "
                f"(independent_pass={rec['outcomes']['independent_all_passed']}, "
                f"agent={rec['outcomes']['elapsed_agent_s']}s)"
            )

    summary_lines = [
        f"# Pair Summary ({run_dir.name})",
        "",
        f"- Starting commit: `{starting_commit}`",
        f"- Model: `{args.model}`",
        f"- GGUF: `{args.gguf.name}`",
        f"- Order: `{args.order}`",
        "",
        "| Format | Pos | Classification | Independent Pass | Agent (s) | Eval (s) |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in records:
        o = r["outcomes"]
        summary_lines.append(
            f"| {r['identification']['format']} | {r['identification']['pair_position']} "
            f"| {o['trial_classification']} | {o['independent_all_passed']} "
            f"| {o['elapsed_agent_s']} | {o['elapsed_evaluator_s']} |"
        )
    summary_path = run_dir / "summary.md"
    summary_path.write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
    print(f"Done! Summary written to {summary_path}")


if __name__ == "__main__":
    main()
