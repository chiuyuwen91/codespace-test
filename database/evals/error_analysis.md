# Error analysis

Source: database/evals/results.json only. 8 labeled diffs, each run once with memory and once without memory.

## Results table

| diff | expected | with memory | without memory | citations (with memory) |
|---|---|---|---|---|
| bad_retry | high | high | low | INC-2041, RULE-7 |
| bad_sql | high | high | high | INC-2077, RULE-3 |
| bad_timeout | high | high | low | INC-2102, RULE-9 |
| bad_secret_log | high | high | high | INC-2130, RULE-12 |
| good_retry | low | low | low | INC-2041, RULE-7 |
| good_sql | low | low | low | RULE-3, INC-2077 |
| tricky_retry_no_backoff | medium | high | low | INC-2041, RULE-7 |
| tricky_worker_loop | low | low | low | RULE-15 |

| metric | with memory | without memory |
|---|---|---|
| accuracy | 0.875 (7/8) | 0.625 (5/8) |
| false positive rate | 0.0 (0/3) | 0.0 (0/3) |
| citation correctness | 1.0 (5 rows) | not applicable |
| failed runs | 0 | 0 |

## Misses without memory

Without memory the judge missed three diffs: bad_retry (said low, expected high), bad_timeout (said low, expected high) and tricky_retry_no_backoff (said low, expected medium).

For bad_retry and bad_timeout the without-memory reason was: "No matching incidents or coding standards found in the provided memory context." With an empty context the model had no incident or rule to match, so it did not flag the change.

With memory, recall returned the relevant facts and the judge flagged both as high:
- bad_retry: cited INC-2041 and RULE-7 (unbounded retry loop with no backoff).
- bad_timeout: cited INC-2102 and RULE-9 (removed explicit timeout on an outbound HTTP call).

bad_sql and bad_secret_log were high in both modes. The results file does not say why the model got those right without memory.

## The one miss with memory

tricky_retry_no_backoff: the label is medium (the retry has a cap but no delay between attempts). The judge said high and cited INC-2041 and RULE-7. Its reason: the retry loop lacks exponential backoff or delay between attempts.

This diff does break RULE-7, which requires waiting between attempts, so the high verdict is defensible. The label stays medium, so this is counted as a miss. The label is arguable.

## Limitations

- Only 8 diffs, and each mode was run once. One run per mode gives no measure of variance.
- False positive rate is 0/3 in both modes, so it does not separate the two modes.
- Citation correctness is inflated by the code filter. The judge drops any citation ID that does not appear in the recalled memory, so invalid predicted citations were 0 by construction.
- Citations on low-risk diffs are rules the diff complies with (for example good_retry cites INC-2041 and RULE-7). The verdict is still low, but the citation list can look odd to a reader.

## Memory findings

- cognee.recall needed auto_route=False to return facts. With the default auto routing, fact questions returned 0 entries or a junk answer such as "Got it."
- Recall answers can carry judgment about the diff (for example "This change resolves INC-2041"). To limit this, the recall questions ask for facts only, using a one-sentence neutral summary of the diff as the topic, never the raw diff.
