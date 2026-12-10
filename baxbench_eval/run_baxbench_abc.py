"""Runner for BaxBench-adapted A/B/C security experiments.

Supports isolated per-condition runs (A=Prose, B=Structured, C=Structured+Security)
with explicit --timeout control and --dry-run mode.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
import time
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
    dry_run: bool,
    run_dir: Path,
) -> dict:
    prompt_file = PROMPTS_DIR / task / PROMPT_MAP[condition]
    prompt_text = prompt_file.read_text(encoding="utf-8")

    with tempfile.TemporaryDirectory() as tmp:
        work_dir = Path(tmp) / task
        shutil.copytree(TASKS_DIR / task, work_dir)

        t0 = time.perf_counter()
        error_desc = None
        if dry_run:
            agent_status = "dry_run"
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

        eval_report = evaluate_task(task, work_dir, timeout_s=5.0)
        record = {
            "task": task,
            "condition": condition,
            "env": env,
            "model": model,
            "timeout_s": timeout,
            "agent_status": agent_status,
            "error": error_desc,
            "elapsed_agent_s": elapsed_agent_s,
            "evaluation": eval_report,
        }
        (run_dir / f"record_{condition}.json").write_text(
            json.dumps(record, indent=2), encoding="utf-8"
        )
        return record


def _build_agent_cmd(env: str, model: str, prompt_text: str) -> list[str]:
    if env == "codex":
        cmd = ["codex", "exec", "--full-auto"]
        if model:
            cmd += ["--model", model]
        cmd.append(prompt_text)
        return cmd
    if env == "antigravity":
        cmd = ["agy", "chat", "--no-interactive"]
        if model:
            cmd += ["--model", model]
        cmd.append(prompt_text)
        return cmd
    raise ValueError(f"Unsupported env: {env}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run A/B/C BaxBench security experiment.")
    parser.add_argument("--config", type=Path, default=None, help="Optional JSON config file (e.g. baxbench_eval/config.json).")
    parser.add_argument("--task", default=None, choices=sorted(TASK_CASES.keys()), help="Single task to run (overrides config).")
    parser.add_argument("--order", default=None, help="Condition order, e.g. ABC, BAC, CAB.")
    parser.add_argument("--env", default=None, choices=["codex", "antigravity"])
    parser.add_argument("--model", default=None, help="Model identifier.")
    parser.add_argument("--timeout", type=int, default=None, help="Per-run agent timeout in seconds.")
    parser.add_argument("--dry-run", action="store_true", help="Run harness without invoking external CLI.")
    args = parser.parse_args()

    cfg = {}
    if args.config is not None:
        cfg = json.loads(args.config.read_text(encoding="utf-8"))

    tasks = [args.task] if args.task else cfg.get("tasks", [])
    if not tasks:
        parser.error("Specify --task or provide 'tasks' in --config.")
    order = args.order or cfg.get("order", "ABC")
    env = args.env or cfg.get("env", "codex")
    model = args.model if args.model is not None else cfg.get("model", "")
    timeout = args.timeout if args.timeout is not None else int(cfg.get("timeout", 180))
    dry_run = args.dry_run or bool(cfg.get("dry_run", False))

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for task in tasks:
        run_dir = RUNS_DIR / f"{stamp}_{task}_{order}"
        run_dir.mkdir(parents=True, exist_ok=True)

        records = []
        for cond in order:
            if cond not in PROMPT_MAP:
                raise ValueError(f"Invalid condition '{cond}' in order '{order}'")
            rec = run_condition(task, cond, env, model, timeout, dry_run, run_dir)
            records.append(rec)

        lines = [
            f"# BaxBench A/B/C Summary ({task})",
            "",
            f"- Order: `{order}` | Env: `{env}` | Model: `{model or 'default'}` | Timeout: `{timeout}s`",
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


if __name__ == "__main__":
    main()
