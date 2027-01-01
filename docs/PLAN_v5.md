# v5 plan, written before either test was run (30 December 2026)

Two weak points of v4: only 8 test patients, and the standard method was never adjusted to the patient.

## Test 1: about 100 new patients (Kaggle data, lower-back sensor)
- 5-fold test: patients are split into 5 groups. Each group is tested by networks that never saw those patients.
- TCN: average of 3 seeds, 15 epochs, settings unchanged from v4. One tenth of the training patients choose the checkpoint.
- Freeze Index: sensor direction and power threshold chosen on the training patients of each fold.
- **One alarm threshold for everyone**, not one per patient as in v4. This is closer to a real device.
- **Main result: freezes detected at 10 false alarms per 10 minutes, TCN minus Freeze Index**, with a 95% range from
  resampling patients. Second result: freezes warned about before onset.
- Budgets 2 and 5 are also reported.

### Personalising on new patients
- A patient's recordings are sorted by visit and test. The first third (at least) adjusts the model, the rest is the test.
- Only patients with at least 3 freezes in both parts are used.
- The network's last layers are retrained with the v4 settings.
- The Freeze Index gets the same chance: its direction and power threshold are re-chosen on the same first third.

## Test 2: fair personalising on the 8 Daphnet patients
- Freeze Index personalised with the first third of the session: best of the 9 sensor channels and best power threshold.
- Compared with the saved v4 results of the personalised networks. Nothing is retrained.

## Rules
- Report the result whichever method wins. No changing settings and rerunning after seeing the results.
- The networks saw Kaggle data during v4 pretraining work, but no v4 setting was chosen by its Kaggle score.
- Many Kaggle recordings are short lab tests made to provoke freezing, so rates cannot be compared with Daphnet directly.
