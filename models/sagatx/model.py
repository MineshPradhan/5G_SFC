"""SAGATx: Slice-Aware Graph Attention Transformer with Gaussian outputs."""
import torch
import torch.nn as nn
import torch.nn.functional as F


class Attention(nn.Module):
    """Pre-norm multi-head self-attention over dim -2, with an optional mask."""

    def __init__(self, d, heads, dropout):
        super().__init__()
        self.h, self.norm = heads, nn.LayerNorm(d)
        self.qkv, self.out, self.drop = nn.Linear(d, 3 * d), nn.Linear(d, d), nn.Dropout(dropout)

    def forward(self, x, mask=None):
        *lead, L, D = x.shape
        q, k, v = self.qkv(self.norm(x)).reshape(-1, L, 3, self.h, D // self.h).permute(2, 0, 3, 1, 4)
        y = F.scaled_dot_product_attention(q, k, v, attn_mask=mask)
        return x + self.drop(self.out(y.transpose(1, 2).reshape(*lead, L, D)))


class FeedForward(nn.Module):
    def __init__(self, d, dropout):
        super().__init__()
        self.net = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, 2 * d), nn.GELU(), nn.Linear(2 * d, d), nn.Dropout(dropout))

    def forward(self, x):
        return x + self.net(x)


class SAGATx(nn.Module):
    """
    Inputs   hist (B, T, N, S) standardised traffic
             clim (B, T+H, N, S) usual level for the same bins (known in advance)
    Output   mean and log-variance, each (B, H, N, S)

    1. temporal attention reads each cell/slice history,
    2. spatial attention lets a cell attend to its grid neighbours (and itself),
    3. cross-slice attention lets the slices of one cell inform each other.
    The network corrects a linear autoregression on deviations from the usual level.
    """

    def __init__(self, adj, num_slices=3, input_window=12, output_window=6, d_model=32,
                 num_heads=4, num_layers=2, dropout=0.1, patch=2, use_graph=True, use_slice=True):
        super().__init__()
        self.use_graph, self.use_slice = use_graph, use_slice
        self.T, self.H, self.patch = input_window, output_window, patch
        assert input_window % patch == 0, "input_window must be divisible by patch"
        self.register_buffer("adj", torch.as_tensor(adj, dtype=torch.bool))
        self.embed = nn.Linear(2 * patch, d_model)        # one token per `patch` bins
        self.pos = nn.Parameter(torch.randn(input_window // patch, d_model) * 0.02)
        self.slice_emb = nn.Parameter(torch.randn(num_slices, d_model) * 0.02)
        self.temporal = Attention(d_model, num_heads, dropout)
        self.merge = nn.Linear(2 * d_model, d_model)
        self.future = nn.Linear(output_window, d_model)
        mk = lambda: Attention(d_model, num_heads, dropout)
        self.spatial = nn.ModuleList([mk() for _ in range(num_layers)]) if use_graph else None
        self.cross = nn.ModuleList([mk() for _ in range(num_layers)]) if use_slice else None
        self.ff = nn.ModuleList([FeedForward(d_model, dropout) for _ in range(num_layers)])
        self.head = nn.Sequential(nn.LayerNorm(d_model), nn.Linear(d_model, 2 * output_window))
        self.ar = nn.Linear(input_window, output_window)
        for m in (self.ar, self.head[1]):
            nn.init.zeros_(m.weight)
            nn.init.zeros_(m.bias)

    def forward(self, hist, clim):
        past, future = clim[:, :self.T], clim[:, self.T:]
        anom = (hist - past).permute(0, 2, 3, 1)                       # B N S T
        x = torch.stack([anom, past.permute(0, 2, 3, 1)], -1)          # B N S T 2
        x = x.unflatten(3, (-1, self.patch)).flatten(-2)
        x = self.embed(x) + self.pos + self.slice_emb[:, None]
        x = self.temporal(x)
        x = self.merge(torch.cat([x[..., -1, :], x.mean(-2)], -1))
        x = x + self.future(future.permute(0, 2, 3, 1))                # B N S D
        for i, ff in enumerate(self.ff):
            if self.use_graph:
                x = self.spatial[i](x.transpose(1, 2), self.adj).transpose(1, 2)
            if self.use_slice:
                x = self.cross[i](x)
            x = ff(x)
        delta, logvar = self.head(x).chunk(2, -1)
        mu = (self.ar(anom) + delta).permute(0, 3, 1, 2) + future
        return mu, logvar.clamp(-7, 5).permute(0, 3, 1, 2)


def gaussian_nll(mu, logvar, y):
    return 0.5 * (logvar + (y - mu) ** 2 * torch.exp(-logvar)).mean()
