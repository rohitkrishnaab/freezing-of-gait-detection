"""Training / evaluation loop for one subject-independent fold."""
from __future__ import annotations

import json
import os
import time

import numpy as np
import torch
import torch.nn as nn

from . import freeze_index as fi
from .data import FOG, PRE_FOG, WindowSet
from .decision import apply_rule, fit_rule
from .metrics import episode_metrics, window_metrics
from .models import build_model, count_params


def pick_device(pref: str = "auto") -> torch.device:
    if pref != "auto":
        return torch.device(pref)
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def set_seed(seed: int):
    np.random.seed(seed); torch.manual_seed(seed)


def split(ws: WindowSet, test_subjects, val_subjects):
    te = np.isin(ws.subject, test_subjects)
    va = np.isin(ws.subject, val_subjects)
    tr = ~(te | va)
    return tr, va, te


class Standardizer:
    def fit(self, X):
        self.mu = X.mean((0, 2), keepdims=True)
        self.sd = X.std((0, 2), keepdims=True) + 1e-6
        return self

    def __call__(self, X):
        return ((X - self.mu) / self.sd).astype(np.float32)


def augment(x: torch.Tensor) -> torch.Tensor:
    """Per-sample amplitude scaling + sensor noise + small random sensor rotation-free jitter."""
    scale = 1 + 0.15 * torch.randn(x.shape[0], x.shape[1], 1, device=x.device)
    return x * scale + 0.03 * torch.randn_like(x)


@torch.no_grad()
def predict(model, X, device, bs=512):
    model.eval()
    probs, alphas = [], []
    for i in range(0, len(X), bs):
        xb = torch.from_numpy(X[i:i + bs]).to(device)
        logits, a = model(xb)
        probs.append(torch.softmax(logits, 1).cpu().numpy())
        if a is not None:
            alphas.append(a.cpu().numpy())
    return np.concatenate(probs), (np.concatenate(alphas) if alphas else None)


def _train_one(model_name, Xtr, ytr, Xva, yva, dev, epochs, batch_size, lr, weight_decay, patience,
               min_epochs, seed, class_weight_power, model_kwargs, verbose, init_state=None):
    """Train one network. Data stays on the GPU and mixed precision is used when CUDA is available."""
    set_seed(seed)
    model = build_model(model_name, **(model_kwargs or {})).to(dev)
    if init_state is not None:
        model.load_state_dict(init_state)
    counts = np.bincount(ytr, minlength=3).astype(float)
    w = (counts.sum() / (3 * np.maximum(counts, 1))) ** class_weight_power   # softened inverse-frequency
    crit = nn.CrossEntropyLoss(weight=torch.tensor(w, dtype=torch.float32, device=dev), label_smoothing=0.05)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
    nb = len(Xtr) // batch_size
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=epochs * nb, pct_start=0.15)
    amp = dev.type == "cuda"
    scaler = torch.amp.GradScaler("cuda", enabled=amp)
    Xg, yg = torch.from_numpy(Xtr).to(dev), torch.from_numpy(ytr).to(dev)
    gen = torch.Generator(device="cpu").manual_seed(seed)

    best, best_state, bad, history = -1.0, None, 0, []
    for ep in range(epochs):
        model.train(); t0 = time.time(); tot = 0.0
        perm = torch.randperm(len(Xg), generator=gen).to(dev)
        for b in range(nb):
            idx = perm[b * batch_size:(b + 1) * batch_size]
            xb, yb = augment(Xg[idx]), yg[idx]
            with torch.autocast(device_type=dev.type, dtype=torch.float16, enabled=amp):
                logits, _ = model(xb)
                loss = crit(logits.float(), yb)
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(opt); scaler.update(); sched.step()
            tot += loss.item() * len(xb)
        pva, _ = predict(model, Xva, dev)
        m = window_metrics(yva, pva.argmax(1))
        history.append({"epoch": ep + 1, "loss": tot / (nb * batch_size), "val_macro_f1": m["macro_f1"], "val_fog_f1": m["fog_f1"]})
        if verbose:
            print(f"  [seed {seed}] ep {ep + 1:2d} loss {tot / (nb * batch_size):.4f} val macroF1 {m['macro_f1']:.3f} "
                  f"fogF1 {m['fog_f1']:.3f} ({time.time() - t0:.1f}s)", flush=True)
        # checkpoints are only eligible once the learning rate has started to anneal
        if ep + 1 < min_epochs and ep + 1 < epochs:
            continue
        if m["macro_f1"] > best:
            best, bad = m["macro_f1"], 0
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
            if bad >= patience:
                break
    model.load_state_dict(best_state)
    return model, best, history


