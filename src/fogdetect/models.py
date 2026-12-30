"""Models: causal wavelet decomposition layer, TCN, and the Wavelet-TCN fusion network.

WaveletDecomposition
    An undecimated (stationary / a-trous) discrete wavelet transform implemented as fixed
    dilated 1-D convolutions initialised from PyWavelets filter banks. With causal padding,
    every sub-band at time t only depends on samples <= t, so the network can run on a live
    sensor stream. At 64 Hz and 4 levels the bands are roughly
        D1 16-32 Hz | D2 8-16 Hz | D3 4-8 Hz | D4 2-4 Hz | A4 0-2 Hz
    which separates the 3-8 Hz "freeze band" (trembling / festination) from the 0.5-3 Hz
    "locomotion band" used by the classic Freeze Index (Baechlin et al., 2010).

WaveTCN
    One causal TCN branch per sub-band -> band-attention fusion (softmax weights over the
    5 bands, returned for interpretability) -> classifier (Walk / Pre-FoG / FoG).
"""
from __future__ import annotations

import pywt
import torch
import torch.nn as nn
import torch.nn.functional as F

BAND_NAMES_4 = ["A4 (0-2 Hz)", "D4 (2-4 Hz)", "D3 (4-8 Hz)", "D2 (8-16 Hz)", "D1 (16-32 Hz)"]


class WaveletDecomposition(nn.Module):
    def __init__(self, wavelet: str = "db4", levels: int = 4, learnable: bool = False):
        super().__init__()
        w = pywt.Wavelet(wavelet)
        # PyWavelets stores decomposition filters in reverse order for convolution;
        # flip them so conv1d (a cross-correlation) performs true convolution.
        lo = torch.tensor(w.dec_lo[::-1], dtype=torch.float32) / 2 ** 0.5
        hi = torch.tensor(w.dec_hi[::-1], dtype=torch.float32) / 2 ** 0.5
        self.levels = levels
        self.lo = nn.Parameter(lo, requires_grad=learnable)
        self.hi = nn.Parameter(hi, requires_grad=learnable)
        self.n_bands = levels + 1

    def _filt(self, x, h, dilation):
        # x: (B*C, 1, T) ; causal padding
        k = h.numel()
        x = F.pad(x, ((k - 1) * dilation, 0), mode="replicate")
        return F.conv1d(x, h.view(1, 1, -1), dilation=dilation)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """x: (B, C, T) -> (B, levels+1, C, T) ordered [A_L, D_L, ..., D_1]."""
        B, C, T = x.shape
        a = x.reshape(B * C, 1, T)
        details = []
        for j in range(self.levels):
            d = 2 ** j
            details.append(self._filt(a, self.hi, d))
            a = self._filt(a, self.lo, d)
        bands = [a] + details[::-1]
        return torch.stack([b.view(B, C, T) for b in bands], dim=1)


class CausalConv1d(nn.Conv1d):
    def __init__(self, cin, cout, k, dilation):
        super().__init__(cin, cout, k, dilation=dilation)
        self.left = (k - 1) * dilation

    def forward(self, x):
        return super().forward(F.pad(x, (self.left, 0)))


class TemporalBlock(nn.Module):
    def __init__(self, cin, cout, k, dilation, dropout):
        super().__init__()
        self.net = nn.Sequential(
            nn.utils.parametrizations.weight_norm(CausalConv1d(cin, cout, k, dilation)),
            nn.GELU(), nn.Dropout(dropout),
            nn.utils.parametrizations.weight_norm(CausalConv1d(cout, cout, k, dilation)),
            nn.GELU(), nn.Dropout(dropout),
        )
        self.down = nn.Conv1d(cin, cout, 1) if cin != cout else nn.Identity()

    def forward(self, x):
        return F.gelu(self.net(x) + self.down(x))


class TCN(nn.Module):
    """Stack of residual dilated causal conv blocks. Output (B, C_out, T)."""

    def __init__(self, cin, channels=(32, 32, 32, 32, 32), k=5, dropout=0.1):
        super().__init__()
        layers, c = [], cin
        for i, ch in enumerate(channels):
            layers.append(TemporalBlock(c, ch, k, 2 ** i, dropout))
            c = ch
        self.net = nn.Sequential(*layers)
        self.out_channels = c

    @staticmethod
    def receptive_field(n_blocks, k):
        return 1 + 2 * (k - 1) * (2 ** n_blocks - 1)

    def forward(self, x):
        return self.net(x)


