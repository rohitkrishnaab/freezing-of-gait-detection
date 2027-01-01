# Three warning levels

79 patients with freezes, average per patient. Each limit was set on other patients.

| Level | Limit (false alarms / 10 min) | Model | Actual | Detected | Warned before |
|---|---|---|---|---|---|
| Low | 5 | freeze_index | 4.7 | 31% | 17% |
| Low | 5 | tcn | 4.9 | 39% | 23% |
| Medium | 3 | freeze_index | 3.0 | 22% | 11% |
| Medium | 3 | tcn | 3.0 | 29% | 14% |
| High | 1 | freeze_index | 1.1 | 7% | 2% |
| High | 1 | tcn | 1.0 | 19% | 8% |

# Compared with luck at the same 10 false alarms per 10 minutes

Share of all freezes. A fresh warning is an alarm that starts in the last 5 s before a freeze, at least 10 s after the last one.

| Model | Detected (luck) | Warned before (luck) | Fresh warning (luck) |
|---|---|---|---|
| freeze_index | 50% (37%) | 32% (27%) | 12% (11%) |
| tcn | 63% (43%) | 43% (32%) | 19% (13%) |
