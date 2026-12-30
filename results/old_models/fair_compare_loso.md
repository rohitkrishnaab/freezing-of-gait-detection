# Same false-alarm budget for every model (loso, norm=segment)

Mean over 8 unseen patients. 'Chance' = same alarms at random times.

| Budget (false alarms / 10 min) | Model | Actual | Freezes detected | (chance) | Warned before | (chance) | Walking time in alarm |
|---|---|---|---|---|---|---|---|
| 2 | freeze_index | 1.6 | 33% | 14% | 9% | 7% | 0.3% |
| 2 | tcn | 1.4 | 32% | 12% | 12% | 7% | 0.5% |
| 2 | wavetcn | 1.6 | 38% | 17% | 10% | 8% | 0.3% |
| 5 | freeze_index | 4.6 | 56% | 27% | 22% | 16% | 1.0% |
| 5 | tcn | 4.6 | 44% | 21% | 21% | 13% | 1.7% |
| 5 | wavetcn | 4.5 | 53% | 27% | 18% | 15% | 0.9% |
| 10 | freeze_index | 9.5 | 75% | 39% | 41% | 26% | 2.7% |
| 10 | tcn | 9.4 | 58% | 32% | 33% | 20% | 3.7% |
| 10 | wavetcn | 9.4 | 68% | 37% | 34% | 23% | 3.1% |
| 15 | freeze_index | 14.5 | 81% | 46% | 52% | 32% | 4.5% |
| 15 | tcn | 14.4 | 68% | 39% | 39% | 25% | 5.5% |
| 15 | wavetcn | 14.3 | 74% | 43% | 42% | 29% | 5.0% |
| 20 | freeze_index | 19.5 | 88% | 53% | 60% | 38% | 7.5% |
| 20 | tcn | 19.5 | 78% | 46% | 47% | 31% | 8.4% |
| 20 | wavetcn | 19.5 | 78% | 48% | 49% | 33% | 7.1% |
| 30 | freeze_index | 23.9 | 92% | 63% | 75% | 49% | 15.7% |
| 30 | tcn | 29.5 | 87% | 59% | 57% | 44% | 14.5% |
| 30 | wavetcn | 29.4 | 87% | 60% | 64% | 45% | 12.1% |

## Patient by patient: does the difference hold?

| Budget | Comparison | Metric | Mean difference | Patients better / worse / same |
|---|---|---|---|---|
| 5 | tcn - freeze_index | detected | -12% | 1 / 6 / 1 |
| 5 | tcn - freeze_index | early | -1% | 2 / 5 / 1 |
| 5 | wavetcn - freeze_index | detected | -3% | 3 / 5 / 0 |
| 5 | wavetcn - freeze_index | early | -3% | 3 / 5 / 0 |
| 5 | wavetcn - tcn | detected | +9% | 6 / 2 / 0 |
| 5 | wavetcn - tcn | early | -2% | 2 / 3 / 3 |
| 10 | tcn - freeze_index | detected | -17% | 0 / 6 / 2 |
| 10 | tcn - freeze_index | early | -8% | 2 / 5 / 1 |
| 10 | wavetcn - freeze_index | detected | -7% | 1 / 6 / 1 |
| 10 | wavetcn - freeze_index | early | -8% | 3 / 5 / 0 |
| 10 | wavetcn - tcn | detected | +10% | 4 / 2 / 2 |
| 10 | wavetcn - tcn | early | +0% | 3 / 4 / 1 |
| 20 | tcn - freeze_index | detected | -10% | 1 / 7 / 0 |
| 20 | tcn - freeze_index | early | -13% | 1 / 6 / 1 |
| 20 | wavetcn - freeze_index | detected | -10% | 1 / 6 / 1 |
| 20 | wavetcn - freeze_index | early | -11% | 2 / 6 / 0 |
| 20 | wavetcn - tcn | detected | +0% | 4 / 3 / 1 |
| 20 | wavetcn - tcn | early | +2% | 4 / 2 / 2 |
