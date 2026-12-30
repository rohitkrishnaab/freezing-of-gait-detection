# More patients: lower-back sensor only (8 unseen patients)

## With and without the Kaggle patients

| Budget (false alarms / 10 min) | Model | Freezes detected | (chance) | Warned before | (chance) |
|---|---|---|---|---|---|
| 2 | daphnet_only | 48% | 19% | 19% | 12% |
| 2 | pretrained | 53% | 23% | 19% | 14% |
| 5 | daphnet_only | 59% | 26% | 30% | 18% |
| 5 | pretrained | 65% | 31% | 35% | 21% |
| 10 | daphnet_only | 73% | 38% | 44% | 26% |
| 10 | pretrained | 77% | 40% | 46% | 29% |
| 15 | daphnet_only | 80% | 46% | 50% | 33% |
| 15 | pretrained | 85% | 49% | 58% | 36% |
| 20 | daphnet_only | 85% | 51% | 54% | 38% |
| 20 | pretrained | 88% | 54% | 64% | 42% |
| 30 | daphnet_only | 92% | 61% | 72% | 48% |
| 30 | pretrained | 94% | 67% | 73% | 55% |

| Comparison at 10 false alarms / 10 min | Metric | Mean difference | Patients better / worse / same |
|---|---|---|---|
| pretrained vs daphnet_only | detected | +4% | 4 / 1 / 3 |
| pretrained vs daphnet_only | early | +3% | 4 / 2 / 2 |
