# Freezing of gait detection

Many people with Parkinson's disease suddenly find that their feet will not move, a symptom called
freezing of gait (FoG). It is a common cause of falls. This project uses body-worn accelerometers to detect a
freeze, and to warn of it before it starts, on patients the model has never seen.

![Freezes detected in new patients, standard method against the network](results/figures/new_patients.png)

**Main finding.** On 100 patients the network had never seen (79 with freezes), it detected **57%** of freezes against
**45%** for the standard Freeze Index, at the same 10 false alarms per 10 minutes of walking. The 95% range of the gain is
7 to 16 points. It was better for 53 patients, worse for 11 and equal for 15.

This is a research prototype. It is not a medical device.

## Results

"Warned before" means an alarm in the 5 seconds before the freeze.

### 100 new patients (one lower-back sensor)

Patients were split into 5 groups, and each group was tested by networks that never saw it. One alarm threshold is shared
by everyone. The comparison was planned in [`docs/PLAN_v5.md`](docs/PLAN_v5.md) before it was run. Averages are per patient.

| False alarms per 10 min | Detected: Freeze Index | Detected: TCN | Warned before: Freeze Index | Warned before: TCN |
|---|---|---|---|---|
| 2 | 15% | **23%** | 6% | **10%** |
| 5 | 31% | **40%** | 17% | **23%** |
| 10 | 45% | **57%** | 29% | **38%** |

**Early warning is modest.** Some of these warnings are alarms that were already on. Counting only alarms that start in the last
5 seconds before an isolated freeze, the TCN warned of 19%, against 13% for random alarms with the same false-alarm rate.
For detection the same comparison is 63% of all freezes against 43%.

### Three warning levels

One alarm is either too quiet or too annoying, so the score is turned into three levels. Each limit is set on other patients
and then used on new ones.

| Level | False alarms allowed per 10 min | Actual | Detected: Freeze Index | Detected: TCN |
|---|---|---|---|---|
| Low | 5 | 4.9 | 31% | **39%** |
| Medium | 3 | 3.0 | 22% | **29%** |
| High | 1 | 1.0 | 7% | **19%** |

![Three warning levels during five minutes of walking](results/figures/warning_levels.png)

The figure shows a Daphnet patient for whom the model does better than average.

### 8 Daphnet patients (three sensors)

Each patient was held out of training, with at most 10 false alarms per 10 minutes. The threshold is matched on each patient.
"Chance" is the same alarms shifted to random times. Shifting raises their false-alarm rate, so these chance numbers are too high.

**Whole session**

| Model | Freezes detected (chance) | Warned before (chance) |
|---|---|---|
| Freeze Index (standard method) | 73% (39%) | 31% (25%) |
| TCN | 67% (32%) | 43% (24%) |
| Wavelet-TCN | 66% (34%) | 41% (23%) |
| TCN + Freeze Index | 76% (39%) | 39% (27%) |
| TCN, lower-back sensor only | 73% (38%) | 44% (26%) |
| TCN, lower-back sensor only, pretrained on 100 more patients | 77% (40%) | 46% (29%) |

**Personalised**: the last layers are retrained on the first third of the session. All rows here are scored on the rest.

| Model | Freezes detected (chance) | Warned before (chance) |
|---|---|---|
| Freeze Index | 69% (37%) | 28% (25%) |
| Freeze Index, personalised | 63% (33%) | 29% (22%) |
| Wavelet-TCN | 70% (35%) | 46% (25%) |
| Wavelet-TCN, personalised | **76%** (36%) | **53%** (27%) |

What did and did not work:
- **Personalising** gave the clearest gain here, and adjusting the Freeze Index to the patient as well did not close the gap. On the 100 new patients the gain from personalising was smaller (57% to 62% detected) and may be chance.
- **Pretraining** on more patients helped a little: 4 patients improved, 1 got worse, 3 stayed the same.
- **The wavelet front end** gave no clear benefit over the plain TCN.
- **One lower-back sensor** did about as well as three. The two set-ups scale the signal differently, so this is not a clean comparison.

Full tables for every false-alarm budget are in [`results/`](results).

## Method

