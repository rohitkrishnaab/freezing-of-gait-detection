"""Window-level and episode-level metrics for FoG detection and anticipation."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support

from .data import FS, FOG, PRE_FOG, WALK, fog_episodes


def window_metrics(y_true, y_pred) -> dict:
    labels = [WALK, PRE_FOG, FOG]
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=labels, zero_division=0)
    fog_t, fog_p = y_true == FOG, y_pred == FOG
    sens = (fog_t & fog_p).sum() / max(1, fog_t.sum())
    spec = (~fog_t & ~fog_p).sum() / max(1, (~fog_t).sum())
    return {
        "macro_f1": float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)),
        "per_class": {n: {"precision": float(p[i]), "recall": float(r[i]), "f1": float(f[i]), "support": int(s[i])}
                      for i, n in enumerate(["walk", "pre_fog", "fog"])},
        "fog_sensitivity": float(sens),
        "fog_specificity": float(spec),
        "fog_f1": float(f1_score(fog_t, fog_p, zero_division=0)),
        "confusion": confusion_matrix(y_true, y_pred, labels=labels).tolist(),
    }


def episode_metrics(segments, seg_id, end_idx, y_pred, horizon_sec=5.0, min_consecutive=2) -> dict:
    """Per freeze episode: was an alarm (Pre-FoG or FoG prediction) raised, and how early?

    An alarm is `min_consecutive` consecutive alarm windows (debouncing). The search starts
    `horizon_sec` before onset; anticipation = onset - first alarm (s; >0 = before the freeze).
    False alarms are alarm onsets during walking > horizon_sec away from any freeze.
    """
    alarm = (y_pred == PRE_FOG) | (y_pred == FOG)
    H = int(horizon_sec * FS)
    detected, anticip, n_eps, false_alarms, walk_sec = 0, [], 0, 0, 0.0
    for sid in np.unique(seg_id):
        m = seg_id == sid
        order = np.argsort(end_idx[m])
        e, a = end_idx[m][order], alarm[m][order]
        # debounced alarm stream
        run = np.zeros_like(a, dtype=int)
        for i in range(len(a)):
            run[i] = run[i - 1] + 1 if (a[i] and i > 0) else int(a[i])
        fire = run >= min_consecutive
        eps = fog_episodes(segments[sid])
        n_eps += len(eps)
        near = np.zeros(len(e), bool)
        for on, off in eps:
            near |= (e >= on - H) & (e < off + H)
            sel = (e >= on - H) & (e < off)
            if fire[sel].any():
                detected += 1
                first = e[sel][fire[sel]][0]
                anticip.append((on - first) / FS)
        onsets = fire & ~np.r_[False, fire[:-1]]
        false_alarms += int((onsets & ~near).sum())
        if len(e) > 1:
            stride = np.median(np.diff(e))
            walk_sec += (~near).sum() * stride / FS
    anticip = np.array(anticip)
    return {
        "episodes": int(n_eps),
        "episode_detection_rate": detected / max(1, n_eps),
        "predicted_before_onset_rate": float((anticip > 0).sum() / max(1, n_eps)),
        "mean_anticipation_sec": float(anticip.mean()) if len(anticip) else float("nan"),
        "median_anticipation_sec": float(np.median(anticip)) if len(anticip) else float("nan"),
        "false_alarms_per_10min_walk": float(false_alarms / max(1e-9, walk_sec) * 600),
    }
