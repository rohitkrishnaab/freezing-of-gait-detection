"""Test 2: give the Freeze Index the same personal data as the networks (8 Daphnet patients).

    python scripts/fair_personal.py --data data/raw

No GPU needed. The networks' numbers come from results/combine_personalise_v4.json.
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))
from fair_compare import BUDGETS, ROOT, Patient, fi_score, raw_windows  # noqa: E402
from fogdetect.data import FOG, build_dataset, subjects_with_fog  # noqa: E402
from fogdetect.freeze_index import freeze_index_features  # noqa: E402


def features(X):
    """Freeze ratio and power for every channel: two arrays (windows, channels)."""
    r = [freeze_index_features(X, c) for c in range(X.shape[1])]
    return np.stack([a for a, _ in r], 1), np.stack([b for _, b in r], 1)


def best_setting(ratio, power, y_fog):
    """Channel and power threshold with the best F1 for freezing, trying every ratio threshold."""
    best = (-1.0, None)
    for c in range(ratio.shape[1]):
        f, p = ratio[:, c], power[:, c]
        for tp in np.quantile(p, np.linspace(0.0, 0.6, 13)):
            ok = p > tp
            for tf in np.quantile(f, np.linspace(0.3, 0.99, 50)):
                hit = ok & (f > tf)
                good = (hit & y_fog).sum()
                f1 = 2 * good / max(1, hit.sum() + y_fog.sum())
                if f1 > best[0]:
                    best = (f1, (c, float(tp)))
    return best[1]


def score(ratio, power, setting):
    c, tp = setting
    return np.where(power[:, c] > tp, ratio[:, c], -np.inf)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--nets", default=os.path.join(ROOT, "results", "combine_personalise_v4.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "fair_personal_v5"))
    a = ap.parse_args()
    segs, ws = build_dataset(a.data, norm="calib")
    raw = raw_windows(a.data, ws, "calib")
    old = {m: {s: {int(b): v for b, v in r.items()} for s, r in d.items()} for m, d in json.load(open(a.nets))["personalise"].items()}
    res, chosen = {"freeze_index": {}, "freeze_index personalised": {}}, {}
    subj = [s for s in subjects_with_fog(segs) if s in old["freeze_index"]]
    for s in subj:
        idx = np.flatnonzero(ws.subject == s); cut = len(idx) // 3; mine, rest = idx[:cut], idx[cut + 8:]
        pat = Patient(segs, ws.seg_id[rest], ws.end_idx[rest])
        res["freeze_index"][s] = pat.at_budgets(fi_score(raw, ws.subject != s, np.ones(len(ws.y), bool))[rest])
        assert abs(res["freeze_index"][s][10]["detected"] - old["freeze_index"][s][10]["detected"]) < 1e-9, "does not reproduce v4"
        R, P = features(raw.X[idx])
        chosen[s] = best_setting(R[:cut], P[:cut], raw.y[mine] == FOG)
        res["freeze_index personalised"][s] = pat.at_budgets(score(R, P, chosen[s])[cut + 8:])
        print("done", s, chosen[s], flush=True)
    for m in old:
        res.setdefault(m, old[m])
    json.dump({"results": res, "chosen": chosen}, open(a.out + ".json", "w"), indent=1)
    lines = ["# Test 2: everyone gets the patient's own data (8 Daphnet patients, scored on the last two-thirds)", "",
             "| Budget (false alarms / 10 min) | Model | Freezes detected | (chance) | Warned before | (chance) |", "|---|---|---|---|---|---|"]
    for b in BUDGETS:
        for m in res:
            g = lambda k: np.mean([res[m][s][b][k] for s in subj])  # noqa: E731
            lines.append(f"| {b} | {m} | {g('detected'):.0%} | {g('chance_detected'):.0%} | {g('early'):.0%} | {g('chance_early'):.0%} |")
    lines += ["", "| Budget | Comparison | Metric | Mean difference | Patients better / worse / same |", "|---|---|---|---|---|"]
    pairs = [("freeze_index personalised", "freeze_index")] + [(m, "freeze_index personalised") for m in old if m.endswith("personalised")]
    for b in (2, 5, 10):
        for x, y in pairs:
            for k in ("detected", "early"):
                d = np.array([res[x][s][b][k] - res[y][s][b][k] for s in subj])
                lines.append(f"| {b} | {x} vs {y} | {k} | {d.mean():+.0%} | {(d > 1e-9).sum()} / {(d < -1e-9).sum()} / {(abs(d) <= 1e-9).sum()} |")
    open(a.out + ".md", "w", encoding="utf-8").write("\n".join(lines) + "\n"); print("\n".join(lines))


if __name__ == "__main__":
    main()
