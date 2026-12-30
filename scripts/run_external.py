"""Step 4: does learning from many more patients help on the 8 Daphnet patients?

    python scripts/run_external.py --kaggle data/kaggle

Compares two TCNs that see only the lower-back sensor, each an average of 3 seeds:
    daphnet_only   trained on Daphnet as usual
    pretrained     first trained on the Kaggle patients, then on Daphnet with a lower learning rate
No Daphnet patient is in the Kaggle training, so test patients stay unseen.
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))
from combine_and_personalise import table, versus  # noqa: E402
from fair_compare import ROOT, Patient  # noqa: E402
from fogdetect.data import add_prefog_labels, after_calibration, load_recordings, make_windows, subjects_with_fog, subset  # noqa: E402
from fogdetect.external import TRUNK, load_kaggle, offset_only  # noqa: E402
from fogdetect.train import _train_one, pick_device, predict_ensemble  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kaggle", default=os.path.join(ROOT, "data", "kaggle"))
    ap.add_argument("--data", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "external_v4"))
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--pre-epochs", type=int, default=15)
    ap.add_argument("--folds", nargs="*", default=None)
    ap.add_argument("--device", default="auto")
    a = ap.parse_args()
    dev = pick_device(a.device)
    kw = {"n_channels": 3}
    common = dict(dev=dev, batch_size=256, weight_decay=1e-3, class_weight_power=0.75, model_kwargs=kw, verbose=True)

    ks = load_kaggle(a.kaggle); offset_only(ks)
    kw_ = make_windows(ks, 4.0, 0.5)
    people = np.unique(kw_.subject)
    held = np.isin(kw_.subject, np.random.default_rng(0).permutation(people)[: max(1, len(people) // 10)])
    print(f"Kaggle: {len(people)} patients, {len(kw_.y)} windows, class counts {np.bincount(kw_.y, minlength=3).tolist()}", flush=True)
    pre = [_train_one("tcn", kw_.X[~held], kw_.y[~held], kw_.X[held], kw_.y[held], epochs=a.pre_epochs, lr=2e-3,
                      patience=5, min_epochs=min(5, a.pre_epochs), seed=k, **common)[0].state_dict() for k in range(a.seeds)]
    del kw_

    segs = [add_prefog_labels(s, 3.0) for s in load_recordings(a.data)]
    for s in segs:
        s.x = s.x[:, TRUNK]
    offset_only(segs)
    ws = make_windows(segs, 4.0, 0.5)
    ws = subset(ws, after_calibration(segs, ws, 60.0))       # same windows as every other v4 table
    fog = subjects_with_fog(segs)
    res = {"daphnet_only": {}, "pretrained": {}}
    for s in a.folds or fog:
        i = fog.index(s)
        va = np.isin(ws.subject, [fog[(i + k) % len(fog)] for k in (1, 2)]); te = ws.subject == s; tr = ~(va | te)
        pat = Patient(segs, ws.seg_id[te], ws.end_idx[te])
        for name in res:
            nets = [_train_one("tcn", ws.X[tr], ws.y[tr], ws.X[va], ws.y[va], epochs=a.epochs, patience=12,
                               min_epochs=min(15, a.epochs), seed=k, lr=2e-3 if name == "daphnet_only" else 5e-4,
                               init_state=pre[k] if name == "pretrained" else None, **common)[0] for k in range(a.seeds)]
            p, _ = predict_ensemble(nets, ws.X[te], dev)
            res[name][s] = pat.at_budgets(p[:, 1] + p[:, 2])
            print(f"--> {name} {s}: detected at 10 FA {res[name][s][10]['detected']:.2f}", flush=True)
        json.dump(res, open(a.out + ".json", "w"), indent=1)
    subj = list(res["pretrained"])
    lines = [f"# More patients: lower-back sensor only ({len(subj)} unseen patients)", ""]
    lines += table(res, subj, "With and without the Kaggle patients") + versus(res, subj, [("pretrained", "daphnet_only")])
    open(a.out + ".md", "w", encoding="utf-8").write("\n".join(lines)); print("\n".join(lines))


if __name__ == "__main__":
    main()