def predict_ensemble(models, X, dev):
    probs, alphas = [], []
    for mdl in models:
        p, a = predict(mdl, X, dev)
        probs.append(p)
        if a is not None:
            alphas.append(a)
    return np.mean(probs, 0), (np.mean(alphas, 0) if alphas else None)


def train_fold(ws: WindowSet, segments, test_subjects, val_subjects, model_name="wavetcn",
               epochs=40, batch_size=256, lr=2e-3, weight_decay=1e-3, patience=12, min_epochs=15, seed=0,
               device="auto", out_dir=None, verbose=True, model_kwargs=None, class_weight_power=0.75,
               norm_mode="segment", n_seeds=1, calibrate=False, fa_budget=8.0):
    """Train `n_seeds` networks (an ensemble), optionally calibrate the alarm rule on the validation
    patients, and evaluate on the test patient(s)."""
    dev = pick_device(device)
    tr, va, te = split(ws, test_subjects, val_subjects)
    norm = Standardizer().fit(ws.X[tr])
    Xtr, Xva, Xte = norm(ws.X[tr]), norm(ws.X[va]), norm(ws.X[te])
    ytr, yva, yte = ws.y[tr], ws.y[va], ws.y[te]

    models, bests, histories = [], [], []
    for k in range(n_seeds):
        mdl, b, h = _train_one(model_name, Xtr, ytr, Xva, yva, dev, epochs, batch_size, lr, weight_decay,
                               patience, min_epochs, seed + k, class_weight_power, model_kwargs, verbose)
        models.append(mdl); bests.append(b); histories.append(h)

    pva, _ = predict_ensemble(models, Xva, dev)
    pte, alpha = predict_ensemble(models, Xte, dev)
    raw_hat = pte.argmax(1)
    rule = None
    if calibrate:
        rule = fit_rule(pva, yva, segments, ws.seg_id[va], ws.end_idx[va], fa_budget=fa_budget)
        yhat = apply_rule(pte, ws.seg_id[te], ws.end_idx[te], rule)
        if verbose:
            print(f"  calibrated on {list(val_subjects)}: {rule}", flush=True)
    else:
        yhat = raw_hat
    res = {
        "model": model_name, "test_subjects": list(test_subjects), "val_subjects": list(val_subjects),
        "params": count_params(models[0]), "n_seeds": n_seeds, "best_val_macro_f1": float(np.mean(bests)),
        "history": histories[0], "decision_rule": rule,
        "window": window_metrics(yte, yhat),
        "episode": episode_metrics(segments, ws.seg_id[te], ws.end_idx[te], yhat),
        "raw_argmax": {"window": window_metrics(yte, raw_hat),
                       "episode": episode_metrics(segments, ws.seg_id[te], ws.end_idx[te], raw_hat)},
    }
    if alpha is not None:
        res["band_attention_by_class"] = {c: alpha[yte == i].mean(0).tolist() for i, c in enumerate(["walk", "pre_fog", "fog"]) if (yte == i).any()}
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        tag = f"{model_name}_{'-'.join(test_subjects)}"
        torch.save({"state_dicts": [m_.state_dict() for m_ in models], "model": model_name, "mu": norm.mu, "sd": norm.sd,
                    "model_kwargs": model_kwargs or {}, "norm": norm_mode, "decision_rule": rule},
                   os.path.join(out_dir, f"{tag}.pt"))
        np.savez_compressed(os.path.join(out_dir, f"{tag}_pred.npz"), probs=pte, y=yte, yhat=yhat,
                            val_probs=pva, val_y=yva, val_seg_id=ws.seg_id[va], val_end_idx=ws.end_idx[va],
                            seg_id=ws.seg_id[te], end_idx=ws.end_idx[te], alpha=alpha if alpha is not None else np.zeros(0))
        with open(os.path.join(out_dir, f"{tag}.json"), "w") as f:
            json.dump(res, f, indent=2)
    return res


def freeze_index_fold(ws: WindowSet, segments, test_subjects, val_subjects):
    tr, va, te = split(ws, test_subjects, val_subjects)
    trva = tr | va
    th = fi.fit_thresholds(ws.X[trva], ws.y[trva] == FOG)
    p = fi.predict(ws.X[te], th)
    yhat = np.where(p, FOG, 0)
    return {
        "model": "freeze_index", "test_subjects": list(test_subjects), "thresholds": th,
        "window": window_metrics(ws.y[te], yhat),
        "episode": episode_metrics(segments, ws.seg_id[te], ws.end_idx[te], yhat),
    }