- **Data:** the Daphnet dataset has 10 patients, three accelerometers (ankle, thigh, lower back) at 64 Hz and 237 freezes. Two patients never freeze and are used only for training.
- **Input:** 4-second windows every 0.5 s, labelled walking, pre-freeze (3 s before onset) or freeze. Windows only look backwards in time.
- **Models:** the Freeze Index (ratio of 3-8 Hz to 0.5-3 Hz power), a temporal convolutional network (TCN), and a Wavelet-TCN with one TCN per frequency band and attention across bands. Networks are averages of 3 seeds.
- **No look-ahead:** Daphnet signals are scaled using only the first 60 seconds of each recording, and those seconds are not scored. For the new patients, whose recordings can be short, only the average of the first 10 seconds is removed.
- **Fair comparison:** detectors that alarm more often look better, so every model gets the same false-alarm budget.
- **Plan first:** the settings and main measures were written down in [`docs/PLAN.md`](docs/PLAN.md) before the final models were trained. One later correction, which helped the Freeze Index, is recorded there.

### An earlier claim this corrected
An earlier version of this project reported that the Wavelet-TCN warned earlier than the Freeze Index. It was also
raising more false alarms (26 against 16 per 10 minutes). At equal budgets the advantage disappeared. Those tables are
in [`results/old_models/`](results/old_models).

## Limits
- It has only been compared with the Freeze Index and its own variants, not with the best published models.
- Even at 10 false alarms per 10 minutes, about 4 in 10 freezes are missed.
- Many of the new recordings are short tests made to provoke freezing, not daily life.
- The warning levels and the luck comparison were added after the main results were known.
- Eight Daphnet patients is few. With so few, the warning limits did not carry over to a new patient (2.6 false alarms instead of 1).
- In the Daphnet tables the alarm threshold is matched on each test patient. This compares the models fairly but is not a setting a real device could use.
- Personalising needs freezes labelled by a clinician.
- Earlier versions were judged on the same 8 patients, so this is not a completely fresh test.
- One patient (S08) was hard for every network.

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate            # Linux or macOS: source .venv/bin/activate
pip install torch                 # for an NVIDIA GPU, pick the command at pytorch.org
pip install -r requirements.txt
python -m pytest -q tests         # needs no data
```

Download the [Daphnet Freezing of Gait dataset](https://archive.ics.uci.edu/dataset/245/daphnet+freezing+of+gait)
and put `S01R01.txt` to `S10R01.txt` in `data/raw/`. Then:

```bash
python scripts/run_loso.py --no-calibrate      # train, leaving one patient out each time
python scripts/fair_compare.py --out results/fair_compare_v4
python scripts/combine_and_personalise.py
python scripts/fair_personal.py
python scripts/make_figure.py
```

For the 100 new patients, join the [Kaggle competition](https://www.kaggle.com/competitions/tlvmc-parkinsons-freezing-gait-prediction)
and accept its rules. Then:

```bash
python scripts/download_kaggle.py              # about 1.4 GB
python scripts/run_external.py                 # pretraining, tested on Daphnet
python scripts/many_patients.py                # test on the new patients, about 45 minutes on a laptop GPU
python scripts/warning_levels.py
```

Neither dataset is included here.

## Code

| Path | What it does |
|---|---|
| `src/fogdetect/data.py` | loading, labels, windows, first-60-seconds scaling |
| `src/fogdetect/models.py` | TCN and Wavelet-TCN |
| `src/fogdetect/freeze_index.py` | Freeze Index baseline |
| `src/fogdetect/train.py` | training and leave-one-patient-out folds |
| `src/fogdetect/external.py` | Kaggle data loader |
| `scripts/fair_compare.py` | comparison at equal false-alarm budgets |
| `scripts/combine_and_personalise.py` | combining and personalising |
| `scripts/run_external.py` | pretraining on more patients |
| `scripts/many_patients.py` | test on 100 new patients |
| `scripts/fair_personal.py` | personalising the Freeze Index too |
| `scripts/warning_levels.py` | warning levels and comparison with luck |

## Credits
By Rohit Krishnaa B, VIT Vellore. Made with AI assistance.

Reference: M. Bächlin et al., "Wearable Assistant for Parkinson's Disease Patients With the Freezing of Gait Symptom,"
*IEEE Transactions on Information Technology in Biomedicine*, 14(2):436-446, 2010.