def _pool(h):
    """Combine the causal last-step state with the window mean."""
    return torch.cat([h[:, :, -1], h.mean(-1)], dim=1)


class BaselineTCN(nn.Module):
    """TCN on raw (normalised) accelerometer channels - ablation without wavelets."""

    def __init__(self, n_channels=9, n_classes=3, width=64, n_blocks=5, k=5, dropout=0.1):
        super().__init__()
        self.tcn = TCN(n_channels, (width,) * n_blocks, k, dropout)
        self.head = nn.Sequential(nn.Linear(2 * width, 64), nn.GELU(), nn.Dropout(0.2), nn.Linear(64, n_classes))

    def forward(self, x):
        return self.head(_pool(self.tcn(x))), None


class WaveTCN(nn.Module):
    """Wavelet sub-band decomposition fused with per-band TCNs via band attention."""

    def __init__(self, n_channels=9, n_classes=3, wavelet="db4", levels=4, width=32,
                 n_blocks=5, k=5, dropout=0.1, learnable_wavelet=False, spectral_features=True):
        super().__init__()
        self.dwt = WaveletDecomposition(wavelet, levels, learnable_wavelet)
        self.spectral = spectral_features
        nb = self.dwt.n_bands
        # log-energy envelope is appended to each band so the branch sees amplitude directly
        cin = 2 * n_channels
        self.branches = nn.ModuleList([TCN(cin, (width,) * n_blocks, k, dropout) for _ in range(nb)])
        self.band_norm = nn.ModuleList([nn.BatchNorm1d(n_channels) for _ in range(nb)])
        d = 2 * width
        self.attn = nn.Sequential(nn.Linear(d, 32), nn.Tanh(), nn.Linear(32, 1))
        # Freeze-Index-aware features: log energy of every band x channel over the last 1 s and 2 s.
        # Differences of these logs are exactly per-sensor band ratios such as the Freeze Index
        # (log E_D3 - log E_D4), so the head can use the base paper's cue directly.
        n_spec = 2 * nb * n_channels if spectral_features else 0
        self.spec_norm = nn.BatchNorm1d(n_spec) if spectral_features else None
        self.head = nn.Sequential(nn.Linear(d + nb + n_spec, 64), nn.GELU(), nn.Dropout(0.2), nn.Linear(64, n_classes))
        self.n_bands = nb

    def forward(self, x):
        bands = self.dwt(x)                      # (B, nb, C, T)
        feats, energies = [], []
        for b in range(self.n_bands):
            xb = self.band_norm[b](bands[:, b])
            env = torch.log1p(F.avg_pool1d(F.pad(xb ** 2, (15, 0), mode="replicate"), 16, 1))
            h = self.branches[b](torch.cat([xb, env], 1))
            feats.append(_pool(h))
            energies.append(env[:, :, -64:].mean((1, 2)))
        feats = torch.stack(feats, 1)            # (B, nb, d)
        alpha = torch.softmax(self.attn(feats).squeeze(-1), dim=1)   # (B, nb)
        fused = (alpha.unsqueeze(-1) * feats).sum(1)
        energy = torch.stack(energies, 1)        # band-energy profile of the last second
        parts = [fused, energy]
        if self.spectral:
            e1 = torch.log(bands[..., -64:].float().pow(2).mean(-1) + 1e-4).flatten(1)    # (B, nb*C)
            e2 = torch.log(bands[..., -128:].float().pow(2).mean(-1) + 1e-4).flatten(1)
            parts.append(self.spec_norm(torch.cat([e1, e2], 1)))
        return self.head(torch.cat(parts, 1)), alpha


def build_model(name: str, **kw) -> nn.Module:
    name = name.lower()
    if name == "wavetcn":
        return WaveTCN(**kw)
    if name == "tcn":
        return BaselineTCN(**kw)
    raise ValueError(name)


def count_params(m):
    return sum(p.numel() for p in m.parameters() if p.requires_grad)
