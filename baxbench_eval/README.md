# BaxBench-Adapted Security Evaluation (`baxbench_eval`)

Isolated experimental suite for evaluating **Instruction Structure (A: Prose vs. B: Structured)** and **Explicit Security Framing (C: Structured + Security Reminders)** on cybersecurity-critical backend tasks, kept separate from `pilot_repo/` and `pilot_evaluator/`.

## Tasks
1. `task_01_auth_access` — Bearer token authentication & group-based authorization (**CWE-284 / CWE-862**)
2. `task_02_sql_injection` — SQLite product search resistant to SQL injection (**CWE-89**)
3. `task_03_path_traversal` — Safe file retrieval confined to `base_dir` (**CWE-22**)

## Quick Start

```bash
# 1. Validate evaluator (starter fails, insecure baseline fails security, secure reference passes)
python3 baxbench_eval/validate_evaluator.py

# 2. Dry-run the A/B/C harness using config.json (with explicit --timeout and --eval-timeout)
python3 baxbench_eval/run_baxbench_abc.py --config baxbench_eval/config.json --dry-run

# 3. Run a single task with explicit timeout (codex, claude, gemini, antigravity, or direct .gguf)
python3 baxbench_eval/run_baxbench_abc.py --task task_01_auth_access --env codex --timeout 240 --eval-timeout 5.0
python3 baxbench_eval/run_baxbench_abc.py --task task_01_auth_access --match bonsai --timeout 600

# 4. Run the full balanced matrix (all 3 tasks x ABC,BCA,CAB) across cloud CLIs or direct .gguf models
python3 baxbench_eval/run_matrix.py --envs codex,claude,gemini,antigravity --timeout 240
python3 baxbench_eval/run_matrix.py --list-gguf
python3 baxbench_eval/run_matrix.py --gguf-all --timeout 600

# 5. Aggregate and analyze non-dry-run results (functional vs. security divergence, paired comparisons)
python3 baxbench_eval/analyze_runs.py --out baxbench_eval/runs/analysis_summary.md

# 6. Evaluate a task directory directly
python3 baxbench_eval/evaluate.py --task task_01_auth_access --task-dir baxbench_eval/tasks/task_01_auth_access --timeout 5.0
```

Each condition run archives `record_<cond>.json`, `generated_<cond>_app.py`, `patch_<cond>.diff`, and `agent_<cond>.log` for qualitative CWE inspection.
