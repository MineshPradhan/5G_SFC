"""Reference forecasters. All return z-scale predictions shaped (n, H, N, S)."""
import numpy as np
import torch
import torch.nn as nn

from utils.common import BINS_PER_DAY


def windows(idx, T, H):
    """idx = index of the last observed bin. Returns history and future indices."""
    idx = np.asarray(idx)[:, None]
    return idx + np.arange(-T + 1, 1), idx + np.arange(1, H + 1)


def persistence(d, idx, T, H):
    return np.repeat(d["z"][idx][:, None], H, 1)


def seasonal_naive(d, idx, T, H):
    return d["z"][windows(idx, T, H)[1] - 7 * BINS_PER_DAY]


def climatology(d, idx, T, H):
    return d["clim"][windows(idx, T, H)[1]]


class LinearAR:
    """Ridge on deviations from the usual level; optionally with the neighbour mean."""

    def __init__(self, neighbours=False, l2=10.0):
        self.neighbours, self.l2 = neighbours, l2

    def _x(self, d, idx, T, H):
        h, _ = windows(idx, T, H)
        a = d["z"] - d["clim"]
        feats = [a[h]]
        if self.neighbours:
            w = d["adj"] & ~np.eye(len(d["adj"]), dtype=bool)
            w = (w / w.sum(1, keepdims=True)).astype(np.float32)
            feats.append(np.einsum("nm,tms->tns", w, a)[h])
        return np.concatenate(feats, 1).transpose(0, 2, 3, 1)          # n N S F

    def fit(self, d, idx, T, H):
        x, f = self._x(d, idx, T, H), windows(idx, T, H)[1]
        y = (d["z"] - d["clim"])[f].transpose(0, 2, 3, 1)
        self.w = []
        for s in range(x.shape[2]):
            X, Y = x[:, :, s].reshape(-1, x.shape[-1]).astype(float), y[:, :, s].reshape(-1, H)
            self.w.append(np.linalg.solve(X.T @ X + self.l2 * np.eye(X.shape[1]), X.T @ Y))
        return self

    def __call__(self, d, idx, T, H):
        x = self._x(d, idx, T, H)
        out = np.stack([x[:, :, s] @ self.w[s] for s in range(len(self.w))], 2)
        return (out.transpose(0, 3, 1, 2) + climatology(d, idx, T, H)).astype(np.float32)


class GRUForecaster(nn.Module):
    """Per-cell GRU over the three slices: temporal and cross-slice, no spatial input."""

    def __init__(self, num_slices=3, input_window=12, output_window=6, hidden=48):
        super().__init__()
        self.T, self.H, self.S = input_window, output_window, num_slices
        self.gru = nn.GRU(2 * num_slices, hidden, batch_first=True)
        self.head = nn.Linear(hidden + output_window * num_slices, 2 * output_window * num_slices)
        nn.init.zeros_(self.head.weight)
        nn.init.zeros_(self.head.bias)

    def forward(self, hist, clim):
        B, T, N, S = hist.shape
        past, fut = clim[:, :T], clim[:, T:]
        x = torch.cat([hist - past, past], -1).transpose(1, 2).reshape(B * N, T, 2 * S)
        f = fut.transpose(1, 2).reshape(B * N, -1)
        h = self.gru(x)[1][0]
        o = self.head(torch.cat([h, f], -1)).reshape(B, N, 2, self.H, S).permute(2, 0, 3, 1, 4)
        return o[0] + fut, o[1].clamp(-7, 5)
