"""Daphnet Freezing-of-Gait data pipeline.

Raw file format (one row per sample, 64 Hz, space separated):
    time_ms, ankle_x, ankle_y, ankle_z, thigh_x, thigh_y, thigh_z, trunk_x, trunk_y, trunk_z, label
    label: 0 = not part of experiment, 1 = no freeze, 2 = freeze

This module
  * loads every recording (S01R01 ... S10R01),
  * drops label-0 samples and splits each recording into contiguous experiment segments,
  * adds a third class, PRE-FoG, for the `pre_fog_sec` seconds before every freeze onset,
  * cuts causal sliding windows labelled by the state at the window's last sample.
"""
from __future__ import annotations

import glob
import os
import re
from dataclasses import dataclass, field

import numpy as np

FS = 64  # Hz
CHANNELS = [
    "ankle_fwd", "ankle_vert", "ankle_lat",
    "thigh_fwd", "thigh_vert", "thigh_lat",
    "trunk_fwd", "trunk_vert", "trunk_lat",
]
CLASS_NAMES = ["Walk", "Pre-FoG", "FoG"]
WALK, PRE_FOG, FOG = 0, 1, 2


@dataclass
class Segment:
    subject: str
    run: str
    x: np.ndarray            # (T, 9) float32, mg
    raw_label: np.ndarray    # (T,) 1 = no freeze, 2 = freeze
    y: np.ndarray = field(default=None)  # (T,) 0 walk / 1 pre-FoG / 2 FoG


def load_recordings(raw_dir: str) -> list[Segment]:
    """Load all SxxRyy.txt files and split them into label!=0 segments."""
    files = sorted(glob.glob(os.path.join(raw_dir, "S*R*.txt")))
    if not files:
        raise FileNotFoundError(f"No Daphnet files (S01R01.txt ...) found in {raw_dir}")
    segments: list[Segment] = []
    for f in files:
        m = re.match(r"(S\d+)(R\d+)", os.path.basename(f))
        subject, run = m.group(1), m.group(2)
        arr = np.loadtxt(f, dtype=np.float32)
        lab = arr[:, 10].astype(np.int64)
        x = arr[:, 1:10]
        active = lab != 0
        # contiguous runs of active samples
        edges = np.flatnonzero(np.diff(np.r_[0, active.astype(np.int8), 0]))
        for start, stop in zip(edges[::2], edges[1::2]):
            if stop - start < FS * 2:
                continue
            segments.append(Segment(subject, run, x[start:stop].copy(), lab[start:stop].copy()))
    return segments


def add_prefog_labels(seg: Segment, pre_fog_sec: float) -> Segment:
    """3-class labels: FoG where annotated, Pre-FoG in the window before each onset."""
    is_fog = seg.raw_label == 2
    y = np.where(is_fog, FOG, WALK).astype(np.int64)
    onsets = np.flatnonzero(np.diff(np.r_[0, is_fog.astype(np.int8)]) == 1)
    n_pre = int(round(pre_fog_sec * FS))
    for on in onsets:
        lo = max(0, on - n_pre)
        zone = slice(lo, on)
        y[zone] = np.where(y[zone] == FOG, FOG, PRE_FOG)
    seg.y = y
    return seg


def fog_episodes(seg: Segment) -> list[tuple[int, int]]:
    """(onset, offset) sample indices of every freeze episode in a segment."""
    is_fog = (seg.raw_label == 2).astype(np.int8)
    d = np.diff(np.r_[0, is_fog, 0])
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


@dataclass
class WindowSet:
    X: np.ndarray          # (N, 9, W) float32
    y: np.ndarray          # (N,)
    subject: np.ndarray    # (N,) str
    seg_id: np.ndarray     # (N,) index into segment list
    end_idx: np.ndarray    # (N,) sample index (within segment) of the window's last sample


