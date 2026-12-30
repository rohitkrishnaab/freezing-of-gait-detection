"""Turning model probabilities into alarms: causal smoothing + thresholds tuned on validation patients.

The network outputs P(Walk), P(Pre-FoG), P(FoG) every 0.5 s. Taking the arg-max ignores two things
a cueing device cares about: single noisy windows (which cause false alarms) and the trade-off
between catching freezes and alarming during normal walking. This module

  1. smooths the probabilities causally (exponential moving average over past windows only),
  2. raises an alarm when P(Pre-FoG) + P(FoG) >= t_alarm, and labels FoG when P(FoG) >= t_fog,
  3. picks (smoothing, t_alarm, t_fog) on the VALIDATION patients only, maximising episode-level
     usefulness while keeping false alarms under a budget. Test patients are never used.
"""
from __future__ import annotations

import itertools

import numpy as np

from .data import FOG, PRE_FOG, WALK
from .metrics import episode_metrics, window_metrics


def smooth_probs(probs, seg_id, end_idx, alpha):
    """Causal EMA per recording segment: s_t = alpha * s_{t-1} + (1 - alpha) * p_t."""
    if alpha <= 0:
        return probs
    out = probs.copy()
    for sid in np.unique(seg_id):
        idx = np.flatnonzero(seg_id == sid)
        idx = idx[np.argsort(end_idx[idx])]
        s = probs[idx[0]].copy()
        for j, i in enumerate(idx):
            s = probs[i] if j == 0 else alpha * s + (1 - alpha) * probs[i]
            out[i] = s
    return out


def decide(probs, t_alarm, t_fog):
    fog = probs[:, FOG] >= t_fog
    alarm = (probs[:, PRE_FOG] + probs[:, FOG]) >= t_alarm
    return np.where(fog, FOG, np.where(alarm, PRE_FOG, WALK))


def apply_rule(probs, seg_id, end_idx, rule):
    return decide(smooth_probs(probs, seg_id, end_idx, rule["alpha"]), rule["t_alarm"], rule["t_fog"])


def fit_rule(probs, y, segments, seg_id, end_idx, fa_budget=8.0,
             alphas=(0.0, 0.4, 0.6, 0.75), t_alarms=None, t_fogs=None):
    """Grid-search the decision rule on validation data.

    Score = macro-F1 + FoG-F1 + 0.25 * (episodes detected) + 0.25 * (episodes flagged before onset),
    among settings whose false-alarm rate is within `fa_budget` per 10 min of walking.
    If no setting meets the budget, the one with the fewest false alarms is used.
    """
    t_alarms = t_alarms if t_alarms is not None else np.round(np.arange(0.30, 0.91, 0.05), 2)
    t_fogs = t_fogs if t_fogs is not None else np.round(np.arange(0.30, 0.91, 0.05), 2)
    best, fallback = None, None
    for a in alphas:
        ps = smooth_probs(probs, seg_id, end_idx, a)
        for ta, tf in itertools.product(t_alarms, t_fogs):
            if tf < ta - 1e-9:      # a FoG label must also count as an alarm
                continue
            yhat = decide(ps, ta, tf)
            ep = episode_metrics(segments, seg_id, end_idx, yhat)
            w = window_metrics(y, yhat)
            score = w["macro_f1"] + w["fog_f1"] + 0.25 * ep["episode_detection_rate"] + 0.25 * ep["predicted_before_onset_rate"]
            cand = {"alpha": float(a), "t_alarm": float(ta), "t_fog": float(tf), "val_score": float(score),
                    "val_fa": ep["false_alarms_per_10min_walk"], "val_ep_det": ep["episode_detection_rate"],
                    "val_macro_f1": w["macro_f1"]}
            if ep["false_alarms_per_10min_walk"] <= fa_budget and (best is None or score > best["val_score"]):
                best = cand
            if fallback is None or (cand["val_fa"], -score) < (fallback["val_fa"], -fallback["val_score"]):
                fallback = cand
    return best or fallback
