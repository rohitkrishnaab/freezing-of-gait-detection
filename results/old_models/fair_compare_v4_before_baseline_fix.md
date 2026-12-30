# Same false-alarm budget for every model (loso_v4, norm=calib)

Mean over 8 unseen patients. 'Chance' = same alarms at random times.

| Budget (false alarms / 10 min) | Model | Actual | Freezes detected | (chance) | Warned before | (chance) | Walking time in alarm |
|---|---|---|---|---|---|---|---|
| 2 | freeze_index | 1.7 | 35% | 17% | 9% | 10% | 0.3% |
| 2 | tcn | 1.7 | 44% | 17% | 21% | 12% | 0.5% |
| 2 | wavetcn | 1.7 | 44% | 19% | 16% | 12% | 0.3% |
| 5 | freeze_index | 4.4 | 47% | 25% | 22% | 16% | 0.8% |
| 5 | tcn | 4.5 | 56% | 24% | 29% | 17% | 1.4% |
| 5 | wavetcn | 4.3 | 54% | 25% | 25% | 16% | 0.9% |
| 10 | freeze_index | 9.3 | 61% | 35% | 35% | 23% | 2.1% |
| 10 | tcn | 9.4 | 67% | 32% | 43% | 24% | 3.3% |
| 10 | wavetcn | 9.2 | 66% | 34% | 41% | 23% | 2.4% |
| 15 | freeze_index | 14.5 | 66% | 42% | 42% | 29% | 4.1% |
| 15 | tcn | 14.3 | 76% | 43% | 53% | 31% | 6.4% |
| 15 | wavetcn | 14.3 | 72% | 40% | 48% | 28% | 4.1% |
| 20 | freeze_index | 19.5 | 74% | 49% | 51% | 35% | 7.3% |
| 20 | tcn | 19.1 | 83% | 50% | 65% | 38% | 10.7% |
| 20 | wavetcn | 19.2 | 78% | 46% | 55% | 33% | 5.7% |
| 30 | freeze_index | 22.0 | 84% | 58% | 60% | 44% | 14.6% |
| 30 | tcn | 29.3 | 94% | 61% | 79% | 49% | 17.2% |
| 30 | wavetcn | 29.3 | 81% | 55% | 65% | 40% | 9.4% |

## Patient by patient: does the difference hold?

| Budget | Comparison | Metric | Mean difference | Patients better / worse / same |
|---|---|---|---|---|
| 5 | tcn - freeze_index | detected | +8% | 5 / 3 / 0 |
| 5 | tcn - freeze_index | early | +7% | 4 / 3 / 1 |
| 5 | wavetcn - freeze_index | detected | +7% | 5 / 3 / 0 |
| 5 | wavetcn - freeze_index | early | +3% | 3 / 2 / 3 |
| 5 | wavetcn - tcn | detected | -1% | 2 / 3 / 3 |
| 5 | wavetcn - tcn | early | -4% | 2 / 5 / 1 |
| 10 | tcn - freeze_index | detected | +6% | 4 / 3 / 1 |
| 10 | tcn - freeze_index | early | +9% | 5 / 2 / 1 |
| 10 | wavetcn - freeze_index | detected | +5% | 4 / 4 / 0 |
| 10 | wavetcn - freeze_index | early | +6% | 4 / 1 / 3 |
| 10 | wavetcn - tcn | detected | -1% | 4 / 4 / 0 |
| 10 | wavetcn - tcn | early | -3% | 4 / 3 / 1 |
| 20 | tcn - freeze_index | detected | +9% | 4 / 3 / 1 |
| 20 | tcn - freeze_index | early | +14% | 5 / 2 / 1 |
| 20 | wavetcn - freeze_index | detected | +3% | 4 / 2 / 2 |
| 20 | wavetcn - freeze_index | early | +4% | 5 / 3 / 0 |
| 20 | wavetcn - tcn | detected | -5% | 3 / 3 / 2 |
| 20 | wavetcn - tcn | early | -10% | 2 / 6 / 0 |
