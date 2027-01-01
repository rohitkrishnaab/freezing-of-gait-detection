import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from fair_personal import best_setting, score  # noqa: E402
from many_patients import Group, personal_split  # noqa: E402
from fogdetect.data import FS, Segment, add_prefog_labels, make_windows  # noqa: E402


def test_best_setting_finds_the_informative_channel():
    rng = np.random.default_rng(0); y = rng.random(600) < .3
    ratio = rng.random((600, 3)); ratio[:, 2] += y
    assert best_setting(ratio, np.ones((600, 3)) + rng.random((600, 3)), y)[0] == 2
    assert np.isneginf(score(np.ones((1, 1)), np.zeros((1, 1)), (0, .5)))[0]


def test_personal_split_uses_whole_recordings_in_visit_order():
    rec = np.array(["b"] * 40 + ["a"] * 40 + ["c"] * 40)
    order = {"a": (0, 1, 1, ""), "b": (0, 2, 1, ""), "c": (0, 3, 1, "")}
    first = personal_split(rec, order, {"a": 3, "b": 2, "c": 2})
    assert set(rec[first]) == {"a"}
    assert personal_split(rec, order, {"a": 2, "b": 5, "c": 5}) is None


def _group():
    segs = []
    for p in ("P1", "P2"):
        lab = np.ones(FS * 300, int); lab[FS * 100:FS * 110] = 2; lab[FS * 200:FS * 210] = 2
        segs.append(add_prefog_labels(Segment(p, p, np.zeros((len(lab), 1), np.float32), lab), 3.0))
    ws = make_windows(segs, 4.0, .5)
    return ws, Group(segs, ws.seg_id, ws.end_idx, ws.subject)


def test_perfect_score_and_always_on_score():
    ws, g = _group()
    r = g.at_budgets((ws.y > 0).astype(float) + 1e-6 * np.arange(len(ws.y)) / len(ws.y))[2]
    assert r["all_detected"] == 1 and set(r["detected"].values()) == {1.0} and r["fa"] <= 2
    r = g.at_budgets(np.random.default_rng(0).random(len(ws.y)))
    assert r[2]["fa"] <= 2 and r[10]["fa"] <= 10
