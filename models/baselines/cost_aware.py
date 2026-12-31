"""Cost-aware forecasting baseline: site-level quantile forecasts, quantile chosen by cost.

Instead of forecasting each cell's traffic and adding a margin k*sigma, this baseline
forecasts the site demand that the controller provisions for directly, at several
quantile levels (pinball loss), in the spirit of capacity forecasting with an
asymmetric, cost-aware loss. The rule then provisions for one quantile per slice; which
quantile, and the utilisation target u, are chosen by operating cost on the
controller-training period, exactly like k and u for the other rules.

Inputs per site and forecast origin: the last `input_window` bins of the three slices'
demand, the usual level (time of day, day type) of the history and forecast bins, and
the site. All values are divided by the site's mean demand on the forecaster-training
period, so one network serves the four sites.
"""
import numpy as np
import torch
import torch.nn as nn

from utils.common import BINS_PER_DAY, seed_everything

TAUS = (0.5, 0.7, 0.8, 0.9, 0.95, 0.98, 0.99)


def site_climatology(x, slot, weekend, train_end):
    """Mean by (day type, time of day) over the training period, lightly smoothed. x (T, site, S)."""
    out = np.zeros_like(x)
    for w in (False, True):
        prof = np.zeros((BINS_PER_DAY,) + x.shape[1:])
        for s in range(BINS_PER_DAY):
            m = (slot[:train_end] == s) & (weekend[:train_end] == w)
            if not m.any():
                m = slot[:train_end] == s
            prof[s] = x[:train_end][m].mean(0)
        prof = sum(np.roll(prof, k, 0) for k in (-2, -1, 0, 1, 2)) / 5
        out[weekend == w] = prof[slot[weekend == w]]
    return out


class QuantileNet(nn.Module):
    def __init__(self, n_in, H, S, n_tau, hidden=128, sites=4):
        super().__init__()
        self.site = nn.Embedding(sites, 8)
        self.net = nn.Sequential(nn.Linear(n_in + 8, hidden), nn.GELU(), nn.Linear(hidden, hidden), nn.GELU(),
                                 nn.Linear(hidden, H * S * n_tau))
        self.H, self.S, self.Q = H, S, n_tau

    def forward(self, x, site):
        o = self.net(torch.cat([x, self.site(site)], -1)).reshape(-1, self.H, self.S, self.Q)
        # non-crossing quantiles: the lowest level, then positive increments
        return torch.cat([o[..., :1], o[..., :1] + torch.cumsum(nn.functional.softplus(o[..., 1:]), -1)], -1)


def pinball(q, y, taus):
    e = y[..., None] - q
    return torch.maximum(taus * e, (taus - 1) * e).mean()


class CostAwareForecaster:
    def __init__(self, input_window=12, output_window=6, taus=TAUS, epochs=60, patience=6, lr=1e-3, batch=256):
        self.T, self.H, self.taus = input_window, output_window, np.asarray(taus, float)
        self.epochs, self.patience, self.lr, self.batch = epochs, patience, lr, batch

    def _features(self, idx):
        h = idx[:, None] + np.arange(-self.T + 1, 1)
        f = idx[:, None] + np.arange(1, self.H + 1)
        x = self.x                                                    # (T, site, S) normalised
        n, sites = len(idx), x.shape[1]
        feats = np.concatenate([x[h].transpose(0, 2, 1, 3).reshape(n, sites, -1),
                                self.clim[h].transpose(0, 2, 1, 3).reshape(n, sites, -1),
                                self.clim[f].transpose(0, 2, 1, 3).reshape(n, sites, -1)], -1)
        return feats.reshape(n * sites, -1).astype(np.float32), np.tile(np.arange(sites), n), x[f].transpose(0, 2, 1, 3).reshape(n * sites, self.H, -1)

    def fit(self, demand, slot, weekend, bounds, seed=0, log=print):
        """demand (T, site, S) in replica units; fits on fc_train, stops early on fc_val."""
        seed_everything(seed)
        self.scale = demand[:bounds[1]].mean(0)
        self.x = demand / self.scale
        self.clim = site_climatology(self.x, slot, weekend, bounds[1])
        tr = np.arange(self.T - 1, bounds[1] - self.H)
        va = np.arange(bounds[1] - 1, bounds[2] - self.H)
        xt, st, yt = (torch.as_tensor(a) for a in self._features(tr))
        xv, sv, yv = (torch.as_tensor(a) for a in self._features(va))
        taus = torch.as_tensor(self.taus, dtype=torch.float32)
        self.net = QuantileNet(xt.shape[1], self.H, demand.shape[2], len(self.taus))
        opt = torch.optim.AdamW(self.net.parameters(), lr=self.lr, weight_decay=1e-4)
        g = torch.Generator().manual_seed(seed)
        best, state, bad = np.inf, None, 0
        for ep in range(self.epochs):
            self.net.train()
            for b in torch.randperm(len(xt), generator=g).split(self.batch):
                loss = pinball(self.net(xt[b], st[b]), yt[b].float(), taus)
                opt.zero_grad()
                loss.backward()
                opt.step()
            self.net.eval()
            with torch.no_grad():
                val = float(pinball(self.net(xv, sv), yv.float(), taus))
            if val < best - 1e-5:
                best, bad, state = val, 0, {k: v.clone() for k, v in self.net.state_dict().items()}
            else:
                bad += 1
                if bad >= self.patience:
                    break
        self.net.load_state_dict(state)
        log(f"Cost-aware quantile forecaster: {ep + 1} epochs, validation pinball {best:.4f}")
        return self

    @torch.no_grad()
    def predict(self, idx):
        """-> quantiles (n, site, S, H, n_tau) in replica units."""
        x, s, _ = self._features(np.asarray(idx))
        q = self.net(torch.as_tensor(x), torch.as_tensor(s)).numpy()   # (n*site, H, S, Q)
        n, sites = len(idx), self.x.shape[1]
        q = q.reshape(n, sites, self.H, -1, len(self.taus)).transpose(0, 1, 3, 2, 4)
        return np.maximum(q * self.scale[None, :, :, None, None], 0)
