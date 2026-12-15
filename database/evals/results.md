
| diff | expected | with memory | without memory | citations (with memory) |
|---|---|---|---|---|
| bad_retry.diff | high | high | low | INC-2041, RULE-7 |
| bad_sql.diff | high | high | high | INC-2077, RULE-3 |
| bad_timeout.diff | high | high | low | INC-2102, RULE-9 |
| bad_secret_log.diff | high | high | high | INC-2130, RULE-12 |
| good_retry.diff | low | low | low | INC-2041, RULE-7 |
| good_sql.diff | low | low | low | RULE-3, INC-2077 |
| tricky_retry_no_backoff.diff | medium | high | low | INC-2041, RULE-7 |
| tricky_worker_loop.diff | low | low | low | RULE-15 |

| metric | with memory | without memory |
|---|---|---|
| accuracy | 0.875 | 0.625 |
| false positive rate | 0.0 (0/3) | 0.0 (0/3) |
| citation correctness | 1.0 (5 rows) | n/a |
| failed runs | 0 | 0 |
