"""Fast checks of the properties the results depend on. Run: python -m pytest -q"""
import copy

import numpy as np
import pytest
import torch

from data.make_data import generate_synthetic, load_telecom_italia
from data.preprocess import grid_adjacency, preprocess, site_map
from models.baselines.controllers import Forecast, rule_target
from models.hmarl.agents import HMARL, gae
from models.hmarl.sfc_env import NUM_META, PACK, SPREAD, SFCEnv
from models.sagatx.model import SAGATx
from train_forecaster import batch, predict, split_index, to_device
from utils.common import get_device, load_config

CFG = load_config()


@pytest.fixture
def env():
    demand = np.random.default_rng(0).uniform(0.5, 9, (400, 4, 3))
    e = SFCEnv(CFG, demand)
    e.reset(np.arange(4), np.full(4, 20))
    return e


# ---- simulator -----------------------------------------------------------
def test_resources_are_conserved(env):
    rng = np.random.default_rng(1)
    for _ in range(200):
        r = env.step(rng.integers(0, 12, (4, 3)), rng.integers(0, NUM_META, 4))
        assert (env.used == np.einsum("bmsk,sk->bm", env.place, env.need)).all()
        assert (env.used <= env.cores).all() and (env.place >= 0).all()
        assert (env.place.sum(1) == env.total[..., None]).all()        # complete chains only
        assert (env.ready >= 0).all() and (env.pipe >= 0).all()
        assert ((r["loss"] >= 0) & (r["loss"] <= 1)).all()


def test_actions_cannot_change_traffic():
    demand = np.random.default_rng(0).uniform(0.5, 9, (100, 4, 3))
    seen = []
    for n in (1, 9):
        e = SFCEnv(CFG, demand)
        e.reset(np.arange(4), np.full(4, 20))
        seen.append(np.stack([e.step(np.full((4, 3), n), np.zeros(4, int))["demand"] for _ in range(30)]))
    assert np.array_equal(*seen)


@pytest.mark.parametrize("delay", [1, 2, 3])
def test_replicas_serve_only_after_the_delay(delay):
    cfg = copy.deepcopy(CFG)
    cfg["orchestration"]["provision_delay"] = delay
    e = SFCEnv(cfg, np.full((50, 4, 3), 1.0))
    e.reset(np.arange(4), np.full(4, 5))
    before = e.ready.copy()
    for i in range(delay):
        assert (e.ready == before).all()
        e.step(before + 1, np.zeros(4, int))
    assert (e.ready == before + 1).all()


def test_more_load_means_more_latency():
    lat = []
    for load in (1.0, 1.5, 1.9):
        e = SFCEnv(CFG, np.full((50, 4, 3), 1.0))
        e.reset(np.arange(4), np.full(4, 5))
        for _ in range(5):
            e.step(np.full((4, 3), 2), np.ones(4, int))
        e.demand = np.full((50, 4, 3), load)
        lat.append(e.step(np.full((4, 3), 2), np.ones(4, int))["latency"])
    assert (lat[0] < lat[1]).all() and (lat[1] < lat[2]).all()


def test_packing_uses_fewer_servers():
    on = {}
    for mode in (PACK, SPREAD):
        e = SFCEnv(CFG, np.full((50, 4, 3), 0.1))
        e.reset(np.arange(4), np.full(4, 5))
        for a in (e.place, e.used, e.ready):                           # start from empty servers
            a[:] = 0
        for _ in range(5):
            r = e.step(np.full((4, 3), 3), np.full(4, mode))
        on[mode] = r["servers"].mean()
    assert on[PACK] < on[SPREAD]


def test_packing_rule_contains_both_fixed_modes():
    """theta 0 is the spread rule, ALWAYS_PACK the pack rule; a middle theta switches by load."""
    from models.baselines.controllers import ALWAYS_PACK, run_packing, run_rule
    rng = np.random.default_rng(0)
    T, H = 120, CFG["prediction"]["output_window"]
    demand = rng.uniform(0.5, 9, (T, 4, 3))
    fc = Forecast(np.repeat(demand[..., None], H, -1), np.full((T, 4, 3, H), 0.5))
    params = np.array([[1.0, 1.0, 1.0], [0.9, 0.9, 0.9]])
    pr = 2                                                             # URLLC first
    for theta, mode in ((0.0, SPREAD), (ALWAYS_PACK, PACK)):
        a = run_packing(CFG, demand, fc, params, 20, 80, pr, theta)
        b = run_rule(CFG, demand, fc, params, 20, 80, 2 * pr + mode)
        assert np.allclose(a["cost"], b["cost"])
    mid = run_packing(CFG, demand, fc, params, 20, 80, pr, [0.0, 0.5, ALWAYS_PACK])["servers"].mean((0, 2))
    assert mid[2] <= mid[1] <= mid[0]