def make_windows(segments: list[Segment], win_sec: float, stride_sec: float) -> WindowSet:
    W, S = int(win_sec * FS), int(stride_sec * FS)
    Xs, ys, subs, sids, ends = [], [], [], [], []
    for i, seg in enumerate(segments):
        T = len(seg.x)
        if T < W:
            continue
        starts = np.arange(0, T - W + 1, S)
        idx = starts[:, None] + np.arange(W)[None, :]
        Xs.append(seg.x[idx].transpose(0, 2, 1))          # (n, 9, W)
        e = starts + W - 1
        ys.append(seg.y[e])
        subs.append(np.full(len(starts), seg.subject))
        sids.append(np.full(len(starts), i))
        ends.append(e)
    return WindowSet(
        np.concatenate(Xs).astype(np.float32), np.concatenate(ys), np.concatenate(subs),
        np.concatenate(sids), np.concatenate(ends),
    )


def subjects_with_fog(segments: list[Segment]) -> list[str]:
    return sorted({s.subject for s in segments if (s.raw_label == 2).any()})


def normalize_segments(segments: list[Segment]) -> None:
    """Per-recording calibration: z-score every channel of every segment with its own statistics.

    Removes sensor-placement / orientation offsets between patients (gravity shows up as a DC
    offset of ~1000 mg on whichever axis is vertical). In a deployed device the same statistics
    would come from a short calibration walk at the start of a session.
    """
    for s in segments:
        mu, sd = s.x.mean(0, keepdims=True), s.x.std(0, keepdims=True) + 1e-3
        s.x = ((s.x - mu) / sd).astype(np.float32)


def calibrate_first_seconds(segments: list[Segment], calib_sec: float) -> None:
    """Device-realistic calibration: scale each recording with its FIRST `calib_sec` seconds only.

    `normalize_segments` uses the mean and spread of the whole recording, so an early window is
    scaled with information from the future. A worn device cannot do that. Here the statistics are
    fixed after the calibration walk and never updated.
    """
    recs: dict = {}
    for s in segments:
        recs.setdefault((s.subject, s.run), []).append(s)
    for segs in recs.values():
        x = np.concatenate([s.x for s in segs])[: int(calib_sec * FS)]
        mu, sd = x.mean(0, keepdims=True), x.std(0, keepdims=True) + 1e-3
        for s in segs:
            s.x = ((s.x - mu) / sd).astype(np.float32)


def after_calibration(segments: list[Segment], ws: WindowSet, calib_sec: float) -> np.ndarray:
    """True for windows that start after the recording's calibration period."""
    offset, seen = np.zeros(len(segments), int), {}
    for i, s in enumerate(segments):
        k = (s.subject, s.run)
        offset[i] = seen.get(k, 0)
        seen[k] = offset[i] + len(s.x)
    start = offset[ws.seg_id] + ws.end_idx - ws.X.shape[2] + 1
    return start >= int(calib_sec * FS)


def subset(ws: WindowSet, keep: np.ndarray) -> WindowSet:
    return WindowSet(ws.X[keep], ws.y[keep], ws.subject[keep], ws.seg_id[keep], ws.end_idx[keep])


def build_dataset(raw_dir: str, win_sec=4.0, stride_sec=0.5, pre_fog_sec=3.0, norm="segment",
                  calib_sec=60.0, drop_calib=None):
    """norm: "segment" = whole-recording statistics (looks ahead, kept to reproduce old results),
    "calib" = first `calib_sec` seconds only, "global" = training-set statistics only.
    drop_calib removes windows inside the calibration period (default: only for "calib")."""
    segs = [add_prefog_labels(s, pre_fog_sec) for s in load_recordings(raw_dir)]
    if norm == "segment":
        normalize_segments(segs)
    elif norm == "calib":
        calibrate_first_seconds(segs, calib_sec)
    ws = make_windows(segs, win_sec, stride_sec)
    if drop_calib if drop_calib is not None else norm == "calib":
        ws = subset(ws, after_calibration(segs, ws, calib_sec))
    return segs, ws


def summary(segments: list[Segment]) -> str:
    lines = [f"{'subj':5s} {'minutes':>8s} {'FoG eps':>8s} {'FoG %':>6s}"]
    for subj in sorted({s.subject for s in segments}):
        ss = [s for s in segments if s.subject == subj]
        n = sum(len(s.x) for s in ss)
        nf = sum((s.raw_label == 2).sum() for s in ss)
        eps = sum(len(fog_episodes(s)) for s in ss)
        lines.append(f"{subj:5s} {n / FS / 60:8.1f} {eps:8d} {100 * nf / n:6.1f}")
    return "\n".join(lines)
