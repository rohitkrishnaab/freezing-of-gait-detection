import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from fogdetect.data import FS, Segment, add_prefog_labels, after_calibration, calibrate_first_seconds, make_windows, normalize_segments


def rec(seed=0):
    rng = np.random.default_rng(seed)
    mk = lambda n: add_prefog_labels(Segment("S01", "R01", rng.normal(size=(n, 9)).astype(np.float32), np.ones(n, int)), 3.0)
    return [mk(40 * FS), mk(60 * FS)]


def change_future(fn):
    """Does altering samples after 60 s change the scaled first 60 s?"""
    a, b = rec(), rec()
    b[1].x[30 * FS:] += 50
    fn(a); fn(b)
    return not np.allclose(a[1].x[:20 * FS], b[1].x[:20 * FS])


def test_calibration_does_not_look_ahead():
    assert not change_future(lambda s: calibrate_first_seconds(s, 60))


def test_whole_recording_scaling_does_look_ahead():
    assert change_future(normalize_segments)


def test_calibration_windows_are_dropped_across_segments():
    s = rec()
    ws = make_windows(s, 4.0, 0.5)
    keep = after_calibration(s, ws, 60)
    assert not keep[ws.seg_id == 0].any()
    first = ws.end_idx[(ws.seg_id == 1) & keep].min()
    assert first - 4 * FS + 1 == 20 * FS