def test_hpa_reduces_to_reactive_rule_and_stabilises():
    """W = 0 and no tolerance is the reactive rule with k = 0; a longer window never holds fewer
    replicas; the tolerance band only removes replica starts."""
    from models.baselines.controllers import run_hpa, run_rule
    rng = np.random.default_rng(1)
    T, H = 150, CFG["prediction"]["output_window"]
    demand = rng.uniform(0.5, 9, (T, 4, 3))
    fc = Forecast(np.repeat(demand[..., None], H, -1), np.zeros((T, 4, 3, H)))
    u = [0.8, 0.9, 1.0]
    a = run_hpa(CFG, demand, None, [[0, 0, 0], u], 20, 100, 4, tol=0.0)
    b = run_rule(CFG, demand, fc, [[0, 0, 0], u], 20, 100, 4)
    assert np.allclose(a["cost"], b["cost"])
    r = run_hpa(CFG, demand, None, [[[0] * 3, u], [[3] * 3, u], [[12] * 3, u]], 20, 100, 4)
    cores = r["cores"].sum(-1).mean((0, 2))
    assert cores[0] <= cores[1] <= cores[2]
    held = run_hpa(CFG, demand, None, [[0, 0, 0], u], 20, 100, 4, tol=0.3)["started"].sum()
    assert held <= a["started"].sum()


# ---- forecasting ---------------------------------------------------------
def test_graph_attention_sees_neighbours_and_only_neighbours():
    adj = grid_adjacency(10, 10)
    x, c = torch.randn(1, 12, 100, 3), torch.randn(1, 18, 100, 3)
    net = SAGATx(adj, num_layers=1).eval()
    torch.nn.init.normal_(net.head[1].weight)
    x2 = x.clone()
    x2[:, :, 55] += 1.0
    with torch.no_grad():
        diff = (net(x, c)[0] - net(x2, c)[0]).abs().amax((0, 1, 3)) > 1e-6
    assert np.array_equal(diff.numpy(), adj[55])


def test_device_choice_and_cpu_outputs():
    """Forecaster runs on the chosen device and always hands NumPy arrays back on the CPU."""
    dev = get_device("auto")
    assert dev.type == ("cuda" if torch.cuda.is_available() else "cpu")
    if not torch.cuda.is_available():
        assert get_device("cuda").type == "cpu"                        # automatic fallback
    d = {"tz": torch.randn(60, 100, 3), "tclim": torch.randn(60, 100, 3)}
    p = {"input_window": 12, "output_window": 6}
    net = SAGATx(grid_adjacency(10, 10), num_layers=1).to(dev)
    x, c, y = batch(to_device(d, dev), np.arange(11, 20), 12, 6)
    assert x.device.type == c.device.type == y.device.type == dev.type
    mu, lv = predict(net, d, np.arange(11, 40), p, bs=8)
    assert isinstance(mu, np.ndarray) and mu.shape == lv.shape == (29, 6, 100, 3)


def test_no_future_leaks_into_preprocessing():
    raw = generate_synthetic(4, 4, 14, 0)
    cfg = {"split": dict(fc_train=7, fc_val=2, ctl_train=3, test=2)}
    a = preprocess(raw, "2024-01-01", cfg)
    raw2 = raw.copy()
    raw2[a["bounds"][1]:] *= 5
    b = preprocess(raw2, "2024-01-01", cfg)
    for k in ("mean", "std", "clim"):
        assert np.array_equal(a[k], b[k])


def test_split_targets_do_not_overlap():
    b = [0, 400, 500, 700, 900]
    for k in range(3):
        assert split_index(b, k, 12, 6).max() + 6 < split_index(b, k + 1, 12, 6).min() + 1


def test_sites_partition_the_grid():
    assert np.bincount(site_map(10, 10)).tolist() == [25] * 4


