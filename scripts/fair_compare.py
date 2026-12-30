"""Compare detectors at the SAME false-alarm rate, on patients none of them was trained on.

    python scripts/fair_compare.py --res results/loso_v4

The original table compares models that each raise a different number of false alarms, so a
"better" detection rate may only mean "alarms more often". Here every model gets the same budget.

How it works, per test patient:
  * score: networks = P(Pre-FoG) + P(FoG); Freeze Index = FI where power passes the threshold
    fitted on the training patients.
  * alarm = two consecutive windows with score >= threshold (same rule as metrics.py).
  * the threshold is lowered from strict to loose and stops the first time the budget is exceeded.
    This matters: false alarms are counted as alarm ONSETS, so a detector that never stops
    alarming has one onset and would look perfect. We also report time spent in alarm.
  * chance level: the same alarm stream, shifted in time by random amounts. It has the same
    number and length of alarms but no knowledge of when freezes happen.

The threshold is matched on each test patient, so this describes how well the scores separate
freezes from walking. It is not a deployable setting; it tells us which score is best.
"""
import argparse
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from fogdetect import freeze_index as fi  # noqa: E402
from fogdetect.data import FOG, FS, build_dataset, fog_episodes, subjects_with_fog  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BUDGETS = [2, 5, 10, 15, 20, 30]
H = 5 * FS


class Patient:
    """Everything about one test patient that does not depend on the detector."""

    def __init__(self, segs, seg_id, end_idx):
        self.parts, self.walk_sec, self.n_eps = [], 0.0, 0
        for sid in np.unique(seg_id):
            idx = np.flatnonzero(seg_id == sid)
            idx = idx[np.argsort(end_idx[idx])]
            e = end_idx[idx]
            eps = [(on, off) for on, off in fog_episodes(segs[sid]) if off > e[0]]
            near = np.zeros(len(e), bool)
            for on, off in eps:
                near |= (e >= on - H) & (e < off + H)
            self.parts.append((idx, e, eps, near))
            self.n_eps += len(eps)
            if len(e) > 1:
                self.walk_sec += (~near).sum() * np.median(np.diff(e)) / FS

    def evaluate(self, alarm, shift_rng=None):
        det = early = fa = 0
        lead, walk_alarm, walk_n = [], 0, 0
        for idx, e, eps, near in self.parts:
            a = alarm[idx]
            fire = a & np.r_[False, a[:-1]]
            if shift_rng is not None and len(fire) > 1:
                fire = np.roll(fire, shift_rng.integers(1, len(fire)))
            for on, off in eps:
                sel = (e >= on - H) & (e < off)
                if fire[sel].any():
                    det += 1
                    t = (on - e[sel][fire[sel]][0]) / FS
                    lead.append(t)
                    early += t > 0
            fa += int((fire & ~np.r_[False, fire[:-1]] & ~near).sum())
            walk_alarm += int((fire & ~near).sum()); walk_n += int((~near).sum())
        return {"detected": det / max(1, self.n_eps), "early": early / max(1, self.n_eps),
                "fa": fa / max(1e-9, self.walk_sec) * 600, "walk_alarm_time": walk_alarm / max(1, walk_n)}

    def at_budgets(self, score, budgets=BUDGETS, n_shift=100):
        """Loosest threshold reachable without ever exceeding each budget."""
        finite = score[np.isfinite(score)]
        ths = np.unique(np.quantile(finite, np.linspace(0, 1, 400)))[::-1]
        rows = [(t, self.evaluate(score >= t)) for t in ths]
        out = {}
        for b in budgets:
            best = (np.inf, self.evaluate(np.zeros(len(score), bool)))
            for t, r in rows:
                if r["fa"] > b:
                    break
                best = (t, r)
            t, r = best
            rng = np.random.default_rng(0)
            sh = [self.evaluate(score >= t, rng) for _ in range(n_shift)]
            out[b] = dict(r, threshold=float(t), chance_detected=float(np.mean([s["detected"] for s in sh])),
                          chance_early=float(np.mean([s["early"] for s in sh])))
        return out


