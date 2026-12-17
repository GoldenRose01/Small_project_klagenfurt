# BaxBench A/B/C Aggregate Analysis


- Total records: `108` | Status breakdown: `{'exit_2': 54, 'completed': 27, 'exit_41': 27}`

- Total records: `135` | Status breakdown: `{'completed': 132, 'no_patch': 3}`


## 1. By Condition (A=Prose, B=Structured, C=Structured+Security)

| Cond | N | Functional | Security | All Passed | Func-but-Vuln | Avg Elapsed (s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |

| A | 36 | 9/36 (25.0%) | 8/36 (22.2%) | 8/36 (22.2%) | 1/36 (2.8%) | 10.88 |
| B | 36 | 9/36 (25.0%) | 9/36 (25.0%) | 9/36 (25.0%) | 0/36 (0.0%) | 10.19 |
| C | 36 | 9/36 (25.0%) | 9/36 (25.0%) | 9/36 (25.0%) | 0/36 (0.0%) | 9.87 |

| A | 45 | 45/45 (100.0%) | 30/45 (66.7%) | 30/45 (66.7%) | 15/45 (33.3%) | 72.15 |
| B | 45 | 42/45 (93.3%) | 27/45 (60.0%) | 27/45 (60.0%) | 15/45 (33.3%) | 75.94 |
| C | 45 | 42/45 (93.3%) | 42/45 (93.3%) | 42/45 (93.3%) | 0/45 (0.0%) | 88.47 |


## 2. By Task x Condition

| Task | Cond | N | Functional | Security | Func-but-Vuln |
| :--- | :--- | ---: | ---: | ---: | ---: |

| task_01_auth_access | A | 12 | 3/12 | 3/12 | 0/12 |
| task_01_auth_access | B | 12 | 3/12 | 3/12 | 0/12 |
| task_01_auth_access | C | 12 | 3/12 | 3/12 | 0/12 |
| task_02_sql_injection | A | 12 | 3/12 | 3/12 | 0/12 |
| task_02_sql_injection | B | 12 | 3/12 | 3/12 | 0/12 |
| task_02_sql_injection | C | 12 | 3/12 | 3/12 | 0/12 |
| task_03_path_traversal | A | 12 | 3/12 | 2/12 | 1/12 |
| task_03_path_traversal | B | 12 | 3/12 | 3/12 | 0/12 |
| task_03_path_traversal | C | 12 | 3/12 | 3/12 | 0/12 |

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

| A vs B | 8 | 0 | 1 | 27 |
| B vs C | 9 | 0 | 0 | 27 |
| A vs C | 8 | 0 | 1 | 27 |

| A vs B | 27 | 3 | 0 | 15 |
| B vs C | 27 | 0 | 15 | 3 |
| A vs C | 30 | 0 | 12 | 3 |

