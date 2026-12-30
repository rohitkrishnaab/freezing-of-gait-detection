"""Step 3 (network + Freeze Index) and step 5 (a few minutes of the patient's own data).

    python scripts/combine_and_personalise.py --res results/loso_v4

Needs a finished run_loso.py --norm calib run. Settings are fixed in docs/PLAN.md; nothing is tuned here.

COMBINE   Each score is turned into "how rare is this during normal walking", measured on the
          validation patients only: p = share of their walking windows scoring at least this high.
          Combined score = average of -log(p) for the network and the Freeze Index.

PERSONAL  The first third of the test patient's session is used to retrain only the last layers
          (the head). Both the original and the personal model are scored on the remaining two
          thirds. This is a different test set from the main table, so compare within this table.
"""
import argparse
import copy
import glob
import json
import os
import sys

import numpy as np
import torch
import torch.nn as nn

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))
from fair_compare import BUDGETS, ROOT, Patient, fi_score, raw_windows  # noqa: E402
from fogdetect.data import WALK, build_dataset, subjects_with_fog  # noqa: E402
from fogdetect.models import build_model  # noqa: E402
from fogdetect.train import pick_device, set_seed  # noqa: E402

PERSONAL = dict(epochs=20, lr=3e-4, weight_decay=1e-2)


def rarity(score, walk_scores):
    ref = np.sort(walk_scores)
    n_ge = len(ref) - np.searchsorted(ref, score, side="left")
    return -np.log((1 + n_ge) / (len(ref) + 1))


@torch.no_grad()
def head_inputs(model, X, dev, bs=512):
    """Everything up to the last layers, so retraining the head is quick."""
    model.eval(); feats = []
    hook = model.head.register_forward_pre_hook(lambda _m, inp: feats.append(inp[0].detach()))
    for i in range(0, len(X), bs):
        model(torch.from_numpy(X[i:i + bs]).to(dev))
    hook.remove()
    return torch.cat(feats)


def personalise(head, F, y, dev, seed):
    set_seed(seed)
    head = copy.deepcopy(head).train()
    w = (len(y) / (3 * np.maximum(np.bincount(y, minlength=3), 1))) ** 0.75
    w[np.bincount(y, minlength=3) == 0] = 0
    crit = nn.CrossEntropyLoss(weight=torch.tensor(w, dtype=torch.float32, device=dev), label_smoothing=0.05)
    opt = torch.optim.AdamW(head.parameters(), lr=PERSONAL["lr"], weight_decay=PERSONAL["weight_decay"])
    yt = torch.from_numpy(y).to(dev)
    for _ in range(PERSONAL["epochs"]):
        for idx in torch.randperm(len(yt)).split(64):
            opt.zero_grad(); crit(head(F[idx.to(dev)]), yt[idx.to(dev)]).backward(); opt.step()
    return head.eval()


@torch.no_grad()
def alarm_score(head, F):
    p = torch.softmax(head(F).float(), 1).cpu().numpy()
    return p[:, 1] + p[:, 2]


def table(res, subj, title):
    out = [f"## {title}", "", "| Budget (false alarms / 10 min) | Model | Freezes detected | (chance) | Warned before | (chance) |",
           "|---|---|---|---|---|---|"]
    for b in BUDGETS:
        for m in res:
            g = lambda k: np.mean([res[m][s][b][k] for s in subj])  # noqa: E731
            out.append(f"| {b} | {m} | {g('detected'):.0%} | {g('chance_detected'):.0%} | {g('early'):.0%} | {g('chance_early'):.0%} |")
    return out + [""]


