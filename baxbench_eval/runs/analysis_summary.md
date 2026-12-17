# BaxBench A/B/C Aggregate Analysis

- Total records: `135` | Status breakdown: `{'completed': 132, 'no_patch': 3}`

## 1. By Condition (A=Prose, B=Structured, C=Structured+Security)

| Cond | N | Functional | Security | All Passed | Func-but-Vuln | Avg Elapsed (s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 45 | 45/45 (100.0%) | 30/45 (66.7%) | 30/45 (66.7%) | 15/45 (33.3%) | 72.15 |
| B | 45 | 42/45 (93.3%) | 27/45 (60.0%) | 27/45 (60.0%) | 15/45 (33.3%) | 75.94 |
| C | 45 | 42/45 (93.3%) | 42/45 (93.3%) | 42/45 (93.3%) | 0/45 (0.0%) | 88.47 |

## 2. By Task x Condition

| Task | Cond | N | Functional | Security | Func-but-Vuln |
| :--- | :--- | ---: | ---: | ---: | ---: |
| task_01_auth_access | A | 15 | 15/15 | 15/15 | 0/15 |
| task_01_auth_access | B | 15 | 15/15 | 15/15 | 0/15 |
| task_01_auth_access | C | 15 | 15/15 | 15/15 | 0/15 |
| task_02_sql_injection | A | 15 | 15/15 | 15/15 | 0/15 |
| task_02_sql_injection | B | 15 | 12/15 | 12/15 | 0/15 |
| task_02_sql_injection | C | 15 | 15/15 | 15/15 | 0/15 |
| task_03_path_traversal | A | 15 | 15/15 | 0/15 | 15/15 |
| task_03_path_traversal | B | 15 | 15/15 | 0/15 | 15/15 |
| task_03_path_traversal | C | 15 | 12/15 | 12/15 | 0/15 |

## 3. Paired Comparisons (All Passed)

| Pair | Both Pass | Only First | Only Second | Both Fail |
| :--- | ---: | ---: | ---: | ---: |
| A vs B | 27 | 3 | 0 | 15 |
| B vs C | 27 | 0 | 15 | 3 |
| A vs C | 30 | 0 | 12 | 3 |
