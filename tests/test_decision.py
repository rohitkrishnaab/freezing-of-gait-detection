"""The alarm smoothing must be causal and the decision rule must respect its thresholds."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np
from fogdetect.decision import decide, smooth_probs


def test_smoothing_is_causal():
    rng = np.random.default_rng(0)
    p = rng.dirichlet([1, 1, 1], size=50)
    seg, end = np.zeros(50, int), np.arange(50) * 32
    q = p.copy(); q[30:] = [0, 0, 1]
    a, b = smooth_probs(p, seg, end, 0.6), smooth_probs(q, seg, end, 0.6)
    assert np.allclose(a[:30], b[:30])


def test_decide_thresholds():
    p = np.array([[0.9, 0.05, 0.05], [0.4, 0.5, 0.1], [0.2, 0.2, 0.6]])
    assert decide(p, 0.5, 0.5).tolist() == [0, 1, 2]
    assert decide(p, 0.9, 0.9).tolist() == [0, 0, 0]