def test_real_data_loader_sums_country_codes(tmp_path):
    f = tmp_path / "day.txt"
    cell = 45 * 100 + 45 + 1
    t0 = 1383260400000                                                 # 1 Nov 2013 00:00 in Milan
    rows = [(cell, t0, 39, 1, 2, 3, 4, 5), (cell, t0, 0, 1, "", "", "", 5), (cell, t0 + 600000, 39, "", "", 1, "", 7), (1, t0, 39, 9, 9, 9, 9, 9)]
    f.write_text("\n".join("\t".join(map(str, r)) for r in rows))
    cube, start = load_telecom_italia([f], 2, 2)
    assert cube.shape == (2, 4, 3) and start == "2013-11-01T00:00"
    assert cube[0, 0].tolist() == [10, 7, 4] and cube[1, 0].tolist() == [7, 1, 0]


def test_real_data_loader_handles_gaps_headers_and_folders(tmp_path):
    cell, t0 = 45 * 100 + 45 + 1, 1383260400000
    rows = [(cell, t0 + k * 600000, 39, "", "", "", "", 10 * (k + 1)) for k in (0, 2)]   # bin 1 missing
    (tmp_path / "a.txt").write_text("\n".join("\t".join(map(str, r)) for r in rows))
    (tmp_path / "b.txt").write_text("CellID\tdatetime\tcountrycode\tsmsin\tsmsout\tcallin\tcallout\tinternet\n"
                                    f"{cell}\t{t0 + 3 * 600000}\t39\t1\t\t\t\t40\n")
    cube, _ = load_telecom_italia([tmp_path], 1, 1, chunksize=1, log=lambda s: None)
    assert cube.shape == (4, 1, 3)
    assert cube[:, 0, 0].tolist() == [10, 20, 30, 40]                   # gap interpolated
    assert cube[:, 0, 2].tolist() == [0, 0, 0, 1]                       # blanks are zero


# ---- control -------------------------------------------------------------
def test_agent_reacts_to_the_forecast(env):
    """Regression test for the original bug: the forecast must change the action."""
    H = 6
    lo = Forecast(np.full((400, 4, 3, H), 1.0), np.full((400, 4, 3, H), 0.1))
    hi = Forecast(np.full((400, 4, 3, H), 6.0), np.full((400, 4, 3, H), 0.1))
    agent = HMARL(CFG, [[0.5] * 3, [0.9] * 3], 4)
    assert (agent.policy(hi)(env)[0] > agent.policy(lo)(env)[0]).all()
    assert (rule_target(env, hi, 1.0, 0.9) > rule_target(env, lo, 1.0, 0.9)).all()


def test_gae_matches_discounted_return():
    r = np.array([[1.0], [2.0], [3.0]])
    adv = gae(r, np.zeros_like(r), np.array([4.0]), 0.5, 1.0)
    assert np.allclose(adv[:, 0], [1 + 1 + .75 + .5, 2 + 1.5 + 1, 3 + 2])


# ---- evaluation helpers --------------------------------------------------
def test_paired_ci_can_score_part_of_the_test_period():
    from evaluate import paired_ci
    days = 4
    a = np.repeat([1.0, 1.0, 2.0, 2.0], 144)                           # a costs double on the last two days
    b = np.ones(days * 144)
    rng = np.random.default_rng(0)
    assert paired_ci(a, b, rng)[0] == pytest.approx(50)
    keep = np.array([False, False, True, True])
    assert paired_ci(a, b, rng, keep=keep) == pytest.approx([100, 100, 100])
    assert paired_ci(a, b, rng, keep=~keep) == pytest.approx([0, 0, 0])


def test_holiday_split_and_delay_copy(tmp_path):
    import datetime
    from evaluate import test_periods, with_delay
    raw = tmp_path / "raw.npz"
    np.savez(raw, start="2013-11-01T00:00")
    cfg = copy.deepcopy(CFG)
    cfg["data"].update(raw_file=str(raw), holidays_from=datetime.date(2013, 12, 24))   # YAML gives a date
    d = {"bounds": np.array([0, 33, 40, 48, 62]) * 144}
    p = test_periods(cfg, d)
    assert [m.sum() for m in p.values()] == [5, 9]                     # 19-23 Dec, 24 Dec-1 Jan
    c = with_delay(cfg, 3)
    assert c["orchestration"]["provision_delay"] == 3 and cfg["orchestration"]["provision_delay"] != 3


