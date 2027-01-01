"""Three warning levels and a fairer luck estimate, from the saved scores of many_patients.py.

    python scripts/warning_levels.py --kaggle data/kaggle

Levels: limits of 5, 3 and 1 false alarms per 10 minutes. Each limit is set on four groups of patients and used on
the fifth, so it is never set on the patients it is judged on.
Luck: the scores are shifted in time and then given the same false-alarm budget as the model.
Both were added after the results of many_patients.py were known.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))
from fair_compare import ROOT, Patient  # noqa: E402
from fogdetect.data import FOG, FS, make_windows  # noqa: E402

LEVELS = {"Low": 5, "Medium": 3, "High": 1}
GAP = 10 * FS


def limits(pat, score, budgets):
    """Loosest threshold for each budget, going from strict to loose and stopping at the first overshoot."""
    finite = score[np.isfinite(score)]
    todo, out, best = sorted(budgets), {}, np.inf
    for t in np.unique(np.quantile(finite, np.r_[np.linspace(.5, .9, 21), np.linspace(.9, 1, 401)]))[::-1]:
        fa = pat.evaluate(score >= t)["fa"]
        while todo and fa > todo[0]:
            out[todo.pop(0)] = best
        if not todo:
            break
        best = t
    out.update({b: best for b in todo})
    return out


def shifted(pat, score, rng):
    out = score.copy()
    for idx, *_ in pat.parts:
        if len(idx) > 1:
            out[idx] = np.roll(score[idx], rng.integers(1, len(idx)))
    return out


def fresh_warnings(pat, alarm):
    """Share of isolated freezes (10 s since the last one) where the alarm starts in the final 5 s."""
    n = hit = 0
    for idx, e, eps, _ in pat.parts:
        a = alarm[idx]; fire = a & np.r_[False, a[:-1]]; last = -GAP * 100
        for on, off in eps:
            if on - last >= GAP and on - 5 * FS >= e[0]:
                n += 1
                inside, before = (e >= on - 5 * FS) & (e < on), (e >= on - 6 * FS) & (e < on - 5 * FS)
                hit += bool(fire[inside].any() and not fire[before].any())
            last = off
    return hit / max(1, n)


def analyse(segs, ws, fold, scores, shifts=12):
    everyone = Patient(segs, ws.seg_id, ws.end_idx)
    people = []
    for s in np.unique(ws.subject):
        i = np.flatnonzero(ws.subject == s); p = Patient(segs, ws.seg_id[i], ws.end_idx[i])
        if p.n_eps:
            people.append((i, p))
    lines = ["# Three warning levels", "", f"{len(people)} patients with freezes, average per patient. Each limit was set on other patients.", "",
             "| Level | Limit (false alarms / 10 min) | Model | Actual | Detected | Warned before |", "|---|---|---|---|---|---|"]
    for name, b in LEVELS.items():
        for m, sc in scores.items():
            al = np.zeros(len(sc), bool)
            for f in np.unique(fold):
                o = fold != f
                al[~o] = sc[~o] >= limits(Patient(segs, ws.seg_id[o], ws.end_idx[o]), sc[o], [b])[b]
            r = [p.evaluate(al[i]) for i, p in people]
            lines.append(f"| {name} | {b} | {m} | {everyone.evaluate(al)['fa']:.1f} | {np.mean([x['detected'] for x in r]):.0%} | "
                         f"{np.mean([x['early'] for x in r]):.0%} |")
    lines += ["", "# Compared with luck at the same 10 false alarms per 10 minutes", "",
              "Share of all freezes. A fresh warning is an alarm that starts in the last 5 s before a freeze, at least 10 s after the last one.", "",
              "| Model | Detected (luck) | Warned before (luck) | Fresh warning (luck) |", "|---|---|---|---|"]
    for m, sc in scores.items():
        real, rng, luck = sc >= limits(everyone, sc, [10])[10], np.random.default_rng(1), []
        for _ in range(shifts):
            q = shifted(everyone, sc, rng); al = q >= limits(everyone, q, [10])[10]; r = everyone.evaluate(al)
            luck.append((r["detected"], r["early"], fresh_warnings(everyone, al)))
        r, L = everyone.evaluate(real), np.mean(luck, 0)
        lines.append(f"| {m} | {r['detected']:.0%} ({L[0]:.0%}) | {r['early']:.0%} ({L[1]:.0%}) | {fresh_warnings(everyone, real):.0%} ({L[2]:.0%}) |")
    return lines


def groups(ws, n=5):
    """The same split into groups as many_patients.py."""
    people = np.unique(ws.subject); has = np.array([(ws.y[ws.subject == s] == FOG).any() for s in people])
    rng, of = np.random.default_rng(0), {}
    for grp in (people[has], people[~has]):
        for i, s in enumerate(rng.permutation(grp)):
            of[s] = i % n
    return np.array([of[s] for s in ws.subject])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kaggle", default=os.path.join(ROOT, "data", "kaggle"))
    ap.add_argument("--scores", default=os.path.join(ROOT, "results", "many_patients_v5"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "warning_levels_v5.md"))
    ap.add_argument("--folds", type=int, default=5)
    a = ap.parse_args()
    from fogdetect.external import load_kaggle
    segs = load_kaggle(a.kaggle); ws = make_windows(segs, 4.0, 0.5); fold = groups(ws, a.folds)
    scores = {m: np.full(len(ws.y), np.nan) for m in ("freeze_index", "tcn")}
    for f in range(a.folds):
        d = np.load(os.path.join(a.scores, f"fold{f}.npz"))
        for m in scores:
            scores[m][fold == f] = d[m]
    lines = analyse(segs, ws, fold, scores)
    open(a.out, "w", encoding="utf-8").write("\n".join(lines) + "\n"); print("\n".join(lines))


if __name__ == "__main__":
    main()
