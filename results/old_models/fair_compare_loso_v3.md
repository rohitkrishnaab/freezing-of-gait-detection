# Same false-alarm budget for every model (loso_v3, norm=segment)

Mean over 8 unseen patients. 'Chance' = same alarms at random times.

| Budget (false alarms / 10 min) | Model | Actual | Freezes detected | (chance) | Warned before | (chance) | Walking time in alarm |
|---|---|---|---|---|---|---|---|
| 2 | freeze_index | 1.6 | 33% | 14% | 9% | 7% | 0.3% |
| 2 | tcn | 1.6 | 46% | 16% | 16% | 9% | 0.4% |
| 2 | wavetcn | 1.6 | 38% | 13% | 13% | 7% | 0.3% |
| 5 | freeze_index | 4.6 | 56% | 27% | 22% | 16% | 1.0% |
| 5 | tcn | 4.4 | 62% | 27% | 27% | 16% | 1.6% |
| 5 | wavetcn | 4.6 | 52% | 21% | 24% | 13% | 1.0% |
| 10 | freeze_index | 9.5 | 75% | 39% | 41% | 26% | 2.7% |
| 10 | tcn | 9.6 | 80% | 41% | 43% | 27% | 4.5% |
| 10 | wavetcn | 9.4 | 71% | 34% | 41% | 22% | 3.3% |
| 15 | freeze_index | 14.5 | 81% | 46% | 52% | 32% | 4.5% |
| 15 | tcn | 14.3 | 85% | 47% | 50% | 33% | 6.6% |
| 15 | wavetcn | 14.6 | 77% | 42% | 49% | 28% | 4.9% |
| 20 | freeze_index | 19.5 | 88% | 53% | 60% | 38% | 7.5% |
| 20 | tcn | 19.3 | 89% | 53% | 57% | 38% | 9.3% |
| 20 | wavetcn | 19.1 | 81% | 47% | 54% | 33% | 7.2% |
| 30 | freeze_index | 23.9 | 92% | 63% | 75% | 49% | 15.7% |
| 30 | tcn | 29.2 | 93% | 62% | 72% | 48% | 15.5% |
| 30 | wavetcn | 29.2 | 87% | 61% | 64% | 45% | 15.9% |

## Patient by patient: does the difference hold?

| Budget | Comparison | Metric | Mean difference | Patients better / worse / same |
|---|---|---|---|---|
| 5 | tcn - freeze_index | detected | +6% | 4 / 4 / 0 |
| 5 | tcn - freeze_index | early | +5% | 5 / 2 / 1 |
| 5 | wavetcn - freeze_index | detected | -4% | 3 / 5 / 0 |
| 5 | wavetcn - freeze_index | early | +3% | 2 / 4 / 2 |
| 5 | wavetcn - tcn | detected | -10% | 1 / 7 / 0 |
| 5 | wavetcn - tcn | early | -2% | 2 / 6 / 0 |
| 10 | tcn - freeze_index | detected | +5% | 4 / 3 / 1 |
| 10 | tcn - freeze_index | early | +1% | 4 / 4 / 0 |
| 10 | wavetcn - freeze_index | detected | -4% | 3 / 3 / 2 |
| 10 | wavetcn - freeze_index | early | -1% | 4 / 3 / 1 |
| 10 | wavetcn - tcn | detected | -9% | 1 / 6 / 1 |
| 10 | wavetcn - tcn | early | -2% | 2 / 5 / 1 |
| 20 | tcn - freeze_index | detected | +2% | 3 / 4 / 1 |
| 20 | tcn - freeze_index | early | -2% | 3 / 4 / 1 |
| 20 | wavetcn - freeze_index | detected | -6% | 1 / 6 / 1 |
| 20 | wavetcn - freeze_index | early | -6% | 3 / 4 / 1 |
| 20 | wavetcn - tcn | detected | -8% | 1 / 7 / 0 |
| 20 | wavetcn - tcn | early | -4% | 3 / 4 / 1 |
