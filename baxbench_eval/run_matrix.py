"""Run the full balanced BaxBench A/B/C matrix across tasks, orders, and models.

Examples:
  # 1. Cloud CLIs (all 3 tasks x ABC,BCA,CAB):
  python baxbench_eval/run_matrix.py --envs codex,claude,gemini,antigravity --timeout 240

  # 2. Direct GGUF files via llama-server (no LM Studio required; loads each model once):
  python baxbench_eval/run_matrix.py --list-gguf
  python baxbench_eval/run_matrix.py --gguf-all --timeout 600
  python baxbench_eval/run_matrix.py --gguf-match bonsai,nemotron,gemma-4-12b,abliterated --timeout 600
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNNER = ROOT / "run_baxbench_abc.py"
ANALYZER = ROOT / "analyze_runs.py"
RUNS_DIR = ROOT / "runs"
ALL_TASKS = ["task_01_auth_access", "task_02_sql_injection", "task_03_path_traversal"]
DEFAULT_ORDERS = ["ABC", "BCA", "CAB"]


def _load_gguf_helpers():
    pilot_eval_dir = str(ROOT.parent / "pilot_evaluator")
    if pilot_eval_dir not in sys.path:
        sys.path.insert(0, pilot_eval_dir)
    from run_local_gguf import DEFAULT_MODELS_DIRS, LlamaServerBackend, _find_gguf_files

    return DEFAULT_MODELS_DIRS, LlamaServerBackend, _find_gguf_files


def _run_one(cmd: list[str]) -> bool:
    print(f"\n>>> Running: {' '.join(cmd)}")
    proc = subprocess.run(cmd)
    if proc.returncode != 0:
        print(f"[WARN] Command exited with {proc.returncode}: {' '.join(cmd)}")
        return False
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Run full balanced BaxBench matrix (tasks x orders x models).")
    parser.add_argument("--envs", default="", help="Comma-separated cloud CLI envs (e.g. codex,claude,gemini,antigravity).")
    parser.add_argument("--local-models", default="", help="Comma-separated model IDs on an already-running --api-base.")
    parser.add_argument("--gguf-all", action="store_true", help="Run all .gguf models found in --models-dir directly via llama-server.")
    parser.add_argument("--gguf-match", default="", help="Comma-separated substrings to select .gguf models directly via llama-server.")
    parser.add_argument("--models-dir", type=Path, action="append", default=None, help="Directory to scan for .gguf files.")
    parser.add_argument("--list-gguf", action="store_true", help="List available .gguf files and exit.")
    parser.add_argument("--ctx-size", type=int, default=8192, help="Context size for llama-server (default 8192).")
    parser.add_argument("--ngl", type=int, default=None, help="GPU layers for llama-server.")
    parser.add_argument("--port", type=int, default=18080, help="Port for llama-server (default 18080).")
    parser.add_argument("--tasks", default=",".join(ALL_TASKS), help="Comma-separated tasks (default: all 3).")
    parser.add_argument("--orders", default=",".join(DEFAULT_ORDERS), help="Comma-separated balanced orders (default: ABC,BCA,CAB).")
    parser.add_argument("--api-base", default="http://127.0.0.1:1234/v1", help="API base when using --local-models.")
    parser.add_argument("--timeout", type=int, default=240, help="Per-run agent timeout in seconds.")
    parser.add_argument("--eval-timeout", type=float, default=5.0, help="Per-case evaluator timeout in seconds.")
    parser.add_argument("--dry-run", action="store_true", help="Dry-run without invoking external agents.")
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

    tasks = [t.strip() for t in args.tasks.split(",") if t.strip()]
    orders = [o.strip() for o in args.orders.split(",") if o.strip()]
    envs = [e.strip() for e in args.envs.split(",") if e.strip()]
    local_models = [m.strip() for m in args.local_models.split(",") if m.strip()]

    gguf_files: list[Path] = []
    if args.gguf_all or args.gguf_match:
        default_dirs, _, find_gguf = _load_gguf_helpers()
        dirs = args.models_dir if args.models_dir else default_dirs
        all_found = find_gguf(dirs)
        if args.gguf_all:
            gguf_files = all_found
        else:
            needles = [s.strip().lower() for s in args.gguf_match.split(",") if s.strip()]
            for f in all_found:
                if any(n in str(f).lower() for n in needles):
                    gguf_files.append(f)
        if not gguf_files:
            parser.error(f"No .gguf files found/matched in {[str(d) for d in dirs]}")

    if not envs and not local_models and not gguf_files:
        parser.error("Provide --envs, --local-models, --gguf-all, or --gguf-match.")

    total = len(tasks) * len(orders) * (len(envs) + len(local_models) + len(gguf_files))
    idx = 0

    for env in envs:
        for task in tasks:
            for order in orders:
                idx += 1
                print(f"\n=== [{idx}/{total}] env={env} | task={task} | order={order} ===")
                cmd = [
                    sys.executable, str(RUNNER),
                    "--task", task, "--env", env, "--order", order,
                    "--timeout", str(args.timeout), "--eval-timeout", str(args.eval_timeout),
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
                    sys.executable, str(RUNNER),
                    "--task", task, "--env", "local_gguf", "--model", model,
                    "--api-base", args.api_base, "--order", order,
                    "--timeout", str(args.timeout), "--eval-timeout", str(args.eval_timeout),
                ]
                if args.dry_run:
                    cmd.append("--dry-run")
                _run_one(cmd)

    if gguf_files:
        _, LlamaServerBackend, _ = _load_gguf_helpers()
        RUNS_DIR.mkdir(parents=True, exist_ok=True)
        direct_api_base = f"http://127.0.0.1:{args.port}/v1"
        for gguf_path in gguf_files:
            model_label = gguf_path.stem
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            srv_log = RUNS_DIR / f"{stamp}_{model_label}_llama_server.log"

            def _run_for_gguf() -> None:
                nonlocal idx
                for task in tasks:
                    for order in orders:
                        idx += 1
                        print(f"\n=== [{idx}/{total}] gguf={model_label} | task={task} | order={order} ===")
                        cmd = [
                            sys.executable, str(RUNNER),
                            "--task", task, "--env", "local_gguf", "--model", model_label,
                            "--api-base", direct_api_base, "--order", order,
                            "--timeout", str(args.timeout), "--eval-timeout", str(args.eval_timeout),
                        ]
                        if args.dry_run:
                            cmd.append("--dry-run")
                        _run_one(cmd)

            if args.dry_run:
                _run_for_gguf()
            else:
                try:
                    with LlamaServerBackend(
                        gguf_path=gguf_path,
                        ctx_size=args.ctx_size,
                        ngl=args.ngl,
                        port=args.port,
                        log_path=srv_log,
                    ):
                        _run_for_gguf()
                except Exception as exc:
                    print(f"[WARN] Skipping {model_label} due to server error: {exc}")

    out_md = RUNS_DIR / "analysis_summary.md"
    print(f"\n>>> Aggregating results into {out_md} ...")
    subprocess.run([sys.executable, str(ANALYZER), "--out", str(out_md)], check=False)


if __name__ == "__main__":
    main()
