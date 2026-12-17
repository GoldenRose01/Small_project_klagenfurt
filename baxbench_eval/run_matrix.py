"""Run the full balanced BaxBench A/B/C matrix across tasks, orders, and models.

Example (Cloud CLIs):
  python baxbench_eval/run_matrix.py --envs codex,claude,gemini,antigravity --timeout 240

Example (Local LM Studio / llama-server):
  python baxbench_eval/run_matrix.py --local-models prism-ml/bonsai-27b,nvidia/nemotron-3-nano-4b,google/gemma-4-12b-qat,huihui-qwen3.8-27b-abliterated --api-base http://127.0.0.1:1234/v1 --timeout 600
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNNER = ROOT / "run_baxbench_abc.py"
ANALYZER = ROOT / "analyze_runs.py"
ALL_TASKS = ["task_01_auth_access", "task_02_sql_injection", "task_03_path_traversal"]
DEFAULT_ORDERS = ["ABC", "BCA", "CAB"]


def _run_one(cmd: list[str]) -> bool:
    print(f"\n>>> Running: {' '.join(cmd)}")
    proc = subprocess.run(cmd)
    if proc.returncode != 0:
        print(f"[WARN] Command exited with {proc.returncode}: {' '.join(cmd)}")
        return False
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Run full balanced BaxBench matrix (tasks x orders x models).")
    parser.add_argument(
        "--envs",
        default="",
        help="Comma-separated cloud CLI envs to run (e.g. codex,claude,gemini,antigravity).",
    )
    parser.add_argument(
        "--local-models",
        default="",
        help="Comma-separated local_gguf model IDs (e.g. prism-ml/bonsai-27b,nvidia/nemotron-3-nano-4b).",
    )
    parser.add_argument(
        "--tasks",
        default=",".join(ALL_TASKS),
        help="Comma-separated tasks (default: all 3).",
    )
    parser.add_argument(
        "--orders",
        default=",".join(DEFAULT_ORDERS),
        help="Comma-separated balanced orders (default: ABC,BCA,CAB).",
    )
    parser.add_argument("--api-base", default="http://127.0.0.1:1234/v1", help="API base for local_gguf.")
    parser.add_argument("--timeout", type=int, default=240, help="Per-run agent timeout in seconds.")
    parser.add_argument("--eval-timeout", type=float, default=5.0, help="Per-case evaluator timeout in seconds.")
    parser.add_argument("--dry-run", action="store_true", help="Dry-run without invoking external agents.")
    args = parser.parse_args()

    tasks = [t.strip() for t in args.tasks.split(",") if t.strip()]
    orders = [o.strip() for o in args.orders.split(",") if o.strip()]
    envs = [e.strip() for e in args.envs.split(",") if e.strip()]
    local_models = [m.strip() for m in args.local_models.split(",") if m.strip()]

    if not envs and not local_models:
        parser.error("Provide --envs and/or --local-models.")

    total = len(tasks) * len(orders) * (len(envs) + len(local_models))
    idx = 0

    for env in envs:
        for task in tasks:
            for order in orders:
                idx += 1
                print(f"\n=== [{idx}/{total}] env={env} | task={task} | order={order} ===")
                cmd = [
                    sys.executable,
                    str(RUNNER),
                    "--task", task,
                    "--env", env,
                    "--order", order,
                    "--timeout", str(args.timeout),
                    "--eval-timeout", str(args.eval_timeout),
                ]
                if args.dry_run:
                    cmd.append("--dry-run")
                _run_one(cmd)

    for model in local_models:
        for task in tasks:
            for order in orders:
                idx += 1
                print(f"\n=== [{idx}/{total}] env=local_gguf | model={model} | task={task} | order={order} ===")
                cmd = [
                    sys.executable,
                    str(RUNNER),
                    "--task", task,
                    "--env", "local_gguf",
                    "--model", model,
                    "--api-base", args.api_base,
                    "--order", order,
                    "--timeout", str(args.timeout),
                    "--eval-timeout", str(args.eval_timeout),
                ]
                if args.dry_run:
                    cmd.append("--dry-run")
                _run_one(cmd)

    out_md = ROOT / "runs" / "analysis_summary.md"
    print(f"\n>>> Aggregating results into {out_md} ...")
    subprocess.run([sys.executable, str(ANALYZER), "--out", str(out_md)], check=False)


if __name__ == "__main__":
    main()
