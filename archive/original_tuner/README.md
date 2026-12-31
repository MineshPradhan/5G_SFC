# 5G-PredictSFC

Multi-slice 5G traffic forecasting (**SAGATx**) and forecast-driven service function chain (SFC) scaling with hierarchical multi-agent RL (**HMARL**), evaluated in a trace-driven NFV simulator.

**Question:** if an edge site can see eMBB, URLLC and mMTC demand coming, how much cheaper and more reliable is it than one that reacts?

```
 traffic history ──► SAGATx ──► mean + uncertainty per slice, 1 h ahead
                                        │
 edge-site state ──► tuned rule ──► replica target ──► worker agents (+0..2, every 30 min)
                     meta agent (hourly): slice priority, pack or spread ──► SFC simulator ──► next bin
```

> **Scope.** The results below use **synthetic** traffic. Its crowd events spread from cell to cell, which favours spatial models by construction. Run the real Milan data (below) before making claims about real networks. What changed from the first version, and why its 98.2% figure was withdrawn, is in [docs/AUDIT.md](docs/AUDIT.md).

## Results

Test period: the last 14 days, 4 edge sites, never used for training or tuning. Regenerate with `python evaluate.py`, which also rewrites these tables.

**What the results support**

- **Forecasting pays.** Feeding SAGATx into the rule cuts cost by 5.6% against an equally tuned reactive rule, about 58% of what a perfect forecast would save. SLA violations fall from 2.1% to 1.4% of slice-bins while using fewer cores.
- **It pays more when provisioning is slow:** 2% with a 10-minute delay, 10% with 40 minutes.
- **Graph attention matters on this data.** Removing it raises forecast error by 7%, back to GRU level. Cross-slice attention adds less (3%).
- **A better average error is not enough.** Linear AR beats persistence clearly per cell, yet gives no cost saving.

**What they do not support**

- **RL adds little or nothing to a well-tuned rule.** HMARL matches the SAGATx rule (+0.1%, 95% CI −0.1 to +0.3). The flat variant is 0.3% cheaper, so the hierarchy does not help here.
- On the busiest day, peaks exceed what the site's servers can hold; no forecast fixes that.

### Forecasting

Error in units of each cell's training standard deviation, averaged over the next hour. "Surges" are bins more than one standard deviation above the usual level. Neural models: 3 seeds.

<!-- forecast:start -->
| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |
|:--|--:|--:|--:|--:|--:|--:|
| Persistence | 0.376 | 0.433 | 0.566 | 0.4583 | 0.909 | – |
| Seasonal naive (1 week) | 0.588 | 0.598 | 0.709 | 0.6317 | 1.597 | – |
| Climatology | 0.410 | 0.419 | 0.502 | 0.4435 | 1.621 | – |
| Linear AR | 0.293 | 0.337 | 0.448 | 0.3593 | 1.028 | – |
| Linear AR + neighbours | 0.280 | 0.324 | 0.443 | 0.3492 | 0.934 | – |
| GRU | 0.291 | 0.322 | 0.435 | 0.3493 ± 0.0007 | 0.925 | 90% |
| SAGATx | 0.256 | 0.294 | 0.425 | 0.3251 ± 0.0023 | 0.737 | 91% |
| SAGATx w/o graph | 0.290 | 0.320 | 0.434 | 0.3479 ± 0.0011 | 0.889 | 91% |
| SAGATx w/o cross-slice | 0.260 | 0.305 | 0.437 | 0.3339 ± 0.0024 | 0.803 | 91% |
<!-- forecast:end -->

![Forecast error by horizon](results/forecast_error.png)

### Orchestration

Every rule-based row is the same controller, tuned the same way, and differs only in its forecast. Cost combines SLA violations, lost traffic, cores, powered-on servers and replica starts (weights in `config.yaml`). Intervals resample whole test days. RL rows: 5 seeds.

<!-- orchestration:start -->
| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 1.084 | baseline | 4.0% / 2.0% / 0.3% | 0.016% | 77.2 | 4.48 |
| Scheduled rule (climatology) | 1.344 | +24.3% (+20.4, +28.5) | 6.8% / 4.4% / 1.9% | 0.203% | 85.8 | 5.70 |
| Proactive rule (linear AR) | 1.089 | +0.6% (-0.5, +1.7) | 3.3% / 3.1% / 1.0% | 0.032% | 75.6 | 4.47 |
| Proactive rule (SAGATx) | 1.025 | -5.6% (-6.8, -4.3) | 2.4% / 1.5% / 0.2% | 0.004% | 74.4 | 4.43 |
| Oracle rule (true future) | 0.981 | -9.7% (-10.8, -8.6) | 1.5% / 1.3% / 0.1% | 0.002% | 71.7 | 4.37 |
| HMARL + SAGATx | 1.026 ± 0.002 | -5.5% (-6.7, -4.4) | 2.4% / 1.4% / 0.2% | 0.004% | 74.6 | 4.45 |
| HMARL + Persistence | 1.076 ± 0.002 | -0.7% (-1.3, -0.1) | 3.6% / 1.6% / 0.3% | 0.014% | 77.6 | 4.49 |
| Flat RL + SAGATx | 1.022 ± 0.002 | -5.9% (-7.0, -4.8) | 2.2% / 1.2% / 0.2% | 0.005% | 74.7 | 4.44 |
<!-- orchestration:end -->

![Cost against the reactive rule](results/orchestration_cost.png)

![SLA violations against cores](results/sla_vs_cores.png)

![Busiest day](results/busiest_day.png)

