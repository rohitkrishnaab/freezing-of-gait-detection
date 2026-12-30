# Combining and personalising (8 unseen patients)

## Network + Freeze Index (whole session)

| Budget (false alarms / 10 min) | Model | Freezes detected | (chance) | Warned before | (chance) |
|---|---|---|---|---|---|
| 2 | freeze_index | 35% | 17% | 9% | 10% |
| 2 | tcn | 44% | 17% | 21% | 12% |
| 2 | tcn + freeze_index | 41% | 17% | 18% | 11% |
| 2 | wavetcn | 44% | 19% | 16% | 12% |
| 2 | wavetcn + freeze_index | 46% | 20% | 19% | 13% |
| 5 | freeze_index | 47% | 25% | 22% | 16% |
| 5 | tcn | 56% | 24% | 29% | 17% |
| 5 | tcn + freeze_index | 56% | 24% | 29% | 17% |
| 5 | wavetcn | 54% | 25% | 25% | 16% |
| 5 | wavetcn + freeze_index | 56% | 28% | 31% | 18% |
| 10 | freeze_index | 61% | 35% | 35% | 23% |
| 10 | tcn | 67% | 32% | 43% | 24% |
| 10 | tcn + freeze_index | 65% | 33% | 41% | 24% |
| 10 | wavetcn | 66% | 34% | 41% | 23% |
| 10 | wavetcn + freeze_index | 68% | 36% | 38% | 25% |
| 15 | freeze_index | 66% | 42% | 42% | 29% |
| 15 | tcn | 76% | 43% | 53% | 31% |
| 15 | tcn + freeze_index | 72% | 41% | 48% | 31% |
| 15 | wavetcn | 72% | 40% | 48% | 28% |
| 15 | wavetcn + freeze_index | 74% | 42% | 46% | 30% |
| 20 | freeze_index | 74% | 49% | 51% | 35% |
| 20 | tcn | 83% | 50% | 65% | 38% |
| 20 | tcn + freeze_index | 80% | 47% | 55% | 36% |
| 20 | wavetcn | 78% | 46% | 55% | 33% |
| 20 | wavetcn + freeze_index | 77% | 48% | 51% | 35% |
| 30 | freeze_index | 84% | 58% | 60% | 44% |
| 30 | tcn | 94% | 61% | 79% | 49% |
| 30 | tcn + freeze_index | 92% | 70% | 72% | 58% |
| 30 | wavetcn | 81% | 55% | 65% | 40% |
| 30 | wavetcn + freeze_index | 86% | 63% | 65% | 49% |

| Comparison at 10 false alarms / 10 min | Metric | Mean difference | Patients better / worse / same |
|---|---|---|---|
| tcn + freeze_index vs tcn | detected | -2% | 4 / 3 / 1 |
| tcn + freeze_index vs tcn | early | -2% | 4 / 3 / 1 |
| tcn + freeze_index vs freeze_index | detected | +4% | 5 / 3 / 0 |
| tcn + freeze_index vs freeze_index | early | +6% | 5 / 2 / 1 |
| wavetcn + freeze_index vs wavetcn | detected | +2% | 3 / 3 / 2 |
| wavetcn + freeze_index vs wavetcn | early | -3% | 3 / 5 / 0 |
| wavetcn + freeze_index vs freeze_index | detected | +7% | 6 / 2 / 0 |
| wavetcn + freeze_index vs freeze_index | early | +3% | 4 / 4 / 0 |

## Personalised with the first third of the session (scored on the rest)

| Budget (false alarms / 10 min) | Model | Freezes detected | (chance) | Warned before | (chance) |
|---|---|---|---|---|---|
| 2 | freeze_index | 33% | 16% | 12% | 9% |
| 2 | tcn | 44% | 16% | 22% | 10% |
| 2 | tcn personalised | 46% | 17% | 20% | 11% |
| 2 | wavetcn | 46% | 18% | 20% | 12% |
| 2 | wavetcn personalised | 55% | 21% | 24% | 14% |
| 5 | freeze_index | 45% | 24% | 25% | 16% |
| 5 | tcn | 56% | 23% | 32% | 17% |
| 5 | tcn personalised | 68% | 25% | 40% | 18% |
| 5 | wavetcn | 60% | 26% | 33% | 18% |
| 5 | wavetcn personalised | 69% | 28% | 43% | 20% |
| 10 | freeze_index | 57% | 32% | 34% | 22% |
| 10 | tcn | 63% | 31% | 42% | 23% |
| 10 | tcn personalised | 73% | 31% | 51% | 24% |
| 10 | wavetcn | 70% | 35% | 46% | 25% |
| 10 | wavetcn personalised | 76% | 36% | 53% | 27% |
| 15 | freeze_index | 63% | 36% | 42% | 27% |
| 15 | tcn | 69% | 36% | 55% | 27% |
| 15 | tcn personalised | 74% | 39% | 67% | 31% |
| 15 | wavetcn | 76% | 40% | 51% | 28% |
| 15 | wavetcn personalised | 85% | 41% | 64% | 31% |
| 20 | freeze_index | 68% | 42% | 53% | 31% |
| 20 | tcn | 75% | 45% | 61% | 35% |
| 20 | tcn personalised | 76% | 45% | 69% | 37% |
| 20 | wavetcn | 78% | 45% | 57% | 33% |
| 20 | wavetcn personalised | 91% | 50% | 75% | 38% |
| 30 | freeze_index | 81% | 53% | 61% | 40% |
| 30 | tcn | 93% | 59% | 79% | 47% |
| 30 | tcn personalised | 94% | 68% | 84% | 58% |
| 30 | wavetcn | 80% | 52% | 63% | 39% |
| 30 | wavetcn personalised | 92% | 61% | 80% | 49% |

| Comparison at 10 false alarms / 10 min | Metric | Mean difference | Patients better / worse / same |
|---|---|---|---|
| tcn personalised vs tcn | detected | +10% | 4 / 1 / 3 |
| tcn personalised vs tcn | early | +8% | 6 / 1 / 1 |
| tcn personalised vs freeze_index | detected | +16% | 6 / 2 / 0 |
| tcn personalised vs freeze_index | early | +16% | 6 / 2 / 0 |
| wavetcn personalised vs wavetcn | detected | +6% | 5 / 2 / 1 |
| wavetcn personalised vs wavetcn | early | +7% | 4 / 1 / 3 |
| wavetcn personalised vs freeze_index | detected | +19% | 6 / 0 / 2 |
| wavetcn personalised vs freeze_index | early | +19% | 6 / 0 / 2 |
