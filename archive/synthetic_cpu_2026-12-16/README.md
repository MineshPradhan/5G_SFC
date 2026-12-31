# 5G-PredictSFC

Multi-slice 5G traffic forecasting (**SAGATx**) and forecast-driven service function chain (SFC) scaling with hierarchical multi-agent RL (**HMARL**), evaluated in a trace-driven NFV simulator.

**Question:** if an edge site can see eMBB, URLLC and mMTC demand coming, how much cheaper and more reliable is it than one that reacts?

```
 traffic history ──► SAGATx ──► mean + uncertainty per slice, 1 h ahead
                                        │
 edge-site state ──► tuned rule ──► replica target ──► worker agents (+0..2, every 30 min)
                     meta agent (hourly): slice priority, pack or spread ──► SFC simulator ──► next bin
```

> **Scope.** Results are given for **synthetic** traffic and for **real Telecom Italia Milan** traffic (Nov–Dec 2013). The synthetic crowd events spread from cell to cell, which favours spatial models by construction; the Milan results are the ones to trust for real networks. What changed from the first version, and why its headline figures were withdrawn, is in [docs/AUDIT.md](docs/AUDIT.md).

## Summary across both datasets

| | Synthetic | Milan (real) |
|:--|:--|:--|
| SAGATx rule vs tuned reactive rule | −5.4% (95% CI −6.7, −4.2) | −5.9% (−9.2, −3.3) |
| Share of the perfect-forecast saving | 56% | 50% |
| Linear AR rule vs reactive | −0.2% (−1.0, +0.5) | −4.3% (−6.7, −2.5) |
| SAGATx forecast error vs best simple baseline | 7% lower | equal |
| Graph / cross-slice attention | help (7% / 3% lower error) | no measurable effect |
| HMARL vs the SAGATx rule it builds on | 0.0% (−0.4, +0.5) | +4.6% worse (+1.3, +7.8) |