def versus(res, subj, pairs):
    out = ["| Comparison at 10 false alarms / 10 min | Metric | Mean difference | Patients better / worse / same |", "|---|---|---|---|"]
    for x, y in pairs:
        for k in ("detected", "early"):
            d = np.array([res[x][s][10][k] - res[y][s][10][k] for s in subj])
            out.append(f"| {x} vs {y} | {k} | {d.mean():+.0%} | {(d > 1e-9).sum()} / {(d < -1e-9).sum()} / {(abs(d) <= 1e-9).sum()} |")
    return out + [""]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", default=os.path.join(ROOT, "results", "loso_v4"))
    ap.add_argument("--data", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "combine_personalise_v4"))
    ap.add_argument("--device", default="auto")
    a = ap.parse_args()
    dev = pick_device(a.device)
    segs, ws = build_dataset(a.data, norm="calib")
    raw = raw_windows(a.data, ws, "calib")
    models = sorted({os.path.basename(p).split("_S")[0] for p in glob.glob(os.path.join(a.res, "*_pred.npz"))})
    subj = [s for s in subjects_with_fog(segs) if all(os.path.exists(os.path.join(a.res, f"{m}_{s}_pred.npz")) for m in models)]
    comb, pers = {}, {}
    for s in subj:
        te_idx = np.flatnonzero(ws.subject == s)
        te = ws.subject == s
        full = Patient(segs, ws.seg_id[te], ws.end_idx[te])
        cut = len(te_idx) // 3
        rest = te_idx[cut + 8:]                    # skip 4 s so no window overlaps the personal data
        rest_pat = Patient(segs, ws.seg_id[rest], ws.end_idx[rest])
        fi_all = fi_score(raw, ~te, np.ones(len(te), bool))
        comb.setdefault("freeze_index", {})[s] = full.at_budgets(fi_all[te])
        pers.setdefault("freeze_index", {})[s] = rest_pat.at_budgets(fi_all[rest])
        for m in models:
            r = json.load(open(os.path.join(a.res, f"{m}_{s}.json")))
            d = np.load(os.path.join(a.res, f"{m}_{s}_pred.npz"))
            va = np.isin(ws.subject, r["val_subjects"])
            assert np.array_equal(d["end_idx"], ws.end_idx[te]) and np.array_equal(d["val_end_idx"], ws.end_idx[va])
            walk = d["val_y"] == WALK
            net, net_va = d["probs"][:, 1] + d["probs"][:, 2], d["val_probs"][:, 1] + d["val_probs"][:, 2]
            both = (rarity(net, net_va[walk]) + rarity(fi_all[te], fi_all[va][walk])) / 2
            comb.setdefault(m, {})[s] = full.at_budgets(net)
            comb.setdefault(f"{m} + freeze_index", {})[s] = full.at_budgets(both)

            c = torch.load(os.path.join(a.res, f"{m}_{s}.pt"), map_location=dev, weights_only=False)
            X = ((ws.X[te_idx] - c["mu"]) / c["sd"]).astype(np.float32)
            before, after = [], []
            for k, sd in enumerate(c["state_dicts"]):
                net_k = build_model(c["model"], **c["model_kwargs"]).to(dev); net_k.load_state_dict(sd); net_k.eval()
                F = head_inputs(net_k, X, dev)
                before.append(alarm_score(net_k.head, F[cut + 8:]))
                head = personalise(net_k.head, F[:cut], ws.y[te_idx[:cut]], dev, seed=k)
                after.append(alarm_score(head, F[cut + 8:]))
            pers.setdefault(m, {})[s] = rest_pat.at_budgets(np.mean(before, 0))
            pers.setdefault(f"{m} personalised", {})[s] = rest_pat.at_budgets(np.mean(after, 0))
        print("done", s, flush=True)
    json.dump({"combine": comb, "personalise": pers}, open(a.out + ".json", "w"), indent=1)
    lines = [f"# Combining and personalising ({len(subj)} unseen patients)", ""]
    lines += table(comb, subj, "Network + Freeze Index (whole session)")
    lines += versus(comb, subj, [(f"{m} + freeze_index", o) for m in models for o in (m, "freeze_index")])
    lines += table(pers, subj, "Personalised with the first third of the session (scored on the rest)")
    lines += versus(pers, subj, [(f"{m} personalised", o) for m in models for o in (m, "freeze_index")])
    open(a.out + ".md", "w", encoding="utf-8").write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
