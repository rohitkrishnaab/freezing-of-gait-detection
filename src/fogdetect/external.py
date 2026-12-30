"""Larger freezing-of-gait data: Kaggle "Parkinson's Freezing of Gait Prediction" (tdcsfog, defog).

One lower-back accelerometer (AccV, AccML, AccAP), so only Daphnet's trunk sensor can be matched.
Expected layout (the competition's own):
    <root>/train/tdcsfog/*.csv   128 Hz, m/s^2      <root>/tdcsfog_metadata.csv
    <root>/train/defog/*.csv     100 Hz, g          <root>/defog_metadata.csv
Freeze = any of StartHesitation, Turn, Walking is 1. In defog, rows with Valid or Task = 0 are skipped.
"""
from __future__ import annotations

import csv
import glob
import os
from fractions import Fraction

import numpy as np
from scipy.signal import resample_poly

from .data import FS, Segment, add_prefog_labels

TRUNK = [6, 7, 8]                       # Daphnet: forward, vertical, lateral
SOURCES = {"tdcsfog": (128, 1000 / 9.81), "defog": (100, 1000.0)}   # rate, factor to milli-g


def offset_only(segments, sec=10.0, scale=250.0):
    """Same scaling for both datasets: remove the first `sec` seconds' average, divide by a constant.
    Many Kaggle recordings are too short for the 60 s calibration used elsewhere."""
    recs: dict = {}
    for s in segments:
        recs.setdefault((s.subject, s.run), []).append(s)
    for segs in recs.values():
        mu = np.concatenate([s.x for s in segs])[: int(sec * FS)].mean(0, keepdims=True)
        for s in segs:
            s.x = ((s.x - mu) / scale).astype(np.float32)


def _subjects(root, src):
    path = os.path.join(root, f"{src}_metadata.csv")
    with open(path, newline="") as f:
        return {r["Id"]: r["Subject"] for r in csv.DictReader(f)}


def load_kaggle(root: str, pre_fog_sec=3.0) -> list[Segment]:
    segs = []
    for src, (rate, to_mg) in SOURCES.items():
        files = sorted(glob.glob(os.path.join(root, "train", src, "*.csv")))
        if not files:
            continue
        subj = _subjects(root, src)
        frac = Fraction(FS, rate)
        for f in files:
            rid = os.path.splitext(os.path.basename(f))[0]
            with open(f, newline="") as fh:
                cols = next(csv.reader(fh))
            need = ["AccV", "AccML", "AccAP", "StartHesitation", "Turn", "Walking"]
            if not set(need) <= set(cols):
                raise ValueError(f"{f}: expected columns {need}, found {cols}")
            extra = [c for c in ("Valid", "Task") if c in cols]
            use = [cols.index(c) for c in need + extra]
            a = np.genfromtxt((ln.replace("True", "1").replace("true", "1").replace("False", "0").replace("false", "0")
                               for ln in open(f)), delimiter=",", skip_header=1, usecols=use, dtype=np.float32)
            a = np.atleast_2d(a)
            acc = a[:, [2, 0, 1]] * to_mg                       # forward (AP), vertical, lateral (ML)
            if acc[:, 1].mean() < 0:                            # Daphnet reads about +1 g upright
                acc[:, 1] *= -1
            fog = (a[:, 3:6] > 0).any(1)
            ok = (a[:, 6:] > 0).all(1) if extra else np.ones(len(a), bool)
            x = resample_poly(acc, frac.numerator, frac.denominator, axis=0, padtype="line").astype(np.float32)
            src_i = np.minimum(np.round(np.arange(len(x)) * rate / FS).astype(int), len(a) - 1)
            fog, ok = fog[src_i], ok[src_i]
            edges = np.flatnonzero(np.diff(np.r_[0, ok.astype(np.int8), 0]))
            for lo, hi in zip(edges[::2], edges[1::2]):
                if hi - lo >= 4 * FS:
                    segs.append(add_prefog_labels(
                        Segment(f"K_{subj.get(rid, rid)}", rid, x[lo:hi].copy(), np.where(fog[lo:hi], 2, 1)), pre_fog_sec))
    if not segs:
        raise FileNotFoundError(f"No Kaggle recordings found under {root}")
    return segs