- **Looking ahead pays on both datasets,** and more as provisioning gets slower.
- **On real data, SAGATx does no better than linear AR** in forecast error or cost (cost difference 1.6%, CI −0.8 to +3.8). Its attention layers help only on the synthetic data, which was built to reward them.
- **RL never beats the tuned rule,** and the hierarchy never beats the flat variant. On Milan both RL variants cost more than the rule.
- **The rule needs per-slice headroom.** With a coarser tuner the SAGATx rule lost to the reactive rule on Milan; see [Tuning sensitivity](#tuning-sensitivity).

## Results on synthetic traffic

Test period: the last 14 days, 4 edge sites, never used for training or tuning. Regenerate with `python evaluate.py`, which also rewrites these tables.

**What the results support**

- **Forecasting pays.** Feeding SAGATx into the rule cuts cost by 5.4% against an equally tuned reactive rule, about 56% of what a perfect forecast would save. SLA violations fall from 2.1% to 1.4% of slice-bins while using fewer cores.
- **It pays more when provisioning is slow:** 2% with a 10-minute delay, 10% with 40 minutes.
- **Graph attention matters on this data.** Removing it raises forecast error by 7%, back to GRU level. Cross-slice attention adds less (3%).
- **A better average error is not enough.** Linear AR beats persistence clearly per cell, yet gives no cost saving (−0.2%, CI −1.0 to +0.5).

**What they do not support**

- **RL adds nothing to a well-tuned rule.** HMARL matches the SAGATx rule (0.0%, 95% CI −0.4 to +0.5), and so does the flat variant (+0.2%, −0.3 to +0.6). The hierarchy does not help.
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
| Reactive rule (persistence) | 1.084 | baseline | 3.9% / 2.0% / 0.3% | 0.016% | 77.3 | 4.47 |
| Scheduled rule (climatology) | 1.346 | +24.5% (+20.4, +28.9) | 7.0% / 4.6% / 2.1% | 0.214% | 85.0 | 5.71 |
| Proactive rule (linear AR) | 1.082 | -0.2% (-1.0, +0.5) | 5.1% / 2.0% / 0.5% | 0.037% | 75.6 | 4.48 |
| Proactive rule (SAGATx) | 1.027 | -5.4% (-6.7, -4.2) | 2.4% / 1.5% / 0.2% | 0.004% | 74.7 | 4.41 |
| Oracle rule (true future) | 0.981 | -9.7% (-10.9, -8.6) | 1.5% / 1.3% / 0.1% | 0.002% | 71.7 | 4.37 |
| HMARL + SAGATx | 1.028 ± 0.001 | -5.4% (-6.5, -4.2) | 3.0% / 1.1% / 0.3% | 0.006% | 74.8 | 4.42 |
| HMARL + Persistence | 1.078 ± 0.002 | -0.5% (-1.2, +0.1) | 3.3% / 1.8% / 0.4% | 0.014% | 77.7 | 4.49 |
| Flat RL + SAGATx | 1.029 ± 0.001 | -5.3% (-6.3, -4.2) | 3.3% / 1.0% / 0.2% | 0.006% | 74.9 | 4.44 |
<!-- orchestration:end -->

![Cost against the reactive rule](results/orchestration_cost.png)

![SLA violations against cores](results/sla_vs_cores.png)

![Busiest day](results/busiest_day.png)

### When does forecasting pay?

Cost when replicas take longer to become ready (1 bin = 10 min; every rule re-tuned for each delay):

<!-- delay:start -->
| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|
| 1 bin | 1.029 | 1.342 | 1.034 | 1.008 | 0.974 |
| 2 bins | 1.084 | 1.346 | 1.082 | 1.027 | 0.981 |
| 3 bins | 1.146 | 1.354 | 1.135 | 1.054 | 0.993 |
| 4 bins | 1.201 | 1.360 | 1.183 | 1.081 | 1.003 |
<!-- delay:end -->

## Results on real Milan traffic

Telecom Italia *SMS, Call, Internet – MI*, 1 Nov to 10 Dec 2013, a 10 × 10 window of central Milan. Internet, calls and SMS stand in for eMBB, URLLC and mMTC. All 5,760 ten-minute bins have records, so none needed interpolation; 2.1% of values are zero. Test period: 3–10 Dec (8 days), never used for training or tuning. Same models, simulator, cost weights and tuning procedure as above. Figures and raw numbers are in `results_milan/`. These tables are copied from `results_milan/tables.md` by hand, so `evaluate.py` does not refresh them.

**What the results support**

- **Forecasting pays on real traffic too.** The SAGATx rule cuts cost by 5.9% against the tuned reactive rule (95% CI −9.2 to −3.3), half of the 11.8% a perfect forecast would save. It also uses the fewest cores of any real rule and loses the least traffic.
- **It pays more when provisioning is slow:** 5% with a 10-minute delay, 15% with 40 minutes.
- **A simple linear forecast does almost as well.** The linear AR rule saves 4.3% (−6.7 to −2.5). Its cost differs from the SAGATx rule's by 1.6% (CI −0.8 to +3.8), which is not significant, and the two have the same forecast error.

**What they do not support**

- **SAGATx's attention layers.** Removing graph attention (0.2203) or cross-slice attention (0.2201) does not raise the error of the full model (0.2208). Linear AR matches it (0.2210). The spatial gain seen on synthetic data does not carry over.
- **RL.** HMARL costs 4.6% more than the SAGATx rule it builds on (CI +1.3 to +7.8), and flat RL 2.8% more (−1.3 to +6.5). Workers can only add 0–2 replicas to the rule's target, so once the rule has the right headroom there is little left for them to gain.
- **Fewer URLLC violations.** The SAGATx rule has more URLLC violations than the reactive rule (12.9% against 7.5%) but far fewer eMBB and mMTC violations. The cost weights decide that trade, and they are assumptions.

| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |
|:--|--:|--:|--:|--:|--:|--:|
| Persistence | 0.317 | 0.257 | 0.371 | 0.3152 | 1.010 | – |
| Seasonal naive (1 week) | 0.383 | 0.212 | 0.389 | 0.3282 | 1.268 | – |
| Climatology | 0.305 | 0.191 | 0.292 | 0.2628 | 1.441 | – |
| Linear AR | 0.239 | 0.158 | 0.265 | 0.2210 | 1.089 | – |
| Linear AR + neighbours | 0.241 | 0.157 | 0.267 | 0.2217 | 1.123 | – |
| GRU | 0.248 | 0.159 | 0.266 | 0.2244 ± 0.0008 | 1.164 | 92% |
| SAGATx | 0.247 | 0.153 | 0.262 | 0.2208 ± 0.0003 | 1.133 | 93% |
| SAGATx w/o graph | 0.245 | 0.154 | 0.262 | 0.2203 ± 0.0006 | 1.122 | 93% |
| SAGATx w/o cross-slice | 0.244 | 0.154 | 0.263 | 0.2201 ± 0.0004 | 1.136 | 93% |

| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 1.408 | baseline | 10.9% / 7.5% / 12.3% | 0.311% | 81.9 | 4.60 |
| Scheduled rule (climatology) | 1.387 | -1.6% (-3.2, -0.0) | 10.6% / 8.7% / 2.7% | 0.224% | 81.7 | 4.73 |
| Proactive rule (linear AR) | 1.349 | -4.3% (-6.7, -2.5) | 8.8% / 9.0% / 10.1% | 0.131% | 78.3 | 4.60 |
| Proactive rule (SAGATx) | 1.328 | -5.9% (-9.2, -3.3) | 3.9% / 12.9% / 6.8% | 0.084% | 75.7 | 4.51 |
| Oracle rule (true future) | 1.246 | -11.8% (-16.1, -8.6) | 7.3% / 8.8% / 6.7% | 0.081% | 72.8 | 4.42 |
| HMARL + SAGATx | 1.383 ± 0.012 | -1.5% (-6.9, +2.5) | 3.7% / 15.9% / 4.1% | 0.060% | 76.5 | 4.56 |
| HMARL + Persistence | 1.480 ± 0.029 | +5.5% (+2.0, +8.7) | 6.8% / 15.8% / 4.6% | 0.073% | 82.4 | 4.65 |
| Flat RL + SAGATx | 1.369 ± 0.025 | -3.2% (-8.2, +0.9) | 2.6% / 16.1% / 2.1% | 0.070% | 76.4 | 4.54 |

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|
| 1 bin | 1.364 | 1.370 | 1.282 | 1.300 | 1.223 |
| 2 bins | 1.408 | 1.387 | 1.349 | 1.328 | 1.246 |
| 3 bins | 1.514 | 1.395 | 1.367 | 1.343 | 1.259 |
| 4 bins | 1.590 | 1.404 | 1.408 | 1.350 | 1.272 |

## Tuning sensitivity

How the rule is tuned changes the conclusions on Milan, so both versions are reported. The **coarse** tuner gave all three slices the same safety margin k (−1 to 4) and utilisation target u (0.8 to 1.0) during the search. The **current** tuner widens the ranges (k −2 to 8, u 0.6 to 1.0) and then tunes each slice in turn with the others held fixed. Both choose settings on the controller-training period only. Test cost:

| | Synthetic, coarse | Synthetic, current | Milan, coarse | Milan, current |
|:--|--:|--:|--:|--:|
| Reactive rule | 1.084 | 1.084 | 1.399 | 1.408 |
| Linear AR rule | 1.089 | 1.082 | 1.337 | 1.349 |
| SAGATx rule | 1.025 | 1.027 | **1.440** | **1.328** |
| Oracle rule | 0.981 | 0.981 | 1.246 | 1.246 |
| HMARL + SAGATx | 1.026 | 1.028 | 1.377 | 1.383 |

- **Synthetic results barely move.**
- **On Milan the coarse tuner made SAGATx lose to the reactive rule** (+3.8%). SAGATx's URLLC uncertainty is narrow, so k·σ buys little headroom. Yet most URLLC violations come from latency on crowded servers, which no forecast sees. Once URLLC alone may keep extra headroom (u = 0.8 with the others near 1.0), the SAGATx rule becomes the cheapest. Slice priority and forecast bias were checked and ruled out.
- **More tuning freedom over-fits the 8-day Milan tuning period.** The reactive rule got slightly worse on test (1.399 → 1.408). An even wider range (u 0.5 to 1.1) made it worse still (1.427), so that range was not used. Compare absolute costs as well as "vs reactive" percentages.
- The synthetic "coarse" column was produced on a different machine, from the original zip. Its forecast errors match this PC's to every printed digit.
- Coarse-tuner outputs are kept in `archive/original_tuner/`.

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

On a CPU the synthetic pipeline takes about 3.5 hours: 30 min forecasters, 55 min agents, 2 h evaluation (the delay study re-tunes every rule four times). Milan takes about 1.5 hours after the forecasters. `evaluate.py` needs every model; for a quick trial, shorten the two `seeds` lists, `epochs` and `updates` in `config.yaml`.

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

Calendar notes for the test week: 7 Dec (Sant'Ambrogio, Milan's patron saint) and 8 Dec (Immaculate Conception) are holidays, but both fall on the weekend in 2013. 1 Nov (All Saints) is a holiday on a Friday inside the training period. The results above come from the real download.

## How it works

**SAGATx** (`models/sagatx/model.py`, 33k parameters). Temporal attention over 2 h of history, then two rounds of graph attention over the 8 neighbouring cells and cross-slice attention. It corrects a linear autoregression and outputs a mean and variance for the next six bins.

**Simulator** (`models/hmarl/sfc_env.py`). Four sites, each with 6 servers of 20 cores. Each slice runs a three-VNF chain. Replicas occupy cores immediately but serve only after a provisioning delay of 2 bins. Latency follows an M/M/1-style 1/(1 − utilisation) curve plus server hops and interference on crowded servers. Traffic is served or counted as lost; no action can remove it.

**Controllers** (`models/baselines/controllers.py`). Replicas = ⌈(forecast + k·σ) / (u·ρmax)⌉. Per slice, k (−2 to 8) and u (0.6 to 1.0) are tuned, along with slice priority and placement, on the controller-training period (14 days synthetic, 8 days Milan). The search has three steps: a coarse pass with all slices sharing one (k, u), then placement and priority, then each slice refined in turn with the others held fixed. k·σ covers forecast error; a low u keeps flat headroom for latency the forecast cannot see, such as interference on crowded servers.

**HMARL** (`models/hmarl/agents.py`). PPO with an hourly site agent and three slice agents that hold each choice for 30 minutes. Rewards are the cost saved against the tuned rule running on identical traffic.

**Data split:** synthetic 28 days train forecaster → 7 validate it → 14 tune rules and train agents → 14 test. Milan 19 → 5 → 8 → 8.

## Limitations

- A simulated cluster; no real VNFs or packets. The Milan traffic is real but predates 5G, and its slices are proxies.
- Milan covers one 10 × 10 window and tests on 8 days, so its intervals are wide. Its 8-day tuning period is short enough for the tuner to over-fit (see [Tuning sensitivity](#tuning-sensitivity)).
- RL workers can only add replicas (+0 to +2) to the rule's target, never remove them.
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
config_milan.yaml         settings for the real Milan data (outputs in checkpoints_milan/, results_milan/)
archive/original_tuner/   results and RL checkpoints from the coarse tuner, for the sensitivity table
```
