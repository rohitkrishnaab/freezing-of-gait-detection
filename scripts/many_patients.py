"""Test 1: about 100 new patients, each tested by networks that never saw them (Kaggle data).

    python scripts/many_patients.py --kaggle data/kaggle

One alarm threshold is shared by all patients. See docs/PLAN_v5.md. Finished folds are saved and skipped on restart.
"""
import argparse
import csv
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))
from combine_and_personalise import alarm_score, head_inputs, personalise  # noqa: E402
from fair_compare import ROOT, Patient  # noqa: E402
from fair_personal import best_setting, features, score  # noqa: E402
from fogdetect.data import FOG, make_windows  # noqa: E402
from fogdetect.external import SOURCES, load_kaggle, offset_only  # noqa: E402
from fogdetect.train import _train_one, pick_device  # noqa: E402

BUDGETS = [2, 5, 10]


def recording_order(root):
    """Recording id -> (dataset, visit, test, medication), to sort each patient's recordings."""
    out = {}
    for n, src in enumerate(SOURCES):
        with open(os.path.join(root, f"{src}_metadata.csv"), newline="") as f:
            for r in csv.DictReader(f):
                out[r["Id"]] = (n, int(r["Visit"]), int(r.get("Test") or 0), r.get("Medication") or "")
    return out


def personal_split(rec_of_window, order, y_fog_eps):
    """Whole recordings, in order, until a third of the windows is reached. None if either part has < 3 freezes."""
    recs = sorted(set(rec_of_window), key=lambda r: (order.get(r, (9, 0, 0, "")), r))
    mine, n = [], 0
    for r in recs:
        if n >= len(rec_of_window) / 3:
            break
        mine.append(r); n += (rec_of_window == r).sum()
    first = np.isin(rec_of_window, mine)
    if sum(y_fog_eps.get(r, 0) for r in mine) < 3 or sum(v for r, v in y_fog_eps.items() if r not in mine) < 3:
        return None
    return first


class Group:
    """Many patients judged with one shared alarm threshold."""

    def __init__(self, segs, ws_seg, ws_end, subject):
        self.all = Patient(segs, ws_seg, ws_end)
        self.per = {}
        for s in np.unique(subject):
            i = np.flatnonzero(subject == s)
            p = Patient(segs, ws_seg[i], ws_end[i])
            self.per[s] = (i, p)

    def at_budgets(self, sc):
        fin = sc[np.isfinite(sc)]
        ths = np.unique(np.quantile(fin, np.r_[np.linspace(0, .9, 91), np.linspace(.9, 1, 401)]))[::-1]
        out, best, todo = {}, (np.inf, None), list(BUDGETS)
        for t in ths:                                          # strict to loose, stop at the first overshoot
            fa = self.all.evaluate(sc >= t)["fa"]
            while todo and fa > todo[0]:
                out[todo.pop(0)] = best[0]
            if not todo:
                break
            best = (t, fa)
        for b in todo:
            out[b] = best[0]
        res = {}
        for b in BUDGETS:
            al = sc >= out[b]
            tot = self.all.evaluate(al)
            rng = np.random.default_rng(0)
            ch = [self.all.evaluate(al, rng) for _ in range(20)]
            per = {s: p.evaluate(al[i]) for s, (i, p) in self.per.items() if p.n_eps}
            res[b] = dict(fa=tot["fa"], walk=tot["walk_alarm_time"], all_detected=tot["detected"], all_early=tot["early"],
                          chance_detected=float(np.mean([c["detected"] for c in ch])), chance_early=float(np.mean([c["early"] for c in ch])),
                          detected={s: r["detected"] for s, r in per.items()}, early={s: r["early"] for s, r in per.items()})
        return res


def spread(d, n=5000):
    """95% range of the mean when patients are resampled."""
    d = np.asarray(d); rng = np.random.default_rng(0)
    return np.quantile(d[rng.integers(0, len(d), (n, len(d)))].mean(1), [.025, .975])


