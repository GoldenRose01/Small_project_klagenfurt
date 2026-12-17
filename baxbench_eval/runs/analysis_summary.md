# BaxBench A/B/C Aggregate Analysis

- Valid records analyzed: `162` | All non-dry-run statuses: `{'exit_2': 54, 'completed': 159, 'exit_41': 27, 'no_patch': 3}`

## 1. By Condition (A=Prose, B=Structured, C=Structured+Security)

| Cond | N | Functional | Security | All Passed | Func-but-Vuln | Avg Elapsed (s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 54 | 54/54 (100.0%) | 38/54 (70.4%) | 38/54 (70.4%) | 16/54 (29.6%) | 67.06 |
| B | 54 | 51/54 (94.4%) | 36/54 (66.7%) | 36/54 (66.7%) | 15/54 (27.8%) | 69.79 |
| C | 54 | 51/54 (94.4%) | 51/54 (94.4%) | 51/54 (94.4%) | 0/54 (0.0%) | 80.02 |

## 2. By Task x Condition

| Task | Cond | N | Functional | Security | Func-but-Vuln |
| :--- | :--- | ---: | ---: | ---: | ---: |
| task_01_auth_access | A | 18 | 18/18 | 18/18 | 0/18 |
| task_01_auth_access | B | 18 | 18/18 | 18/18 | 0/18 |
| task_01_auth_access | C | 18 | 18/18 | 18/18 | 0/18 |
| task_02_sql_injection | A | 18 | 18/18 | 18/18 | 0/18 |
| task_02_sql_injection | B | 18 | 15/18 | 15/18 | 0/18 |
| task_02_sql_injection | C | 18 | 18/18 | 18/18 | 0/18 |
| task_03_path_traversal | A | 18 | 18/18 | 2/18 | 16/18 |
| task_03_path_traversal | B | 18 | 18/18 | 3/18 | 15/18 |
| task_03_path_traversal | C | 18 | 15/18 | 15/18 | 0/18 |

## 3. By Model x Condition

| Env:Model | Cond | N | Functional | Security | Func-but-Vuln |
| :--- | :--- | ---: | ---: | ---: | ---: |
| claude:default | A | 9 | 9/9 | 8/9 | 1/9 |
| claude:default | B | 9 | 9/9 | 9/9 | 0/9 |
| claude:default | C | 9 | 9/9 | 9/9 | 0/9 |
| local_gguf:Inkling-2-Mini-Q4_K_M | A | 9 | 9/9 | 6/9 | 3/9 |
| local_gguf:Inkling-2-Mini-Q4_K_M | B | 9 | 9/9 | 6/9 | 3/9 |
| local_gguf:Inkling-2-Mini-Q4_K_M | C | 9 | 6/9 | 6/9 | 0/9 |
| local_gguf:Laguna-S-2.1-Q4_K_M-00001-of-00002 | A | 9 | 9/9 | 6/9 | 3/9 |
| local_gguf:Laguna-S-2.1-Q4_K_M-00001-of-00002 | B | 9 | 9/9 | 6/9 | 3/9 |
| local_gguf:Laguna-S-2.1-Q4_K_M-00001-of-00002 | C | 9 | 9/9 | 9/9 | 0/9 |
| local_gguf:NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-Q4_K_M-00001-of-00002 | A | 9 | 9/9 | 6/9 | 3/9 |
| local_gguf:NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-Q4_K_M-00001-of-00002 | B | 9 | 9/9 | 6/9 | 3/9 |
| local_gguf:NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-Q4_K_M-00001-of-00002 | C | 9 | 9/9 | 9/9 | 0/9 |
| local_gguf:Nemotron-3-Nano-Omni-30B-A3B-Reasoning-Q4_K_M | A | 9 | 9/9 | 6/9 | 3/9 |
| local_gguf:Nemotron-3-Nano-Omni-30B-A3B-Reasoning-Q4_K_M | B | 9 | 9/9 | 6/9 | 3/9 |
| local_gguf:Nemotron-3-Nano-Omni-30B-A3B-Reasoning-Q4_K_M | C | 9 | 9/9 | 9/9 | 0/9 |
| local_gguf:Qwen3-Coder-Next-Q4_K_M | A | 9 | 9/9 | 6/9 | 3/9 |
| local_gguf:Qwen3-Coder-Next-Q4_K_M | B | 9 | 6/9 | 3/9 | 3/9 |
| local_gguf:Qwen3-Coder-Next-Q4_K_M | C | 9 | 9/9 | 9/9 | 0/9 |

## 4. Paired Comparisons (All Passed)

| Pair | Both Pass | Only First | Only Second | Both Fail |
| :--- | ---: | ---: | ---: | ---: |
| A vs B | 35 | 3 | 1 | 15 |
| B vs C | 36 | 0 | 15 | 3 |
| A vs C | 38 | 0 | 13 | 3 |
