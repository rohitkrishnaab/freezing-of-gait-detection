# Test 2: everyone gets the patient's own data (8 Daphnet patients, scored on the last two-thirds)

| Budget (false alarms / 10 min) | Model | Freezes detected | (chance) | Warned before | (chance) |
|---|---|---|---|---|---|
| 2 | freeze_index | 19% | 9% | 6% | 5% |
| 2 | freeze_index personalised | 28% | 12% | 7% | 6% |
| 2 | tcn | 44% | 16% | 22% | 10% |
| 2 | tcn personalised | 46% | 17% | 20% | 11% |
| 2 | wavetcn | 46% | 18% | 20% | 12% |
| 2 | wavetcn personalised | 55% | 21% | 24% | 14% |
| 5 | freeze_index | 43% | 22% | 14% | 12% |
| 5 | freeze_index personalised | 49% | 23% | 15% | 14% |
| 5 | tcn | 56% | 23% | 32% | 17% |
| 5 | tcn personalised | 68% | 25% | 40% | 18% |
| 5 | wavetcn | 60% | 26% | 33% | 18% |
| 5 | wavetcn personalised | 69% | 28% | 43% | 20% |
| 10 | freeze_index | 69% | 37% | 28% | 25% |
| 10 | freeze_index personalised | 63% | 33% | 29% | 22% |
| 10 | tcn | 63% | 31% | 42% | 23% |
| 10 | tcn personalised | 73% | 31% | 51% | 24% |
| 10 | wavetcn | 70% | 35% | 46% | 25% |
| 10 | wavetcn personalised | 76% | 36% | 53% | 27% |
| 15 | freeze_index | 75% | 44% | 39% | 31% |
| 15 | freeze_index personalised | 75% | 41% | 44% | 29% |
| 15 | tcn | 69% | 36% | 55% | 27% |
| 15 | tcn personalised | 74% | 39% | 67% | 31% |
| 15 | wavetcn | 76% | 40% | 51% | 28% |
| 15 | wavetcn personalised | 85% | 41% | 64% | 31% |
| 20 | freeze_index | 90% | 51% | 54% | 38% |
| 20 | freeze_index personalised | 76% | 47% | 51% | 35% |
| 20 | tcn | 75% | 45% | 61% | 35% |
| 20 | tcn personalised | 76% | 45% | 69% | 37% |
| 20 | wavetcn | 78% | 45% | 57% | 33% |
| 20 | wavetcn personalised | 91% | 50% | 75% | 38% |
| 30 | freeze_index | 92% | 61% | 67% | 49% |
| 30 | freeze_index personalised | 86% | 60% | 67% | 47% |
| 30 | tcn | 93% | 59% | 79% | 47% |
| 30 | tcn personalised | 94% | 68% | 84% | 58% |
| 30 | wavetcn | 80% | 52% | 63% | 39% |
| 30 | wavetcn personalised | 92% | 61% | 80% | 49% |

| Budget | Comparison | Metric | Mean difference | Patients better / worse / same |
|---|---|---|---|---|
| 2 | freeze_index personalised vs freeze_index | detected | +9% | 4 / 1 / 3 |
| 2 | freeze_index personalised vs freeze_index | early | +0% | 2 / 2 / 4 |
| 2 | tcn personalised vs freeze_index personalised | detected | +19% | 5 / 2 / 1 |
| 2 | tcn personalised vs freeze_index personalised | early | +14% | 5 / 2 / 1 |
| 2 | wavetcn personalised vs freeze_index personalised | detected | +27% | 5 / 1 / 2 |
| 2 | wavetcn personalised vs freeze_index personalised | early | +17% | 5 / 1 / 2 |
| 5 | freeze_index personalised vs freeze_index | detected | +6% | 5 / 1 / 2 |
| 5 | freeze_index personalised vs freeze_index | early | +2% | 3 / 2 / 3 |
| 5 | tcn personalised vs freeze_index personalised | detected | +19% | 6 / 2 / 0 |
| 5 | tcn personalised vs freeze_index personalised | early | +24% | 7 / 1 / 0 |
| 5 | wavetcn personalised vs freeze_index personalised | detected | +20% | 6 / 2 / 0 |
| 5 | wavetcn personalised vs freeze_index personalised | early | +28% | 7 / 0 / 1 |
| 10 | freeze_index personalised vs freeze_index | detected | -6% | 3 / 4 / 1 |
| 10 | freeze_index personalised vs freeze_index | early | +1% | 3 / 3 / 2 |
| 10 | tcn personalised vs freeze_index personalised | detected | +10% | 5 / 3 / 0 |
| 10 | tcn personalised vs freeze_index personalised | early | +21% | 7 / 1 / 0 |
| 10 | wavetcn personalised vs freeze_index personalised | detected | +13% | 6 / 1 / 1 |
| 10 | wavetcn personalised vs freeze_index personalised | early | +24% | 7 / 0 / 1 |