### When does forecasting pay?

Cost when replicas take longer to become ready (1 bin = 10 min; every rule re-tuned for each delay):

<!-- delay:start -->
| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|
| 1 bin | 1.030 | 1.337 | 1.035 | 1.007 | 0.974 |
| 2 bins | 1.084 | 1.344 | 1.089 | 1.025 | 0.981 |
| 3 bins | 1.147 | 1.351 | 1.134 | 1.057 | 0.993 |
| 4 bins | 1.200 | 1.363 | 1.188 | 1.080 | 1.003 |
<!-- delay:end -->

## Run it

```bash
python -m venv venv && source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt

python -m data.make_data          # synthetic traffic, 63 days x 100 cells x 3 slices
python -m data.preprocess
python train_forecaster.py        # 4 models x 3 seeds
python train_hmarl.py             # 3 variants x 5 seeds
python evaluate.py                # tables, figures, results/metrics.json
python -m pytest -q
```

`train_forecaster.py` uses an NVIDIA GPU automatically when PyTorch was installed with CUDA, and falls back to the CPU otherwise (`--device cpu` or `prediction.device` in `config.yaml` overrides this). For a GPU, install the CUDA build of PyTorch **before** `requirements.txt`; Windows steps are in [docs/WINDOWS_GPU.md](docs/WINDOWS_GPU.md). `train_hmarl.py` and `evaluate.py` always run on the CPU, because the simulator is NumPy. GPU and CPU runs give slightly different numbers, so use one machine for every figure in a paper.

On two CPU cores this takes roughly 1.5 to 2 hours in total. `evaluate.py` needs every model; for a quick trial, shorten the two `seeds` lists, `epochs` and `updates` in `config.yaml`.

### Real data

Download the Telecom Italia *SMS, Call, Internet – MI* files from [Harvard Dataverse](https://doi.org/10.7910/DVN/EGZHFV), then:

put the daily `.txt` files in `data/raw/milan/` and run everything with `config_milan.yaml`:

```bash
export SFC_CONFIG=config_milan.yaml            # PowerShell: $env:SFC_CONFIG = "config_milan.yaml"
python -m data.make_data --real data/raw/milan  # a folder, files or a wildcard pattern
python -m data.preprocess
python train_forecaster.py
python train_hmarl.py
python evaluate.py
```

`config_milan.yaml` is set up for 1 Nov to 10 Dec 2013 (40 days), split into whole days: forecaster training 1–19 Nov, validation 20–24 Nov, controller training 25 Nov–2 Dec, test 3–10 Dec. Every period contains a weekend. Checkpoints and results go to `checkpoints_milan/` and `results_milan/` (tables in `results_milan/tables.md`), so the synthetic results and the README tables are not overwritten.

The loader reads each file in chunks and keeps only the 10 × 10 window of squares starting at `real_top_left` (row 45, column 45, near the grid centre), so memory stays under a few hundred MB. It sums the country-code rows, treats blank fields as zero, accepts a header line, and fills 10-minute bins with no records at all by linear interpolation, reporting how many. Internet, calls and SMS stand in for eMBB, URLLC and mMTC; that mapping is a proxy, since the data predates 5G.

Calendar notes for the test week: 7 Dec (Sant'Ambrogio, Milan's patron saint) and 8 Dec (Immaculate Conception) are holidays, but both fall on the weekend in 2013. 1 Nov (All Saints) is a holiday on a Friday inside the training period. The loader and the whole pipeline were checked on 40 days of generated files in the published format, **not on the real download**.

## How it works

**SAGATx** (`models/sagatx/model.py`, 33k parameters). Temporal attention over 2 h of history, then two rounds of graph attention over the 8 neighbouring cells and cross-slice attention. It corrects a linear autoregression and outputs a mean and variance for the next six bins.

**Simulator** (`models/hmarl/sfc_env.py`). Four sites, each with 6 servers of 20 cores. Each slice runs a three-VNF chain. Replicas occupy cores immediately but serve only after a provisioning delay of 2 bins. Latency follows an M/M/1-style 1/(1 − utilisation) curve plus server hops and interference on crowded servers. Traffic is served or counted as lost; no action can remove it.

**Controllers** (`models/baselines/controllers.py`). Replicas = ⌈(forecast + k·σ) / (u·ρmax)⌉, with k, u, priority and placement tuned on a separate 14-day period.

**HMARL** (`models/hmarl/agents.py`). PPO with an hourly site agent and three slice agents that hold each choice for 30 minutes. Rewards are the cost saved against the tuned rule running on identical traffic.

**Data split:** 28 days train forecaster → 7 validate it → 14 tune rules and train agents → 14 test.

## Limitations

- Synthetic traffic and a simulated cluster; no real VNFs or packets.
- The cost weights are assumptions. They set how much a violation is worth in cores, so results should be reported with them.
- Sites do not share load, and there is no live migration; consolidation happens only as replicas are drained.
- Latency is an average per bin, not a tail percentile, which matters for real URLLC guarantees.
- RL seeds share one SAGATx checkpoint (seed 0) and one traffic trace.

## Layout

```
config.yaml               all settings
data/make_data.py         synthetic generator, Telecom Italia loader
data/preprocess.py        leak-free split and normalisation
models/sagatx/model.py    SAGATx
models/hmarl/             simulator and agents
models/baselines/         reference forecasters and rule controllers
train_forecaster.py  train_hmarl.py  evaluate.py
tests/                    simulator, leakage, graph-attention and loader checks
docs/AUDIT.md             problems found in the first version, with evidence
```