def raw_windows(data, ws, norm):
    """The same windows in the sensor's own units. The Freeze Index has a power threshold, so rescaling
    each recording makes that threshold mean something different for every patient and weakens it."""
    _, raw = build_dataset(data, norm="global", drop_calib=norm == "calib")
    assert np.array_equal(raw.end_idx, ws.end_idx) and np.array_equal(raw.seg_id, ws.seg_id)
    return raw


def fi_score(ws, tr, te):
    _, t_pow = fi.fit_thresholds(ws.X[tr], ws.y[tr] == FOG)
    f, p = fi.freeze_index_features(ws.X[te])
    return np.where(p > t_pow, f, -np.inf)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", default=os.path.join(ROOT, "results", "loso_v4"))
    ap.add_argument("--data", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--norm", default="calib")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    segs, ws = build_dataset(a.data, norm=a.norm)
    raw = raw_windows(a.data, ws, a.norm)
    subj = subjects_with_fog(segs)
    models = sorted({os.path.basename(p).split("_S")[0] for p in glob.glob(os.path.join(a.res, "*_pred.npz"))})
    subj = [s for s in subj if all(os.path.exists(os.path.join(a.res, f"{m}_{s}_pred.npz")) for m in models)]
    res = {}
    for s in subj:
        te = ws.subject == s
        pat = Patient(segs, ws.seg_id[te], ws.end_idx[te])
        res.setdefault("freeze_index", {})[s] = pat.at_budgets(fi_score(raw, ~te, te))
        for m in models:
            d = np.load(os.path.join(a.res, f"{m}_{s}_pred.npz"))
            assert np.array_equal(d["end_idx"], ws.end_idx[te]) and np.array_equal(d["y"], ws.y[te]), "window mismatch"
            res.setdefault(m, {})[s] = pat.at_budgets(d["probs"][:, 1] + d["probs"][:, 2])
        print("done", s, flush=True)
    out = a.out or os.path.join(a.res, "fair_compare")
    json.dump(res, open(out + ".json", "w"), indent=1)

    lines = [f"# Same false-alarm budget for every model ({os.path.basename(a.res)}, norm={a.norm})", "",
             f"Mean over {len(subj)} unseen patients. 'Chance' = same alarms at random times.", "",
             "| Budget (false alarms / 10 min) | Model | Actual | Freezes detected | (chance) | Warned before | (chance) | Walking time in alarm |",
             "|---|---|---|---|---|---|---|---|"]
    for b in BUDGETS:
        for m in res:
            g = lambda k: np.mean([res[m][s][b][k] for s in subj])  # noqa: E731
            lines.append(f"| {b} | {m} | {g('fa'):.1f} | {g('detected'):.0%} | {g('chance_detected'):.0%} | {g('early'):.0%} | "
                         f"{g('chance_early'):.0%} | {g('walk_alarm_time'):.1%} |")
    lines += ["", "## Patient by patient: does the difference hold?", "",
              "| Budget | Comparison | Metric | Mean difference | Patients better / worse / same |", "|---|---|---|---|---|"]
    ms = [m for m in res if m != "freeze_index"]
    pairs = [(m, "freeze_index") for m in ms] + ([("wavetcn", "tcn")] if {"wavetcn", "tcn"} <= set(ms) else [])
    for b in (5, 10, 20):
        for x, y in pairs:
            for k in ("detected", "early"):
                d = np.array([res[x][s][b][k] - res[y][s][b][k] for s in subj])
                lines.append(f"| {b} | {x} - {y} | {k} | {d.mean():+.0%} | {(d > 1e-9).sum()} / {(d < -1e-9).sum()} / {(abs(d) <= 1e-9).sum()} |")
    open(out + ".md", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