def report(res, pairs, title):
    any_ = next(iter(res.values()))
    out = [f"## {title}", "", f"{len(any_[10]['detected'])} patients with freezes. Averages are per patient.", "",
           "| Budget (false alarms / 10 min) | Model | Actual | Detected | Warned before | Share of all freezes detected (chance) | Warned (chance) | Walking time in alarm |",
           "|---|---|---|---|---|---|---|---|"]
    for b in BUDGETS:
        for m, r in res.items():
            r = r[b]
            out.append(f"| {b} | {m} | {r['fa']:.1f} | {np.mean(list(r['detected'].values())):.0%} | {np.mean(list(r['early'].values())):.0%} | "
                       f"{r['all_detected']:.0%} ({r['chance_detected']:.0%}) | {r['all_early']:.0%} ({r['chance_early']:.0%}) | {r['walk']:.1%} |")
    out += ["", "| Budget | Comparison | Metric | Mean difference | 95% range | Patients better / worse / same |", "|---|---|---|---|---|---|"]
    for b in BUDGETS:
        for x, y in pairs:
            for k in ("detected", "early"):
                d = np.array([res[x][b][k][s] - res[y][b][k][s] for s in res[x][b][k]])
                lo, hi = spread(d)
                out.append(f"| {b} | {x} vs {y} | {k} | {d.mean():+.0%} | {lo:+.0%} to {hi:+.0%} | "
                           f"{(d > 1e-9).sum()} / {(d < -1e-9).sum()} / {(abs(d) <= 1e-9).sum()} |")
    return out + [""]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kaggle", default=os.path.join(ROOT, "data", "kaggle"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "many_patients_v5"))
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--device", default="auto")
    a = ap.parse_args()
    dev = pick_device(a.device)
    print("Loading the recordings (a few minutes)...", flush=True)
    segs = load_kaggle(a.kaggle)
    raw = make_windows(segs, 4.0, 0.5)
    ratio, power = features(raw.X)                             # Freeze Index uses the sensor's own units
    offset_only(segs)
    ws = make_windows(segs, 4.0, 0.5)
    assert np.array_equal(raw.end_idx, ws.end_idx) and np.array_equal(raw.seg_id, ws.seg_id)
    del raw
    is_fog, people = ws.y == FOG, np.unique(ws.subject)
    has = np.array([is_fog[ws.subject == s].any() for s in people])
    rng = np.random.default_rng(0)
    fold_of = {}
    for grp in (people[has], people[~has]):                    # spread patients with freezes evenly
        for i, s in enumerate(rng.permutation(grp)):
            fold_of[s] = i % a.folds
    fold = np.array([fold_of[s] for s in ws.subject])
    order, rec = recording_order(a.kaggle), np.array([segs[i].run for i in ws.seg_id])
    print(f"{len(people)} patients ({has.sum()} with freezes), {len(ws.y)} windows", flush=True)

    cols = ["freeze_index", "tcn", "fi_personal", "tcn_personal"]
    S = {c: np.full(len(ws.y), np.nan) for c in cols}
    os.makedirs(a.out, exist_ok=True)
    for f in range(a.folds):
        te = fold == f
        path = os.path.join(a.out, f"fold{f}.npz")
        if os.path.exists(path):
            d = np.load(path)
            if len(d["tcn"]) == te.sum():
                for c in cols:
                    S[c][te] = d[c]
                print(f"fold {f}: already done", flush=True); continue
        tr_people = np.unique(ws.subject[~te])
        val = np.isin(ws.subject, np.random.default_rng(100 + f).permutation(tr_people)[: max(1, len(tr_people) // 10)])
        tr = ~te & ~val
        setting = best_setting(ratio[~te], power[~te], is_fog[~te])
        S["freeze_index"][te] = score(ratio[te], power[te], setting)
        print(f"fold {f}: {len(np.unique(ws.subject[te]))} test patients, Freeze Index setting {setting}", flush=True)
        Xtr, ytr, Xva, yva = ws.X[tr], ws.y[tr], ws.X[val], ws.y[val]
        nets = [_train_one("tcn", Xtr, ytr, Xva, yva, dev=dev, epochs=a.epochs, batch_size=256, lr=2e-3, weight_decay=1e-3,
                           patience=5, min_epochs=min(5, a.epochs), seed=k, class_weight_power=0.75,
                           model_kwargs={"n_channels": 3}, verbose=True)[0] for k in range(a.seeds)]
        te_i = np.flatnonzero(te)
        feats = [head_inputs(n, ws.X[te_i], dev) for n in nets]
        S["tcn"][te_i] = np.mean([alarm_score(n.head, F) for n, F in zip(nets, feats)], 0)
        for s in np.unique(ws.subject[te]):
            loc = np.flatnonzero(ws.subject[te_i] == s); i = te_i[loc]
            eps = {}
            for sid in np.unique(ws.seg_id[i]):
                j = i[ws.seg_id[i] == sid]
                eps[segs[sid].run] = eps.get(segs[sid].run, 0) + Patient(segs, ws.seg_id[j], ws.end_idx[j]).n_eps
            first = personal_split(rec[i], order, eps)
            if first is None or not is_fog[i[first]].any():
                continue
            p = best_setting(ratio[i[first]], power[i[first]], is_fog[i[first]])
            S["fi_personal"][i[~first]] = score(ratio[i[~first]], power[i[~first]], p)
            out = []
            for k, (n, F) in enumerate(zip(nets, feats)):
                head = personalise(n.head, F[loc[first]], ws.y[i[first]], dev, seed=k)
                out.append(alarm_score(head, F[loc[~first]]))
            S["tcn_personal"][i[~first]] = np.mean(out, 0)
        np.savez_compressed(path, **{c: S[c][te] for c in cols})
        print(f"fold {f}: done", flush=True)

    g = Group(segs, ws.seg_id, ws.end_idx, ws.subject)
    main_ = {m: g.at_budgets(S[m]) for m in ("freeze_index", "tcn")}
    lines = [f"# Test 1: {len(people)} new patients, one alarm threshold for everyone", ""]
    lines += report(main_, [("tcn", "freeze_index")], "Everyone")
    keep = ~np.isnan(S["tcn_personal"])
    res = {"everyone": main_}
    if keep.any():
        g2 = Group(segs, ws.seg_id[keep], ws.end_idx[keep], ws.subject[keep])
        names = {"freeze_index": "freeze_index", "freeze_index personalised": "fi_personal", "tcn": "tcn", "tcn personalised": "tcn_personal"}
        pers = {m: g2.at_budgets(S[c][keep]) for m, c in names.items()}
        res["personalised"] = pers
        lines += report(pers, [("tcn personalised", "tcn"), ("freeze_index personalised", "freeze_index"),
                               ("tcn personalised", "freeze_index personalised")], "Personalised (scored on recordings not used to adjust)")
    code = {s: f"patient_{i + 1}" for i, s in enumerate(people)}          # no dataset codes in the saved results
    for part in res.values():
        for r in part.values():
            for v in r.values():
                for k in ("detected", "early"):
                    v[k] = {code[s]: x for s, x in v[k].items()}
    json.dump(res, open(a.out + ".json", "w"), indent=1, default=float)
    open(a.out + ".md", "w", encoding="utf-8").write("\n".join(lines)); print("\n".join(lines))


if __name__ == "__main__":
    main()
