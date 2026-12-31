"""Standard spatio-temporal graph forecasters, as baselines for SAGATx.

Compact versions of
  STGCN          Yu, Yin and Zhu, IJCAI 2018   (gated temporal convolutions + Chebyshev graph convolution)
  Graph WaveNet  Wu et al., IJCAI 2019         (dilated causal convolutions + diffusion and adaptive graph convolution)
  DCRNN          Li et al., ICLR 2018          (diffusion-convolutional GRU encoder-decoder)

All share SAGATx's interface and training: inputs are the standardised history and the
usual level (climatology) for the history and forecast bins; outputs are a mean and a
log-variance per bin, cell and slice, trained with the same Gaussian NLL, epochs and
early stopping. Like SAGATx and the GRU, each predicts the deviation from the usual level.
Node features: per slice, the deviation from the usual level and the usual level itself.
The graph is the same 8-neighbour grid that SAGATx attends over.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


def transition(adj):
    """Random-walk matrix D^-1 A of the grid graph, without self-loops (N, N)."""
    a = torch.as_tensor(adj, dtype=torch.float32) * (1 - torch.eye(len(adj)))
    return a / a.sum(1, keepdim=True).clamp(min=1)


def scaled_laplacian(adj):
    """2 L / lambda_max - I with the normalised Laplacian, for Chebyshev filters."""
    a = torch.as_tensor(adj, dtype=torch.float32) * (1 - torch.eye(len(adj)))
    d = a.sum(1).clamp(min=1).rsqrt()
    lap = torch.eye(len(adj)) - d[:, None] * a * d[None]
    lam = torch.linalg.eigvalsh(lap).max()
    return 2 * lap / lam - torch.eye(len(adj))


def node_features(hist, clim):
    """-> x (B, C=2S, N, T) and the future usual level (B, H, N, S)."""
    T = hist.shape[1]
    past, fut = clim[:, :T], clim[:, T:]
    x = torch.cat([hist - past, past], -1)                      # B T N 2S
    return x.permute(0, 3, 2, 1), fut


def gaussian_head(h, fut, H, S):
    """h (B, N, 2*H*S) -> mean and log-variance (B, H, N, S), added to the usual level."""
    B, N, _ = h.shape
    o = h.reshape(B, N, 2, H, S).permute(2, 0, 3, 1, 4)
    return o[0] + fut, o[1].clamp(-7, 5)


# ---- STGCN ---------------------------------------------------------------
class TemporalGLU(nn.Module):
    def __init__(self, c_in, c_out, kt):
        super().__init__()
        self.conv = nn.Conv2d(c_in, 2 * c_out, (1, kt))
        self.res = nn.Conv2d(c_in, c_out, 1) if c_in != c_out else nn.Identity()
        self.kt = kt

    def forward(self, x):                                        # B C N T
        p, q = self.conv(x).chunk(2, 1)
        return (p + self.res(x)[..., self.kt - 1:]) * torch.sigmoid(q)


class ChebConv(nn.Module):
    def __init__(self, c, ks, lap):
        super().__init__()
        self.register_buffer("lap", lap)
        self.ks = ks
        self.w = nn.Linear(ks * c, c)

    def forward(self, x):                                        # B C N T
        xs = [x, torch.einsum("nm,bcmt->bcnt", self.lap, x)]
        for _ in range(2, self.ks):
            xs.append(2 * torch.einsum("nm,bcmt->bcnt", self.lap, xs[-1]) - xs[-2])
        y = self.w(torch.cat(xs[:self.ks], 1).permute(0, 2, 3, 1)).permute(0, 3, 1, 2)
        return F.relu(y + x)


class STBlock(nn.Module):
    def __init__(self, c_in, c_mid, c_out, kt, ks, lap, n, dropout):
        super().__init__()
        self.t1, self.g, self.t2 = TemporalGLU(c_in, c_mid, kt), ChebConv(c_mid, ks, lap), TemporalGLU(c_mid, c_out, kt)
        self.norm, self.drop = nn.LayerNorm([n, c_out]), nn.Dropout(dropout)

    def forward(self, x):
        x = self.t2(self.g(self.t1(x)))
        return self.drop(self.norm(x.permute(0, 3, 2, 1)).permute(0, 3, 2, 1))


class STGCN(nn.Module):
    def __init__(self, adj, num_slices=3, input_window=12, output_window=6, channels=(32, 16, 32), kt=3, ks=3, dropout=0.1):
        super().__init__()
        n, S, H = len(adj), num_slices, output_window
        lap = scaled_laplacian(adj)
        c0, c1, c2 = channels
        self.blocks = nn.Sequential(STBlock(2 * S, c1, c0, kt, ks, lap, n, dropout),
                                    STBlock(c0, c1, c2, kt, ks, lap, n, dropout))
        t_left = input_window - 4 * (kt - 1)
        assert t_left >= 1, "input window too short for two ST blocks"
        self.out_t = TemporalGLU(c2, c2, t_left)
        self.head = nn.Linear(c2 + H * S, 2 * H * S)
        nn.init.zeros_(self.head.weight)
        nn.init.zeros_(self.head.bias)
        self.H, self.S = H, S

    def forward(self, hist, clim):
        x, fut = node_features(hist, clim)
        h = self.out_t(self.blocks(x))[..., -1].transpose(1, 2)               # B N C
        f = fut.permute(0, 2, 1, 3).flatten(2)                                 # B N H*S
        return gaussian_head(self.head(torch.cat([h, f], -1)), fut, self.H, self.S)


# ---- Graph WaveNet ----------------------------------------------------------
class DiffusionConv(nn.Module):
    """sum over supports P and powers k <= K of P^k x W (Graph WaveNet / DCRNN style)."""

    def __init__(self, c_in, c_out, n_supports, k=2):
        super().__init__()
        self.k = k
        self.w = nn.Linear(c_in * (1 + n_supports * k), c_out)

    def forward(self, x, supports):                              # x: B N C (or B N T C)
        out = [x]
        for P in supports:
            h = x
            for _ in range(self.k):
                h = torch.einsum("nm,bm...->bn...", P, h)
                out.append(h)
        return self.w(torch.cat(out, -1))


class GraphWaveNet(nn.Module):
    def __init__(self, adj, num_slices=3, input_window=12, output_window=6, channels=32, skip=64, end=128,
                 dilations=(1, 2, 1, 2, 1, 2, 1, 2), emb=10, dropout=0.1):
        super().__init__()
        n, S, H = len(adj), num_slices, output_window
        self.register_buffer("P", transition(adj))
        self.e1, self.e2 = nn.Parameter(torch.randn(n, emb) * 0.1), nn.Parameter(torch.randn(emb, n) * 0.1)
        self.start = nn.Conv2d(2 * S, channels, 1)
        self.filt = nn.ModuleList([nn.Conv2d(channels, channels, (1, 2), dilation=(1, d)) for d in dilations])
        self.gate = nn.ModuleList([nn.Conv2d(channels, channels, (1, 2), dilation=(1, d)) for d in dilations])
        self.skips = nn.ModuleList([nn.Conv2d(channels, skip, 1) for _ in dilations])
        self.gconv = nn.ModuleList([DiffusionConv(channels, channels, 2) for _ in dilations])
        self.norms = nn.ModuleList([nn.BatchNorm2d(channels) for _ in dilations])
        self.receptive = 1 + sum(dilations)
        self.end1 = nn.Linear(skip + H * S, end)
        self.end2 = nn.Linear(end, 2 * H * S)
        nn.init.zeros_(self.end2.weight)
        nn.init.zeros_(self.end2.bias)
        self.drop, self.H, self.S = nn.Dropout(dropout), H, S

    def forward(self, hist, clim):
        x, fut = node_features(hist, clim)
        if x.shape[-1] < self.receptive:
            x = F.pad(x, (self.receptive - x.shape[-1], 0))
        x = self.start(x)                                                     # B C N T
        adaptive = F.softmax(F.relu(self.e1 @ self.e2), 1)
        supports = (self.P, adaptive)
        skip = 0
        for f, g, s, gc, bn in zip(self.filt, self.gate, self.skips, self.gconv, self.norms):
            res = x
            x = torch.tanh(f(x)) * torch.sigmoid(g(x))
            skip = s(x[..., -1:]) + (skip[..., -1:] if torch.is_tensor(skip) else 0)
            x = gc(x.permute(0, 2, 3, 1), supports).permute(0, 3, 1, 2)       # graph conv over nodes
            x = bn(self.drop(x) + res[..., -x.shape[-1]:])
        h = F.relu(skip[..., -1]).transpose(1, 2)                             # B N skip
        f = fut.permute(0, 2, 1, 3).flatten(2)
        return gaussian_head(self.end2(F.relu(self.end1(torch.cat([h, f], -1)))), fut, self.H, self.S)


# ---- DCRNN ----------------------------------------------------------------
class DCGRUCell(nn.Module):
    def __init__(self, c_in, hidden, k=2):
        super().__init__()
        self.gates = DiffusionConv(c_in + hidden, 2 * hidden, 1, k)
        self.cand = DiffusionConv(c_in + hidden, hidden, 1, k)
        self.hidden = hidden

    def forward(self, x, h, supports):                           # B N C
        r, u = torch.sigmoid(self.gates(torch.cat([x, h], -1), supports)).chunk(2, -1)
        c = torch.tanh(self.cand(torch.cat([x, r * h], -1), supports))
        return u * h + (1 - u) * c


class DCRNN(nn.Module):
    """Two-layer DCGRU encoder over the history; the decoder unrolls H steps from the
    encoder state, fed with the usual level of each forecast bin (known in advance)."""

    def __init__(self, adj, num_slices=3, input_window=12, output_window=6, hidden=32, layers=2, k=2):
        super().__init__()
        S, H = num_slices, output_window
        self.register_buffer("P", transition(adj))
        self.enc = nn.ModuleList([DCGRUCell(2 * S if i == 0 else hidden, hidden, k) for i in range(layers)])
        self.dec = nn.ModuleList([DCGRUCell(S if i == 0 else hidden, hidden, k) for i in range(layers)])
        self.out = nn.Linear(hidden, 2 * S)
        nn.init.zeros_(self.out.weight)
        nn.init.zeros_(self.out.bias)
        self.H, self.S, self.hidden = H, S, hidden

    def forward(self, hist, clim):
        x, fut = node_features(hist, clim)                       # B C N T
        B, _, N, T = x.shape
        sup = (self.P,)
        h = [x.new_zeros(B, N, self.hidden) for _ in self.enc]
        for t in range(T):
            inp = x[..., t].transpose(1, 2)
            for i, cell in enumerate(self.enc):
                h[i] = cell(inp, h[i], sup)
                inp = h[i]
        mus, lvs = [], []
        for t in range(self.H):
            inp = fut[:, t]                                      # B N S
            for i, cell in enumerate(self.dec):
                h[i] = cell(inp, h[i], sup)
                inp = h[i]
            m, v = self.out(inp).chunk(2, -1)
            mus.append(m + fut[:, t])
            lvs.append(v.clamp(-7, 5))
        return torch.stack(mus, 1), torch.stack(lvs, 1)