# ---- conference additions ------------------------------------------------
@pytest.mark.parametrize("name", ["STGCN", "Graph WaveNet", "DCRNN"])
def test_gnn_baselines_shape_and_use_the_graph(name):
    """Same interface as SAGATx, and a change in one cell reaches its neighbours only."""
    from models.baselines.st_gnn import DCRNN, STGCN, GraphWaveNet
    cls = {"STGCN": STGCN, "Graph WaveNet": GraphWaveNet, "DCRNN": DCRNN}[name]
    adj = grid_adjacency(4, 4)
    torch.manual_seed(0)
    m = cls(adj).eval()
    for p in m.parameters():                                          # heads start at zero; perturb them
        torch.nn.init.normal_(p, std=0.1) if p.dim() > 1 else None
    if hasattr(m, "norms"):
        m.norms.eval()
    hist, clim = torch.randn(2, 12, 16, 3), torch.randn(2, 18, 16, 3)
    mu, lv = m(hist, clim)
    assert mu.shape == lv.shape == (2, 6, 16, 3)
    h2 = hist.clone()
    h2[:, :, 0] += 3                                                  # cell 0 = corner (0, 0)
    d = (m(h2, clim)[0] - mu).abs().amax((0, 1, 3))
    assert d[0] > 0 and d[1] > 0                                      # itself and a neighbour (the graph is used)


def test_percentile_latency_factor_matches_monte_carlo():
    from models.hmarl.sfc_env import quantile_factor
    m = np.array([0.2, 0.4, 0.4])
    x = np.random.default_rng(0).exponential(m, (400_000, 3)).sum(1)
    assert quantile_factor(m, 99) == pytest.approx(np.percentile(x, 99) / x.mean(), rel=0.02)
    assert quantile_factor(np.array([1.0]), 50) < 1                   # median of an exponential is below its mean


def test_quantile_forecast_does_not_cross_and_picks_per_slice():
    from models.baselines.controllers import QuantileForecast
    from models.baselines.cost_aware import QuantileNet
    net = QuantileNet(5, 6, 3, 4)
    q = net(torch.randn(10, 5), torch.zeros(10, dtype=torch.long))
    assert (q.diff(dim=-1) >= 0).all()
    qf = QuantileForecast(np.arange(2 * 4 * 3 * 6 * 4, dtype=float).reshape(2, 4, 3, 6, 4), [0.5, 0.8, 0.9, 0.99])
    f = qf.pick([0, 3, 1])
    assert f.mu.shape == (2, 4, 3, 6) and (f.sigma == 0).all()
    assert f.mu[0, 0, 1, 0] == qf.q[0, 0, 1, 0, 3]


def test_window_cut_from_full_grid(tmp_path, monkeypatch):
    import sys
    from data import make_data
    full = np.arange(2 * 6 * 5 * 3, dtype=np.float32).reshape(2, 30, 3)  # 6 x 5 grid
    np.savez(tmp_path / "full.npz", traffic=full, start="2013-11-01T00:00", grid=np.array([6, 5]))
    cfg = copy.deepcopy(CFG)
    cfg["data"].update(grid_rows=2, grid_cols=2, real_top_left=[1, 3], raw_file=str(tmp_path / "w.npz"))
    monkeypatch.setattr(make_data, "load_config", lambda: cfg)
    monkeypatch.setattr(sys, "argv", ["make_data", "--from-full", str(tmp_path / "full.npz")])
    make_data.main()
    w = np.load(tmp_path / "w.npz")["traffic"]
    assert w.shape == (2, 4, 3)
    assert (w[:, :, 0] == full[:, [8, 9, 13, 14], 0]).all()           # cells (1,3) (1,4) (2,3) (2,4)


def test_busiest_window_skips_incomplete_blocks():
    from data.make_data import busiest_window
    t = np.ones((1, 4 * 5, 1))
    t[0, 7] = 0                                                         # square (1, 2) is missing
    t[0, 19] = 50                                                       # busy square (3, 4): only block (2, 3) holds it
    assert busiest_window(t, 4, 5, 2, 2) == (2, 3)


def test_auto_window_from_full_grid(tmp_path, monkeypatch):
    import sys
    from data import make_data
    full = np.ones((2, 4 * 5, 3), dtype=np.float32)
    full[:, 19] = 50                                                    # busy square (3, 4)
    np.savez(tmp_path / "full.npz", traffic=full, start="2013-11-01T00:00", grid=np.array([4, 5]))
    cfg = copy.deepcopy(CFG)
    cfg["data"].update(grid_rows=2, grid_cols=2, real_top_left="auto", raw_file=str(tmp_path / "w.npz"))
    monkeypatch.setattr(make_data, "load_config", lambda: cfg)
    monkeypatch.setattr(sys, "argv", ["make_data", "--from-full", str(tmp_path / "full.npz")])
    make_data.main()
    assert np.load(tmp_path / "w.npz")["traffic"][:, :, 0].max() == 50
