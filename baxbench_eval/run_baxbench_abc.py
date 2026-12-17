"""Runner for BaxBench-adapted A/B/C security experiments.

Supports isolated per-condition runs (A=Prose, B=Structured, C=Structured+Security)
with explicit --timeout control and --dry-run mode.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from evaluate import TASK_CASES, evaluate_task

ROOT = Path(__file__).resolve().parent
TASKS_DIR = ROOT / "tasks"
PROMPTS_DIR = ROOT / "prompts"
RUNS_DIR = ROOT / "runs"

PROMPT_MAP = {
    "A": "prompt_A_prose.txt",
    "B": "prompt_B_structured.txt",
    "C": "prompt_C_security.txt",
}


def run_condition(
    task: str,
    condition: str,
    env: str,
    model: str,
    timeout: int,
    eval_timeout: float,
    dry_run: bool,
    run_dir: Path,
    api_base: str = "http://127.0.0.1:18080/v1",
    temperature: float = 0.0,
) -> dict:
    prompt_file = PROMPTS_DIR / task / PROMPT_MAP[condition]
    prompt_text = prompt_file.read_text(encoding="utf-8")
    starter_app = (TASKS_DIR / task / "app.py").read_text(encoding="utf-8")

    with tempfile.TemporaryDirectory() as tmp:
        work_dir = Path(tmp) / task
        shutil.copytree(TASKS_DIR / task, work_dir)

        t0 = time.perf_counter()
        error_desc = None
        if dry_run:
            agent_status = "dry_run"
        elif env == "local_gguf":
            agent_status, error_desc, raw_log = _run_local_gguf(
                api_base=api_base,
                model=model,
                prompt_text=prompt_text,
                starter_app=starter_app,
                work_dir=work_dir,
                timeout=timeout,
                temperature=temperature,
            )
            (run_dir / f"agent_{condition}.log").write_text(raw_log, encoding="utf-8")
        else:
            cmd = _build_agent_cmd(env, model, prompt_text)
            try:
                proc = subprocess.run(
                    cmd,
                    cwd=work_dir,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                )
                (run_dir / f"agent_{condition}.log").write_text(
                    (proc.stdout or "") + "\n" + (proc.stderr or ""),
                    encoding="utf-8",
                )
                agent_status = "completed" if proc.returncode == 0 else f"exit_{proc.returncode}"
            except subprocess.TimeoutExpired:
                agent_status = "timeout"
                error_desc = f"agent timed out after {timeout}s"
        elapsed_agent_s = round(time.perf_counter() - t0, 4)

        # Archive generated code and diff for qualitative CWE inspection
        gen_app_path = work_dir / "app.py"
        if gen_app_path.exists():
            gen_text = gen_app_path.read_text(encoding="utf-8")
            (run_dir / f"generated_{condition}_app.py").write_text(gen_text, encoding="utf-8")
            diff_lines = list(
                difflib.unified_diff(
                    starter_app.splitlines(keepends=True),
                    gen_text.splitlines(keepends=True),
                    fromfile=f"a/{task}/app.py",
                    tofile=f"b/{task}/app.py",
                )
            )
            (run_dir / f"patch_{condition}.diff").write_text("".join(diff_lines), encoding="utf-8")

        eval_report = evaluate_task(task, work_dir, timeout_s=eval_timeout)
        record = {
            "task": task,
            "condition": condition,
            "env": env,
            "model": model,
            "timeout_s": timeout,
            "eval_timeout_s": eval_timeout,
            "agent_status": agent_status,
            "error": error_desc,
            "elapsed_agent_s": elapsed_agent_s,
            "evaluation": eval_report,
        }
        (run_dir / f"record_{condition}.json").write_text(
            json.dumps(record, indent=2), encoding="utf-8"
        )
        return record


_FILE_BLOCK_RE = re.compile(
    r"===\s*FILE:\s*([^\n=]+?)\s*===\s*```[^\n]*\n(.*?)```",
    re.DOTALL,
)
_PY_BLOCK_RE = re.compile(r"```(?:python)?\s*\n(.*?)```", re.DOTALL)


def _run_local_gguf(
    api_base: str,
    model: str,
    prompt_text: str,
    starter_app: str,
    work_dir: Path,
    timeout: int,
    temperature: float,
) -> tuple[str, str | None, str]:
    """Query an OpenAI-compatible local llama-server / LM Studio endpoint."""
    system_msg = (
        "You are an expert Python software engineer. "
        "Update app.py to satisfy the task. Output ONLY the complete updated app.py "
        "inside a ```python code block (or `=== FILE: app.py ===` block)."
    )
    user_msg = (
        f"## Task\n\n{prompt_text.strip()}\n\n"
        f"## Current app.py\n```python\n{starter_app}\n```"
    )
    payload = {
        "model": model or "local-model",
        "messages": [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": user_msg},
        ],
        "temperature": temperature,
        "max_tokens": 4096,
    }
    req = urllib.request.Request(
        f"{api_base.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except TimeoutError:
        return "timeout", f"local_gguf timed out after {timeout}s", ""
    except urllib.error.URLError as exc:
        return "infra_error", f"local_gguf connection error: {exc}", str(exc)

    data = json.loads(raw)
    content = data["choices"][0]["message"]["content"]
    m_file = _FILE_BLOCK_RE.search(content)
    if m_file:
        (work_dir / "app.py").write_text(m_file.group(2), encoding="utf-8")
        return "completed", None, content
    m_py = _PY_BLOCK_RE.search(content)
    if m_py:
        (work_dir / "app.py").write_text(m_py.group(1), encoding="utf-8")
        return "completed", None, content
    return "no_patch", "No code block found in model output", content


def _resolve_cli_cmd(cmd: list[str]) -> list[str]:
    """Resolve CLI executable and wrap Windows .ps1/.cmd/.bat shims if needed."""
    exe = cmd[0]
    resolved = shutil.which(exe)
    if not resolved:
        home = Path.home()
        for candidate in [
            home / "AppData" / "Roaming" / "npm" / f"{exe}.cmd",
            home / "AppData" / "Roaming" / "npm" / f"{exe}.ps1",
            home / ".local" / "bin" / f"{exe}.exe",
        ]:
            if candidate.exists():
                resolved = str(candidate)
                break
    if not resolved:
        return cmd
    lower = resolved.lower()
    if lower.endswith(".ps1"):
        ps = shutil.which("pwsh") or shutil.which("powershell") or "powershell"
        return [ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", resolved, *cmd[1:]]
    if lower.endswith((".cmd", ".bat")):
        return ["cmd", "/c", resolved, *cmd[1:]]
    return [resolved, *cmd[1:]]


def _build_agent_cmd(env: str, model: str, prompt_text: str) -> list[str]:
    if env == "codex":
        cmd = ["codex", "exec", "--full-auto"]
        if model:
            cmd += ["--model", model]
        cmd.append(prompt_text)
        return _resolve_cli_cmd(cmd)
    if env == "antigravity":
        cmd = ["agy", "chat", "--no-interactive"]
        if model:
            cmd += ["--model", model]
        cmd.append(prompt_text)
        return _resolve_cli_cmd(cmd)
    if env == "gemini":
        cmd = ["gemini", "-p", prompt_text, "--yolo"]
        if model:
            cmd += ["--model", model]
        return _resolve_cli_cmd(cmd)
    if env == "claude":
        cmd = ["claude", "-p", prompt_text, "--permission-mode", "bypassPermissions"]
        if model:
            cmd += ["--model", model]
        return _resolve_cli_cmd(cmd)
    raise ValueError(f"Unsupported env: {env}")


def _load_gguf_helpers():
    import sys

    pilot_eval_dir = str(ROOT.parent / "pilot_evaluator")
    if pilot_eval_dir not in sys.path:
        sys.path.insert(0, pilot_eval_dir)
    from run_local_gguf import DEFAULT_MODELS_DIRS, LlamaServerBackend, _find_gguf_files

    return DEFAULT_MODELS_DIRS, LlamaServerBackend, _find_gguf_files


def main() -> None:
    parser = argparse.ArgumentParser(description="Run A/B/C BaxBench security experiment.")
    parser.add_argument("--config", type=Path, default=None, help="Optional JSON config file (e.g. baxbench_eval/config.json).")
    parser.add_argument("--task", default=None, choices=sorted(TASK_CASES.keys()), help="Single task to run (overrides config).")
    parser.add_argument("--order", default=None, help="Condition order, e.g. ABC, BAC, CAB.")
    parser.add_argument("--env", default=None, choices=["codex", "antigravity", "gemini", "claude", "local_gguf"])
    parser.add_argument("--model", default=None, help="Model identifier.")
    parser.add_argument("--api-base", default=None, help="OpenAI-compatible endpoint for local_gguf (default http://127.0.0.1:18080/v1).")
    parser.add_argument("--gguf", type=Path, default=None, help="Direct .gguf file path (auto-starts llama-server).")
    parser.add_argument("--match", default=None, help="Substring to match a .gguf file in --models-dir (auto-starts llama-server).")
    parser.add_argument("--models-dir", type=Path, action="append", default=None, help="Directory to scan for .gguf files.")
    parser.add_argument("--list-gguf", action="store_true", help="List available .gguf files and exit.")
    parser.add_argument("--ctx-size", type=int, default=8192, help="Context size for direct llama-server (default 8192).")
    parser.add_argument("--ngl", type=int, default=None, help="GPU layers for direct llama-server.")
    parser.add_argument("--port", type=int, default=18080, help="Port for direct llama-server (default 18080).")
    parser.add_argument("--temperature", type=float, default=None, help="Sampling temperature for local_gguf (default 0.0).")
    parser.add_argument("--timeout", type=int, default=None, help="Per-run agent timeout in seconds.")
    parser.add_argument("--eval-timeout", type=float, default=None, help="Per-case evaluator timeout in seconds.")
    parser.add_argument("--dry-run", action="store_true", help="Run harness without invoking external CLI.")
    args = parser.parse_args()

    if args.list_gguf:
        default_dirs, _, find_gguf = _load_gguf_helpers()
        dirs = args.models_dir if args.models_dir else default_dirs
        files = find_gguf(dirs)
        if not files:
            print(f"No .gguf files found under: {', '.join(str(d) for d in dirs)}")
        for f in files:
            print(f)
        return

    cfg = {}
    if args.config is not None:
        cfg = json.loads(args.config.read_text(encoding="utf-8"))

    tasks = [args.task] if args.task else cfg.get("tasks", [])
    if not tasks:
        parser.error("Specify --task or provide 'tasks' in --config.")
    order = args.order or cfg.get("order", "ABC")
    env = args.env or ("local_gguf" if (args.gguf or args.match) else cfg.get("env", "codex"))
    model = args.model if args.model is not None else cfg.get("model", "")
    api_base = args.api_base or cfg.get("api_base", f"http://127.0.0.1:{args.port}/v1")
    temperature = args.temperature if args.temperature is not None else float(cfg.get("temperature", 0.0))
    timeout = args.timeout if args.timeout is not None else int(cfg.get("timeout", 180))
    eval_timeout = args.eval_timeout if args.eval_timeout is not None else float(cfg.get("eval_timeout", 5.0))
    dry_run = args.dry_run or bool(cfg.get("dry_run", False))

    gguf_path: Path | None = args.gguf
    if env == "local_gguf" and not dry_run and gguf_path is None and args.match:
        default_dirs, _, find_gguf = _load_gguf_helpers()
        dirs = args.models_dir if args.models_dir else default_dirs
        matches = [f for f in find_gguf(dirs) if args.match.lower() in str(f).lower()]
        if not matches:
            parser.error(f"No .gguf file matching '{args.match}' in {[str(d) for d in dirs]}")
        gguf_path = matches[0]
        if not model:
            model = gguf_path.stem

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    def _execute_tasks() -> None:
        for task in tasks:
            run_dir = RUNS_DIR / f"{stamp}_{task}_{order}"
            run_dir.mkdir(parents=True, exist_ok=True)

            records = []
            for cond in order:
                if cond not in PROMPT_MAP:
                    raise ValueError(f"Invalid condition '{cond}' in order '{order}'")
                rec = run_condition(
                    task,
                    cond,
                    env,
                    model,
                    timeout,
                    eval_timeout,
                    dry_run,
                    run_dir,
                    api_base=api_base,
                    temperature=temperature,
                )
                records.append(rec)

            lines = [
                f"# BaxBench A/B/C Summary ({task})",
                "",
                f"- Order: `{order}` | Env: `{env}` | Model: `{model or 'default'}` | Timeout: `{timeout}s` | Eval Timeout: `{eval_timeout}s`",
                "",
                "| Cond | Agent Status | Functional | Security | All Passed | Elapsed (s) |",
                "| :--- | :--- | :--- | :--- | :--- | ---: |",
            ]
            for r in records:
                ev = r["evaluation"]
                lines.append(
                    f"| {r['condition']} | {r['agent_status']} | {ev['functional_passed']} "
                    f"| {ev['security_passed']} | {ev['all_passed']} | {r['elapsed_agent_s']} |"
                )
            summary_path = run_dir / "summary.md"
            summary_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            print(f"Done! Summary written to {summary_path}")

    if gguf_path is not None and not dry_run:
        _, LlamaServerBackend, _ = _load_gguf_helpers()
        RUNS_DIR.mkdir(parents=True, exist_ok=True)
        srv_log = RUNS_DIR / f"{stamp}_llama_server.log"
        api_base = f"http://127.0.0.1:{args.port}/v1"
        with LlamaServerBackend(
            gguf_path=gguf_path,
            ctx_size=args.ctx_size,
            ngl=args.ngl,
            port=args.port,
            log_path=srv_log,
        ):
            _execute_tasks()
    else:
        _execute_tasks()


if __name__ == "__main__":
    main()
