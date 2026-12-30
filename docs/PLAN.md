# v4 plan, written before the models were trained (30 December 2026)

## Why
1. **Look-ahead.** Each recording was scaled with the average and spread of the whole recording, so
   early windows used information from the future. A worn device cannot do that.
2. **Unfair comparison.** Models were scored at different false-alarm rates (Freeze Index 16,
   Wavelet-TCN 26 per 10 minutes), so "warns earlier" could just mean "alarms more often".
   Re-scoring the old predictions at equal rates showed exactly that: see `results/old_models/`.

## Fixed in advance
- Scaling uses only the first 60 s of each recording, and those 60 s are not scored.
- Freeze Index, TCN and Wavelet-TCN. Networks are averages of 3 seeds, 40 epochs, one patient left out.
- **Main result: freezes detected at 10 false alarms per 10 minutes of walking**, averaged over 8 patients.
- Second result: freezes warned about before onset at the same rate, next to its chance level.

## The additions
- **Combine:** average the rarity (-log p, measured on the validation patients' walking) of the network and the Freeze Index.
- **Personalise:** retrain the last layers on the first third of the session (20 epochs, learning rate 3e-4), score on the rest.
- **More patients:** pretrain a lower-back-only TCN on the Kaggle freezing-of-gait data, then compare it with the same network without pretraining.

## Limits to state in any write-up
- The threshold is matched on each test patient, so the tables compare how well scores separate freezes from walking. They are not a ready-to-use alarm setting.
- The same 8 patients were already used to judge v1 to v3, so v4 is not a completely fresh test.
- With 8 patients, small differences are noise. Report how many patients improved, not only the average.
- Personalising needs labelled freezes from the patient, which a clinician would have to provide.

Report the outcome whichever model wins. Do not change settings and rerun on these 8 patients.

## Amendment, 30 December 2026, after the first v4 results

The first v4 tables gave the Freeze Index the rescaled signal. Its power threshold needs the sensor's
own units, so this made the old method look weaker than it is (61% instead of 73% detected at 10
false alarms). It now uses unscaled data. This change helps the baseline, not our models, and our
models were not changed or retrained. The first tables are kept in `results/old_models/`.
