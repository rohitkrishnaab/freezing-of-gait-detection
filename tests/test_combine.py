import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from combine_and_personalise import rarity
from fair_compare import Patient
from fogdetect.data import FS, Segment


def patient():
    raw = np.ones(400 * FS, int); raw[200 * FS:210 * FS] = 2
    seg = Segment("S01", "R01", np.zeros((400 * FS, 9)), raw)
    end = np.arange(4 * FS - 1, 400 * FS, FS // 2)
    return Patient([seg], np.zeros(len(end), int), end), end


def test_rarity_keeps_order():
    r = rarity(np.array([0.1, 0.5, 0.9, -np.inf]), np.random.default_rng(0).random(1000))
    assert r[3] <= r[0] < r[1] < r[2]


def test_constant_alarm_is_not_rewarded():
    """An alarm that is always on has only one onset; the budget sweep must not call it good."""
    p, end = patient()
    always = p.evaluate(np.ones(len(end), bool))
    assert always["detected"] == 1 and always["walk_alarm_time"] > 0.95
    noise = np.random.default_rng(0).random(len(end))
    assert p.at_budgets(noise, [5], 1)[5]["walk_alarm_time"] < 0.2


def test_perfect_score_detects_without_false_alarms():
    p, end = patient()
    s = ((end >= 200 * FS) & (end < 210 * FS)).astype(float) + 1e-6 * np.arange(len(end))
    r = p.at_budgets(s, [5], 1)[5]
    assert r["detected"] == 1
