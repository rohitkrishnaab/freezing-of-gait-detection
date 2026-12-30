# Same false-alarm budget for every model (loso_v4, norm=calib)

Mean over 8 unseen patients. 'Chance' = same alarms at random times.

| Budget (false alarms / 10 min) | Model | Actual | Freezes detected | (chance) | Warned before | (chance) | Walking time in alarm |
|---|---|---|---|---|---|---|---|
| 2 | freeze_index | 1.8 | 29% | 13% | 7% | 7% | 0.3% |
| 2 | tcn | 1.7 | 44% | 17% | 21% | 12% | 0.5% |
| 2 | wavetcn | 1.7 | 44% | 19% | 16% | 12% | 0.3% |
| 5 | freeze_index | 4.6 | 51% | 25% | 14% | 14% | 1.2% |
| 5 | tcn | 4.5 | 56% | 24% | 29% | 17% | 1.4% |
| 5 | wavetcn | 4.3 | 54% | 25% | 25% | 16% | 0.9% |
| 10 | freeze_index | 9.4 | 73% | 39% | 31% | 25% | 2.9% |
| 10 | tcn | 9.4 | 67% | 32% | 43% | 24% | 3.3% |
| 10 | wavetcn | 9.2 | 66% | 34% | 41% | 23% | 2.4% |
| 15 | freeze_index | 14.6 | 79% | 48% | 42% | 33% | 4.8% |
| 15 | tcn | 14.3 | 76% | 43% | 53% | 31% | 6.4% |
| 15 | wavetcn | 14.3 | 72% | 40% | 48% | 28% | 4.1% |
| 20 | freeze_index | 19.5 | 88% | 54% | 57% | 39% | 7.3% |
| 20 | tcn | 19.1 | 83% | 50% | 65% | 38% | 10.7% |
| 20 | wavetcn | 19.2 | 78% | 46% | 55% | 33% | 5.7% |
| 30 | freeze_index | 24.7 | 91% | 64% | 72% | 49% | 16.2% |
| 30 | tcn | 29.3 | 94% | 61% | 79% | 49% | 17.2% |
| 30 | wavetcn | 29.3 | 81% | 55% | 65% | 40% | 9.4% |

## Patient by patient: does the difference hold?

| Budget | Comparison | Metric | Mean difference | Patients better / worse / same |
|---|---|---|---|---|
| 5 | tcn - freeze_index | detected | +5% | 6 / 2 / 0 |
| 5 | tcn - freeze_index | early | +15% | 6 / 1 / 1 |
| 5 | wavetcn - freeze_index | detected | +3% | 5 / 2 / 1 |
| 5 | wavetcn - freeze_index | early | +12% | 6 / 2 / 0 |
| 5 | wavetcn - tcn | detected | -1% | 2 / 3 / 3 |
| 5 | wavetcn - tcn | early | -4% | 2 / 5 / 1 |
| 10 | tcn - freeze_index | detected | -6% | 4 / 3 / 1 |
| 10 | tcn - freeze_index | early | +12% | 4 / 3 / 1 |
| 10 | wavetcn - freeze_index | detected | -7% | 5 / 3 / 0 |
| 10 | wavetcn - freeze_index | early | +10% | 5 / 3 / 0 |
| 10 | wavetcn - tcn | detected | -1% | 4 / 4 / 0 |
| 10 | wavetcn - tcn | early | -3% | 4 / 3 / 1 |
| 20 | tcn - freeze_index | detected | -5% | 3 / 4 / 1 |
| 20 | tcn - freeze_index | early | +8% | 5 / 3 / 0 |
| 20 | wavetcn - freeze_index | detected | -10% | 3 / 4 / 1 |
| 20 | wavetcn - freeze_index | early | -2% | 5 / 3 / 0 |
| 20 | wavetcn - tcn | detected | -5% | 3 / 3 / 2 |
| 20 | wavetcn - tcn | early | -10% | 2 / 6 / 0 |
