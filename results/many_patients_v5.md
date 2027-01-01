# Test 1: 100 new patients, one alarm threshold for everyone

## Everyone

79 patients with freezes. Averages are per patient.

| Budget (false alarms / 10 min) | Model | Actual | Detected | Warned before | Share of all freezes detected (chance) | Warned (chance) | Walking time in alarm |
|---|---|---|---|---|---|---|---|
| 2 | freeze_index | 2.0 | 15% | 6% | 19% (16%) | 8% (9%) | 0.9% |
| 2 | tcn | 1.7 | 23% | 10% | 28% (24%) | 14% (16%) | 0.8% |
| 5 | freeze_index | 4.7 | 31% | 17% | 34% (30%) | 19% (20%) | 2.1% |
| 5 | tcn | 4.7 | 40% | 23% | 45% (38%) | 26% (28%) | 2.4% |
| 10 | freeze_index | 9.5 | 45% | 29% | 50% (45%) | 32% (33%) | 4.3% |
| 10 | tcn | 9.8 | 57% | 38% | 63% (55%) | 42% (43%) | 5.7% |

| Budget | Comparison | Metric | Mean difference | 95% range | Patients better / worse / same |
|---|---|---|---|---|---|
| 2 | tcn vs freeze_index | detected | +8% | +4% to +12% | 40 / 16 / 23 |
| 2 | tcn vs freeze_index | early | +4% | +1% to +6% | 33 / 14 / 32 |
| 5 | tcn vs freeze_index | detected | +9% | +4% to +14% | 46 / 19 / 14 |
| 5 | tcn vs freeze_index | early | +6% | +2% to +10% | 38 / 18 / 23 |
| 10 | tcn vs freeze_index | detected | +12% | +7% to +16% | 53 / 11 / 15 |
| 10 | tcn vs freeze_index | early | +9% | +4% to +13% | 50 / 17 / 12 |

## Personalised (scored on recordings not used to adjust)

58 patients with freezes. Averages are per patient.

| Budget (false alarms / 10 min) | Model | Actual | Detected | Warned before | Share of all freezes detected (chance) | Warned (chance) | Walking time in alarm |
|---|---|---|---|---|---|---|---|
| 2 | freeze_index | 1.9 | 19% | 8% | 21% (18%) | 9% (10%) | 0.5% |
| 2 | freeze_index personalised | 2.0 | 18% | 6% | 20% (18%) | 8% (10%) | 0.5% |
| 2 | tcn | 1.7 | 25% | 11% | 25% (22%) | 12% (14%) | 0.8% |
| 2 | tcn personalised | 2.0 | 36% | 18% | 38% (32%) | 20% (21%) | 0.9% |
| 5 | freeze_index | 4.6 | 33% | 17% | 33% (30%) | 18% (19%) | 1.5% |
| 5 | freeze_index personalised | 4.6 | 32% | 16% | 34% (30%) | 19% (20%) | 1.5% |
| 5 | tcn | 4.8 | 40% | 21% | 40% (34%) | 22% (24%) | 2.1% |
| 5 | tcn personalised | 4.7 | 46% | 27% | 49% (41%) | 30% (30%) | 2.0% |
| 10 | freeze_index | 9.8 | 48% | 30% | 49% (44%) | 31% (32%) | 3.9% |
| 10 | freeze_index personalised | 9.7 | 48% | 29% | 48% (43%) | 30% (31%) | 3.3% |
| 10 | tcn | 9.6 | 57% | 36% | 58% (50%) | 37% (38%) | 5.1% |
| 10 | tcn personalised | 9.7 | 62% | 40% | 62% (51%) | 42% (40%) | 4.7% |

| Budget | Comparison | Metric | Mean difference | 95% range | Patients better / worse / same |
|---|---|---|---|---|---|
| 2 | tcn personalised vs tcn | detected | +10% | +3% to +18% | 30 / 13 / 15 |
| 2 | tcn personalised vs tcn | early | +8% | +3% to +13% | 28 / 12 / 18 |
| 2 | freeze_index personalised vs freeze_index | detected | -2% | -5% to +2% | 10 / 22 / 26 |
| 2 | freeze_index personalised vs freeze_index | early | -2% | -4% to +0% | 4 / 15 / 39 |
| 2 | tcn personalised vs freeze_index personalised | detected | +18% | +11% to +25% | 35 / 8 / 15 |
| 2 | tcn personalised vs freeze_index personalised | early | +12% | +8% to +17% | 33 / 6 / 19 |
| 5 | tcn personalised vs tcn | detected | +6% | -1% to +14% | 31 / 18 / 9 |
| 5 | tcn personalised vs tcn | early | +6% | -0% to +12% | 27 / 19 / 12 |
| 5 | freeze_index personalised vs freeze_index | detected | -1% | -6% to +4% | 8 / 34 / 16 |
| 5 | freeze_index personalised vs freeze_index | early | -1% | -4% to +3% | 6 / 22 / 30 |
| 5 | tcn personalised vs freeze_index personalised | detected | +14% | +7% to +22% | 37 / 16 / 5 |
| 5 | tcn personalised vs freeze_index personalised | early | +11% | +5% to +17% | 31 / 13 / 14 |
| 10 | tcn personalised vs tcn | detected | +5% | -2% to +12% | 25 / 17 / 16 |
| 10 | tcn personalised vs tcn | early | +4% | -2% to +10% | 26 / 17 / 15 |
| 10 | freeze_index personalised vs freeze_index | detected | -0% | -6% to +6% | 12 / 32 / 14 |
| 10 | freeze_index personalised vs freeze_index | early | -1% | -6% to +4% | 13 / 30 / 15 |
| 10 | tcn personalised vs freeze_index personalised | detected | +14% | +6% to +22% | 37 / 13 / 8 |
| 10 | tcn personalised vs freeze_index personalised | early | +12% | +5% to +18% | 38 / 15 / 5 |
