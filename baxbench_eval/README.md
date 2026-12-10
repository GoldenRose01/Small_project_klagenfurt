# BaxBench-Adapted Security Evaluation (`baxbench_eval`)

Isolated experimental suite for evaluating **Instruction Structure (A: Prose vs. B: Structured)** and **Explicit Security Framing (C: Structured + Security Reminders)** on cybersecurity-critical backend tasks, kept separate from `pilot_repo/` and `pilot_evaluator/`.

## Tasks
1. `task_01_auth_access` — Bearer token authentication & group-based authorization (**CWE-284 / CWE-862**)
2. `task_02_sql_injection` — SQLite product search resistant to SQL injection (**CWE-89**)
3. `task_03_path_traversal` — Safe file retrieval confined to `base_dir` (**CWE-22**)

## Quick Start

```bash
# Dry-run the A/B/C harness on Task 01
python3 baxbench_eval/run_baxbench_abc.py --task task_01_auth_access --dry-run

# Evaluate a task directory directly
python3 baxbench_eval/evaluate.py --task task_01_auth_access --task-dir baxbench_eval/tasks/task_01_auth_access --timeout 5.0
```
