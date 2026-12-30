# Freezing of gait detection

Many people with Parkinson's disease suddenly find that their feet will not move, a symptom called
freezing of gait (FoG). It is a common cause of falls. This project uses body-worn accelerometers to detect a
freeze, and to warn of it before it starts, on patients the model has never seen.

![Freezes warned about before they start, per patient](results/figures/early_warning.png)

**Main finding.** At the same false-alarm budget, a network adjusted to the patient with the first
third of their session warned of **53%** of the remaining freezes before they started, against **28%** for the
standard Freeze Index. It was better for all 8 patients.

This is a research prototype. It is not a medical device.

## Results

Every number is the mean of 8 patients, each held out of training, with at most 10 false alarms
per 10 minutes of walking. "Warned before" means an alarm
in the 5 seconds before the freeze. "Chance" is the same alarms shifted to random times.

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
| Wavelet-TCN | 70% (35%) | 46% (25%) |
| Wavelet-TCN, personalised | **76%** (36%) | **53%** (27%) |

What did and did not work:
- **Personalising** gave the clearest gain in early warning.
- **Pretraining** on more patients helped a little: 4 patients improved, 1 got worse, 3 stayed the same.
- **The wavelet front end** gave no clear benefit over the plain TCN.
- **One lower-back sensor** did about as well as three. The two set-ups scale the signal differently, so this is not a clean comparison.

Full tables for every false-alarm budget are in [`results/`](results).

## Method

- **Data:** the Daphnet dataset has 10 patients, three accelerometers (ankle, thigh, lower back) at 64 Hz and 237 freezes. Two patients never freeze and are used only for training.
- **Input:** 4-second windows every 0.5 s, labelled walking, pre-freeze (3 s before onset) or freeze. Windows only look backwards in time.
- **Models:** the Freeze Index (ratio of 3-8 Hz to 0.5-3 Hz power), a temporal convolutional network (TCN), and a Wavelet-TCN with one TCN per frequency band and attention across bands. Networks are averages of 3 seeds.
- **No look-ahead:** signals are scaled using only the first 60 seconds of each recording, and those seconds are not scored.
- **Fair comparison:** detectors that alarm more often look better, so every model gets the same false-alarm budget.
- **Plan first:** the settings and main measures were written down in [`docs/PLAN.md`](docs/PLAN.md) before the final models were trained. One later correction, which helped the Freeze Index, is recorded there.

### An earlier claim this corrected
An earlier version of this project reported that the Wavelet-TCN warned earlier than the Freeze Index. It was also
raising more false alarms (26 against 16 per 10 minutes). At equal budgets the advantage disappeared. Those tables are
in [`results/old_models/`](results/old_models).

## Limits
- Eight test patients is few. Differences of a few percentage points may be chance.
- The alarm threshold is matched on each test patient. This compares the models fairly but is not a setting a real device could use.
- Personalising needs freezes labelled by a clinician. The Freeze Index was not personalised, so part of the gap may come from that.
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
python scripts/make_figure.py
```

For the extra patients, join the [Kaggle competition](https://www.kaggle.com/competitions/tlvmc-parkinsons-freezing-gait-prediction),
accept its rules, then run `python scripts/download_kaggle.py` (about 1.4 GB) and `python scripts/run_external.py`.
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

## Credits
By Rohit Krishnaa B, VIT Vellore. Made with AI assistance.

Reference: M. Bächlin et al., "Wearable Assistant for Parkinson's Disease Patients With the Freezing of Gait Symptom,"
*IEEE Transactions on Information Technology in Biomedicine*, 14(2):436-446, 2010.
