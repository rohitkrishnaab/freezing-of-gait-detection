"""Sanity checks: each test tone lands in the expected wavelet band; the layer is causal."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np
import torch
from fogdetect.models import WaveletDecomposition, WaveTCN, BaselineTCN

FS = 64


def band_energy(freq):
    t = np.arange(1024) / FS
    x = torch.tensor(np.sin(2 * np.pi * freq * t), dtype=torch.float32).view(1, 1, -1)
    b = WaveletDecomposition("db4", 4)(x)[0, :, 0, 256:]  # drop warm-up
    e = (b ** 2).mean(-1).numpy()
    return e / e.sum()


def test_band_routing():
    # bands ordered A4, D4, D3, D2, D1
    expected = {1.0: 0, 3.0: 1, 6.0: 2, 12.0: 3, 24.0: 4}
    for f, band in expected.items():
        e = band_energy(f)
        assert e.argmax() == band, (f, e.round(3))


def test_causality():
    torch.manual_seed(0)
    m = WaveTCN().eval()
    x = torch.randn(1, 9, 256)
    y = x.clone(); y[..., 200:] += 5.0       # perturb the future only
    d = WaveletDecomposition()
    assert torch.allclose(d(x)[..., :200], d(y)[..., :200], atol=1e-5)


def test_shapes():
    x = torch.randn(4, 9, 256)
    for m in (WaveTCN(), BaselineTCN()):
        logits, _ = m.eval()(x)
        assert logits.shape == (4, 3)


if __name__ == "__main__":
    for f in (1, 3, 6, 12, 24):
        print(f, "Hz ->", band_energy(f).round(3))
    test_band_routing(); test_causality(); test_shapes(); print("all tests passed")
