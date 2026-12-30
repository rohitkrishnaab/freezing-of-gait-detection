"""Classic Freeze-Index baseline (Baechlin et al., IEEE TITB 2010), implemented with SciPy.

FI = power(3-8 Hz "freeze band") / power(0.5-3 Hz "locomotion band") of the ankle
vertical acceleration. A window is flagged as FoG when FI and total power both exceed
thresholds, which are tuned on the training subjects. This is binary (FoG vs not FoG),
so it cannot anticipate freezes - it is the reference point the deep models must beat.
"""
from __future__ import annotations

import numpy as np
from scipy.signal import welch

from .data import FS

ANKLE_VERT = 1


def freeze_index_features(X: np.ndarray, channel: int = ANKLE_VERT):
    """X: (N, C, W) -> (freeze_index, total_power) arrays of shape (N,)."""
    sig = X[:, channel, :] - X[:, channel, :].mean(-1, keepdims=True)
    f, P = welch(sig, fs=FS, nperseg=min(256, sig.shape[-1]), axis=-1)
    loco = P[:, (f >= 0.5) & (f < 3)].sum(-1)
    frz = P[:, (f >= 3) & (f <= 8)].sum(-1)
    return frz / (loco + 1e-9), frz + loco


def fit_thresholds(X, y_fog, grid_fi=None, grid_pow=None):
    """Grid-search thresholds that maximise F1 of the FoG class on training data."""
    fi, pw = freeze_index_features(X)
    grid_fi = grid_fi if grid_fi is not None else np.quantile(fi, np.linspace(0.3, 0.99, 50))
    grid_pow = grid_pow if grid_pow is not None else np.quantile(pw, np.linspace(0.0, 0.6, 13))
    best = (-1, None)
    for tf in grid_fi:
        for tp in grid_pow:
            p = (fi > tf) & (pw > tp)
            tp_ = (p & y_fog).sum(); fp = (p & ~y_fog).sum(); fn = (~p & y_fog).sum()
            f1 = 2 * tp_ / max(1, 2 * tp_ + fp + fn)
            if f1 > best[0]:
                best = (f1, (float(tf), float(tp)))
    return best[1]


def predict(X, thresholds):
    fi, pw = freeze_index_features(X)
    return (fi > thresholds[0]) & (pw > thresholds[1])
