# Does traffic forecasting pay for SFC autoscaling? An equally tuned evaluation

**5G-PredictSFC** asks a narrow question: if an edge site can see eMBB, URLLC and mMTC demand coming, how much cheaper is it to run its service function chains (SFCs) than one that only reacts, once **every controller is tuned the same way**? Many papers compare a forecasting autoscaler with a reactive rule that was never tuned, or with an RL agent tuned far more carefully than its rivals. Here one controller, `replicas = ⌈(forecast + k·σ) / (u·ρmax)⌉`, is tuned per slice on the same days for every forecast. The forecast is the only thing that changes, so the cost difference is the value of the forecast.

```
 traffic history ──► forecaster ──► mean + uncertainty per slice, 1 h ahead
                     (persistence, linear AR, quantile net, STGCN, Graph WaveNet, DCRNN, SAGATx, oracle)
                                        │
 edge-site state ──► tuned rule ──► replica target ──► optional RL agents (HMARL, flat RL)
                                                    ──► trace-driven SFC simulator ──► cost
```

> **Data.** Synthetic traffic (crowd events that spread from cell to cell, which favours spatial models by construction), and the real **Telecom Italia Milan** release, 1 Nov 2013 – 1 Jan 2014, on the main 10 × 10 window and **eight more windows** around it, and a second real city, **Telecom Italia Trentino** (same dates, Trento city window); see [Second dataset](#second-dataset-trentino). What changed from the first version, and why its headline figures were withdrawn, is in [docs/AUDIT.md](docs/AUDIT.md).

## Answer in brief

| | Synthetic | Milan, main window | Milan, 9 windows pooled | Trentino |
|:--|:--|:--|:--|:--|
| SAGATx rule vs tuned reactive rule | −5.4% (CI −6.7, −4.2) | −5.8% (−9.7, −2.3) | −6.1% (−8.0, −4.3) | −11.3% (−14.8, −8.2) |
| Best forecast rule vs tuned reactive rule | −6.1% (DCRNN, −7.3, −4.9) | −5.8% (SAGATx) | −6.1% (SAGATx) | −11.3% (SAGATx) |
| SAGATx rule vs linear AR rule | −5.2% (−6.5, −3.9) | −2.3% (−5.3, −0.1) | −3.2% (−4.6, −1.9) | −3.1% (−6.0, −0.9) |
| Share of the perfect-forecast saving (SAGATx) | 56% | 36% | 32% | 55% |
| SAGATx rule over the holidays (24 Dec–1 Jan) | – | −4.7% (−9.1, 0.0) | −5.4% (−8.2, −2.8) | −12.7% (−16.6, −8.5) |
| RL (HMARL) on top of the SAGATx rule | −0.2% (−0.7, +0.3) | −1.1% (−3.3, +0.8) | not run | −0.1% (−0.3, +0.1) |

Every rule here is tuned with the **re-checked tuner** adopted on 18 Dec 2026 (placement re-chosen after the per-slice refinement; see [Where the Trentino RL gain comes from](#where-the-trentino-rl-gain-comes-from)). Results from the earlier tuner are in `archive/original_tuner_2026-12-18/`.

1. **Forecasting pays, modestly: 5–11% of total cost** against an equally tuned reactive rule, in both cities and on synthetic data, a third to a half of what a perfect forecast would save, and more when replicas are slow to start (Milan: −19% at a 40-minute provisioning delay, +0.5% at 10 minutes).
2. **Average forecast error does not decide the cost.** On synthetic data the three spatio-temporal GNN baselines forecast as well as SAGATx and their rules are as cheap. On Milan they lose their saving over Christmas and New Year, a shift no training period contains, while SAGATx keeps most of it; on Trentino only Graph WaveNet keeps a significant holiday saving (−8.3%), against SAGATx's −12.7%. Linear AR beats persistence on error but not on cost in several settings.
3. **The result holds across space and cost assumptions.** The SAGATx rule is significantly cheaper than the reactive rule in all nine Milan windows, and cheaper (point estimate) in all 12 cost and SLA settings tried on Milan and in 11 of 12 on Trentino. Its edge shrinks as URLLC violations get more expensive on Milan, or cheaper on Trentino, because most URLLC violations come from crowded servers, which no forecast sees.
4. **RL adds nothing to a well-tuned rule; it does repair a badly tuned one.** HMARL and a flat RL variant are within 1.5% of the tuned SAGATx rule on all three datasets, none of it significant. On top of the weak reactive rule HMARL helps (Milan −4.2%, Trentino −3.8%). With the earlier tuner, HMARL looked 4.7% cheaper than the SAGATx rule on Trentino; that turned out to be a placement choice the tuner had missed, which the re-checked tuner now makes ([details](#where-the-trentino-rl-gain-comes-from)).
5. **A quantile forecaster tuned for cost is no improvement.** The cost-aware rule (pinball loss, quantile level chosen per slice on the tuning period) costs 2–5% more than the SAGATx rule on every dataset (synthetic +2.4%, Milan +4.5%, Trentino +2.1%; all intervals above zero).

The sections below give every number with its 95% interval (paired bootstrap over whole test days).

## Results on synthetic traffic

Test period: the last 14 days, 4 edge sites, never used for training or tuning. Regenerate with `python evaluate.py`, which also rewrites these tables.

- **Every learned spatio-temporal forecaster pays.** SAGATx, STGCN, Graph WaveNet and DCRNN all cut cost by 5–6% against the tuned reactive rule; DCRNN is the cheapest (−0.7% against SAGATx, CI −1.3 to −0.1). The synthetic surges spread between cells by construction, so any graph model does well here.
- **Linear AR gives no saving** (−0.2%, CI −1.0 to +0.5) although its error is 22% below persistence's.
- **Graph attention matters on this data:** removing it from SAGATx raises the error by 7%, to GRU level.
- **RL adds nothing to the SAGATx rule** (HMARL −0.2%, CI −0.7 to +0.3; flat RL −0.1%). On top of the reactive rule HMARL saves 0.6% (CI −1.4 to 0.0).
- **The re-checked tuner changes nothing here:** every synthetic rule already packed, and all rule rows are identical to the earlier run.

### Forecasting

Error in units of each cell's training standard deviation, averaged over the next hour. "Surges" are bins more than one standard deviation above the usual level. Neural models: 3 seeds. SAGATx trains for up to 12 epochs; the baselines get up to 30 with more patience, so none is under-trained.

<!-- forecast:start -->
| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |
|:--|--:|--:|--:|--:|--:|--:|
| Persistence | 0.376 | 0.433 | 0.566 | 0.4583 | 0.909 | – |
| Seasonal naive (1 week) | 0.588 | 0.598 | 0.709 | 0.6317 | 1.597 | – |
| Climatology | 0.410 | 0.419 | 0.502 | 0.4435 | 1.621 | – |
| Linear AR | 0.293 | 0.337 | 0.448 | 0.3593 | 1.028 | – |
| Linear AR + neighbours | 0.280 | 0.324 | 0.443 | 0.3492 | 0.934 | – |
| GRU | 0.291 | 0.322 | 0.435 | 0.3496 ± 0.0021 | 0.917 | 90% |
| SAGATx | 0.255 | 0.294 | 0.425 | 0.3247 ± 0.0017 | 0.739 | 91% |
| SAGATx w/o graph | 0.290 | 0.319 | 0.434 | 0.3478 ± 0.0010 | 0.889 | 91% |
| SAGATx w/o cross-slice | 0.260 | 0.304 | 0.437 | 0.3336 ± 0.0020 | 0.805 | 91% |
| STGCN | 0.249 | 0.290 | 0.426 | 0.3220 ± 0.0022 | 0.703 | 91% |
| Graph WaveNet | 0.255 | 0.292 | 0.426 | 0.3244 ± 0.0012 | 0.688 | 91% |
| DCRNN | 0.248 | 0.288 | 0.423 | 0.3198 ± 0.0010 | 0.719 | 91% |
<!-- forecast:end -->

![Forecast error by horizon](results/forecast_error.png)

### Orchestration

Every rule-based row is the same controller, tuned the same way, and differs only in its forecast. Cost combines SLA violations, lost traffic, cores, powered-on servers and replica starts (weights in `config.yaml`). RL rows: 5 seeds.

<!-- orchestration:start -->
| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 1.084 | baseline | 3.9% / 2.0% / 0.3% | 0.016% | 77.3 | 4.47 |
| Scheduled rule (climatology) | 1.346 | +24.5% (+20.3, +28.9) | 7.0% / 4.6% / 2.1% | 0.214% | 85.0 | 5.71 |
| Proactive rule (linear AR) | 1.082 | -0.2% (-1.0, +0.5) | 5.1% / 2.0% / 0.5% | 0.037% | 75.6 | 4.48 |
| Cost-aware rule (quantile) | 1.051 | -3.2% (-4.3, -1.9) | 3.4% / 1.6% / 0.1% | 0.018% | 75.4 | 4.44 |
| Proactive rule (STGCN) | 1.030 | -5.1% (-6.4, -3.7) | 1.9% / 2.2% / 0.2% | 0.003% | 74.0 | 4.45 |
| Proactive rule (Graph WaveNet) | 1.023 | -5.8% (-6.9, -4.5) | 1.8% / 1.8% / 0.2% | 0.006% | 74.1 | 4.46 |
| Proactive rule (DCRNN) | 1.019 | -6.1% (-7.3, -4.9) | 1.6% / 1.9% / 0.1% | 0.003% | 73.8 | 4.44 |
| Proactive rule (SAGATx) | 1.027 | -5.4% (-6.7, -4.2) | 2.8% / 1.7% / 0.1% | 0.004% | 73.9 | 4.42 |
| Oracle rule (true future) | 0.981 | -9.7% (-10.8, -8.6) | 1.5% / 1.3% / 0.1% | 0.002% | 71.7 | 4.37 |
| HMARL + SAGATx | 1.025 ± 0.002 | -5.6% (-6.9, -4.3) | 3.3% / 1.2% / 0.1% | 0.007% | 74.1 | 4.45 |
| HMARL + Persistence | 1.077 ± 0.001 | -0.6% (-1.4, +0.0) | 3.3% / 1.7% / 0.3% | 0.013% | 77.5 | 4.50 |
| Flat RL + SAGATx | 1.026 ± 0.001 | -5.6% (-6.7, -4.4) | 3.4% / 1.2% / 0.1% | 0.004% | 74.1 | 4.43 |
<!-- orchestration:end -->

![Cost against the reactive rule](results/orchestration_cost.png)

![SLA violations against cores](results/sla_vs_cores.png)

### When does forecasting pay?

Cost when replicas take longer to become ready (1 bin = 10 min; every rule re-tuned for each delay):

<!-- delay:start -->
| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|
| 1 bin | 1.029 | 1.342 | 1.034 | 1.008 | 0.974 |
| 2 bins | 1.084 | 1.346 | 1.082 | 1.027 | 0.981 |
| 3 bins | 1.148 | 1.354 | 1.135 | 1.053 | 0.993 |
| 4 bins | 1.201 | 1.360 | 1.183 | 1.081 | 1.003 |
<!-- delay:end -->

## Results on real Milan traffic

Telecom Italia *SMS, Call, Internet – MI*, the whole release: 1 Nov 2013 to 1 Jan 2014 (62 days). Internet, calls and SMS stand in for eMBB, URLLC and mMTC. Split in whole days: forecaster training 1 Nov–3 Dec (33 days), validation 4–10 Dec, rule tuning and agent training 11–18 Dec, **test 19 Dec–1 Jan (14 days)**. The test period contains Christmas and New Year, when traffic falls to about half its usual level, and no earlier period contains a holiday like it, so the days before and from 24 Dec are also scored separately. These tables come from `results_milan/tables.md`.

### Main window (central Milan, rows and columns 45–54)

- **SAGATx is the best forecaster and the cheapest real rule:** −5.8% against the reactive rule (CI −9.7 to −2.3) and −2.3% against linear AR (−5.3 to −0.1). The re-checked tuner moved it from −6.4%: its extra refinement pass slightly over-fits the 8 tuning days here (+0.7%, CI −0.2 to +1.6, not significant).
- **The GNN baselines forecast well before the holidays but not during them.** Before 24 Dec the STGCN, Graph WaveNet and DCRNN rules save 5–7%, like SAGATx (−6.8%). From 24 Dec their saving turns into a loss (+6% to +28%) while SAGATx keeps −4.7%. Over the whole test they cost 6–17% more than the SAGATx rule. SAGATx corrects a linear autoregression rather than predicting the level from scratch, which seems to make it degrade gracefully when the level shifts.
- **Graph attention helps in this dense window:** removing it raises the error by 4% (cross-slice attention: 1%). Off the centre this does not hold; see the windows below.
- **RL helps a weak rule only.** HMARL on the reactive rule saves 4.2% (CI −7.2 to −1.2); on the SAGATx rule it saves 1.1%, which is not significant (−3.3 to +0.8; flat RL −1.5%, −3.7 to +0.4).
- **Every proactive rule trades URLLC violations for cores:** SAGATx has 4.0% URLLC violations against the reactive rule's 1.7%, with 10% fewer cores. The cost weights decide that trade; see [Sensitivity](#sensitivity-to-cost-weights-and-a-tail-latency-sla).

| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |
|:--|--:|--:|--:|--:|--:|--:|
| Persistence | 0.182 | 0.206 | 0.314 | 0.2340 | 0.973 | – |
| Seasonal naive (1 week) | 0.716 | 0.469 | 0.538 | 0.5743 | 1.197 | – |
| Climatology | 0.962 | 0.463 | 0.528 | 0.6513 | 1.610 | – |
| Linear AR | 0.294 | 0.198 | 0.299 | 0.2638 | 1.077 | – |
| Linear AR + neighbours | 0.242 | 0.182 | 0.286 | 0.2370 | 1.082 | – |
| GRU | 0.260 | 0.178 | 0.269 | 0.2356 ± 0.0027 | 1.270 | 92% |
| SAGATx | 0.207 | 0.157 | 0.253 | 0.2056 ± 0.0014 | 1.136 | 91% |
| SAGATx w/o graph | 0.227 | 0.159 | 0.253 | 0.2131 ± 0.0014 | 1.153 | 92% |
| SAGATx w/o cross-slice | 0.206 | 0.160 | 0.258 | 0.2079 ± 0.0013 | 1.130 | 91% |
| STGCN | 0.264 | 0.204 | 0.291 | 0.2530 ± 0.0072 | 1.446 | 82% |
| Graph WaveNet | 0.223 | 0.159 | 0.267 | 0.2162 ± 0.0068 | 1.271 | 87% |
| DCRNN | 0.253 | 0.164 | 0.262 | 0.2263 ± 0.0042 | 1.261 | 88% |

| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 0.939 | baseline | 3.7% / 1.7% / 9.6% | 0.220% | 60.9 | 3.71 |
| Scheduled rule (climatology) | 1.189 | +21.9% (+8.7, +40.6) | 2.0% / 2.1% / 8.2% | 0.342% | 81.4 | 4.70 |
| Proactive rule (linear AR) | 0.921 | -3.6% (-8.2, +1.8) | 1.5% / 6.1% / 6.4% | 0.146% | 55.4 | 3.53 |
| Cost-aware rule (quantile) | 0.934 | -1.6% (-5.7, +3.2) | 0.8% / 5.5% / 13.1% | 0.290% | 54.6 | 3.48 |
| Proactive rule (STGCN) | 1.073 | +10.5% (+0.2, +24.5) | 2.8% / 8.5% / 19.8% | 0.752% | 53.2 | 3.38 |
| Proactive rule (Graph WaveNet) | 0.946 | -0.1% (-5.6, +6.2) | 0.6% / 6.5% / 12.0% | 0.299% | 54.4 | 3.49 |
| Proactive rule (DCRNN) | 0.946 | -0.5% (-6.3, +7.0) | 1.6% / 5.0% / 14.9% | 0.387% | 54.3 | 3.46 |
| Proactive rule (SAGATx) | 0.892 | -5.8% (-9.7, -2.3) | 1.1% / 4.0% / 11.6% | 0.214% | 54.6 | 3.50 |
| Oracle rule (true future) | 0.779 | -16.3% (-21.0, -11.6) | 2.1% / 3.2% / 0.8% | 0.008% | 51.5 | 3.36 |
| HMARL + SAGATx | 0.882 ± 0.005 | -6.8% (-10.5, -3.3) | 1.2% / 4.8% / 4.5% | 0.101% | 55.8 | 3.54 |
| HMARL + Persistence | 0.901 ± 0.002 | -4.2% (-7.2, -1.2) | 1.2% / 3.9% / 4.3% | 0.068% | 59.2 | 3.64 |
| Flat RL + SAGATx | 0.879 ± 0.003 | -7.2% (-11.2, -3.3) | 1.2% / 4.6% / 4.4% | 0.099% | 56.0 | 3.54 |

Before and during the holidays (cost change against the reactive rule on the same days; only 5 pre-holiday days, so those intervals are wide):

| Strategy | Before holidays (19 Dec–23 Dec): vs reactive | Holidays (24 Dec–01 Jan): vs reactive |
|:--|--:|--:|
| Reactive rule (persistence) | baseline | baseline |
| Scheduled rule (climatology) | -1.5% (-5.8, +3.7) | +47.4% (+32.9, +63.8) |
| Proactive rule (linear AR) | -8.2% (-14.3, -3.5) | +1.5% (-4.4, +8.4) |
| Cost-aware rule (quantile) | -5.6% (-9.4, -2.5) | +2.7% (-4.1, +9.6) |
| Proactive rule (STGCN) | -5.3% (-11.4, -0.5) | +27.8% (+13.6, +43.9) |
| Proactive rule (Graph WaveNet) | -5.7% (-11.6, -1.2) | +6.0% (-2.6, +13.9) |
| Proactive rule (DCRNN) | -7.4% (-11.3, -4.3) | +7.1% (-2.6, +17.2) |
| Proactive rule (SAGATx) | -6.8% (-13.3, -1.6) | -4.7% (-9.1, +0.0) |
| Oracle rule (true future) | -12.6% (-21.2, -5.8) | -20.4% (-22.0, -18.7) |
| HMARL + SAGATx | -5.6% (-12.2, -0.2) | -8.2% (-11.4, -4.6) |
| HMARL + Persistence | -3.8% (-9.8, +1.3) | -4.7% (-5.5, -3.7) |
| Flat RL + SAGATx | -6.0% (-13.4, +0.1) | -8.6% (-11.6, -5.1) |

Cost when replicas take longer to become ready (every rule re-tuned for each delay):

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|
| 1 bin | 0.840 | 1.214 | 0.891 | 0.844 | 0.759 |
| 2 bins | 0.939 | 1.189 | 0.921 | 0.892 | 0.779 |
| 3 bins | 1.010 | 1.199 | 0.937 | 0.899 | 0.790 |
| 4 bins | 1.159 | 1.220 | 0.960 | 0.942 | 0.809 |

### Nine Milan windows

The whole study was repeated on a 3 × 3 set of 10 × 10 windows, with top-left corners at rows and columns 25, 45 and 65 of the 100 × 100 grid. These windows range from the dense centre (the main window) to suburbs with a tenth of its traffic. Each window has its own forecasters (one seed), tuning and test, with the same split and settings; RL and the delay study were skipped. Pooled intervals resample test days, keeping all windows together. Run with `python run_windows.py`; outputs in `results_windows/`.

- **SAGATx is the only rule that is significantly cheaper than reactive in every window** (9 of 9; pooled −6.1%, CI −8.0 to −4.3), and it beats linear AR pooled (−3.2%, −4.6 to −1.9).
- **The holiday pattern repeats everywhere.** Pooled over the windows, every forecast rule saves 5.4–7.1% before 24 Dec. From 24 Dec only SAGATx (−5.4%) and, more weakly, the cost-aware rule (−2.1%, not significant) keep a saving; STGCN turns into a +4.8% loss.
- **SAGATx has the lowest mean forecast error, but its graph attention is not what makes it robust.** SAGATx without graph attention has the same mean error over the nine windows (0.2758 against 0.2749) and wins as many windows. The graph helps only in the dense centre and on synthetic data. The ablated model's cost was not run.

Pooled cost change:

| Strategy | vs reactive | vs reactive, before holidays | vs reactive, holidays | vs linear AR rule |
|:--|--:|--:|--:|--:|
| Proactive rule (linear AR) | -3.0% (-5.6, -0.1) | -6.2% (-8.3, -4.2) | -0.6% (-4.3, +3.0) | +0.0% (+0.0, +0.0) |
| Cost-aware rule (quantile) | -3.8% (-6.3, -1.0) | -6.0% (-8.1, -4.4) | -2.1% (-6.0, +1.7) | -0.8% (-2.1, +0.2) |
| Proactive rule (STGCN) | +0.4% (-3.5, +5.2) | -5.4% (-7.0, -4.0) | +4.8% (-0.8, +10.5) | +3.5% (+1.3, +5.9) |
| Proactive rule (Graph WaveNet) | -2.4% (-5.5, +1.2) | -6.2% (-8.3, -4.5) | +0.5% (-4.3, +5.0) | +0.6% (-1.3, +2.3) |
| Proactive rule (DCRNN) | -2.9% (-6.3, +0.9) | -6.4% (-8.1, -5.2) | -0.2% (-5.7, +5.1) | +0.1% (-1.6, +1.8) |
| Proactive rule (SAGATx) | -6.1% (-8.0, -4.3) | -7.1% (-9.7, -5.2) | -5.4% (-8.2, -2.8) | -3.2% (-4.6, -1.9) |
| Oracle rule (true future) | -19.0% (-21.2, -16.6) | -16.6% (-21.6, -12.8) | -20.8% (-21.6, -20.0) | -16.5% (-19.9, -13.1) |

Cost change against the reactive rule in each window:

| Strategy | r25c25 | r25c45 | r25c65 | r45c25 | r45c45 | r45c65 | r65c25 | r65c45 | r65c65 | windows cheaper than reactive |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Proactive rule (linear AR) | -2.4% | -1.1% | -4.4% | -6.2% | -3.6% | +2.8% | -5.1% | -2.2% | -3.3% | 4 significant, 8 in total |
| Cost-aware rule (quantile) | -4.6% | -4.1% | -2.7% | -5.8% | -1.6% | -4.4% | -4.7% | -1.1% | -4.4% | 6 significant, 9 in total |
| Proactive rule (STGCN) | -1.4% | -2.3% | -1.3% | -5.2% | +10.5% | +0.3% | +0.5% | +0.9% | +5.7% | 1 significant, 4 in total |
| Proactive rule (Graph WaveNet) | -3.2% | -3.1% | -4.7% | -4.4% | -0.1% | +0.5% | -2.2% | -4.8% | +3.3% | 5 significant, 7 in total |
| Proactive rule (DCRNN) | -3.0% | -4.2% | -1.1% | -6.4% | -0.5% | -1.4% | -2.0% | -5.0% | -2.5% | 4 significant, 9 in total |
| Proactive rule (SAGATx) | -4.5% | -5.6% | -6.9% | -7.8% | -5.8% | -3.5% | -7.2% | -6.4% | -7.5% | 9 significant, 9 in total |
| Oracle rule (true future) | -17.0% | -19.1% | -21.0% | -20.5% | -16.3% | -17.2% | -19.3% | -21.2% | -19.1% | 9 significant, 9 in total |

Forecast error (MAE) in each window (seed 0, except the main window r45c45, which shows the 3-seed mean):

| Forecaster | r25c25 | r25c45 | r25c65 | r45c25 | r45c45 | r45c65 | r65c25 | r65c45 | r65c65 | mean | best in |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Linear AR + neighbours | 0.3661 | 0.3893 | 0.3244 | 0.2614 | 0.2370 | 0.2322 | 0.3297 | 0.3211 | 0.2757 | 0.3041 | 0 |
| GRU | 0.3617 | 0.3757 | 0.3246 | 0.2523 | 0.2356 | 0.2122 | 0.3399 | 0.3057 | 0.2703 | 0.2975 | 0 |
| STGCN | 0.3638 | 0.3849 | 0.3213 | 0.2622 | 0.2530 | 0.2409 | 0.3631 | 0.3060 | 0.2854 | 0.3089 | 0 |
| Graph WaveNet | 0.3425 | 0.3727 | 0.2956 | 0.2628 | 0.2162 | 0.2020 | 0.3225 | 0.2810 | 0.2676 | 0.2847 | 1 |
| DCRNN | 0.3562 | 0.3739 | 0.3224 | 0.2547 | 0.2263 | 0.2096 | 0.3434 | 0.2855 | 0.2729 | 0.2939 | 0 |
| SAGATx | 0.3537 | 0.3597 | 0.2937 | 0.2476 | 0.2056 | 0.1880 | 0.3063 | 0.2710 | 0.2487 | 0.2749 | 4 |
| SAGATx w/o graph | 0.3491 | 0.3569 | 0.2936 | 0.2509 | 0.2131 | 0.1906 | 0.3062 | 0.2703 | 0.2517 | 0.2758 | 4 |
| SAGATx w/o cross-slice | 0.3502 | 0.3606 | 0.2949 | 0.2498 | 0.2079 | 0.1913 | 0.3119 | 0.2705 | 0.2509 | 0.2764 | 0 |
| Persistence | 0.3904 | 0.4059 | 0.3266 | 0.2903 | 0.2340 | 0.2240 | 0.3479 | 0.2917 | 0.2918 | 0.3114 | 0 |

![Cost change in each Milan window](results_windows/windows.png)

### Earlier 40-day Milan run

The first real-data run (16 Dec 2026) used only 1 Nov–10 Dec, with test 3–10 Dec (8 days), RL offsets 0..+2 and everything on the CPU. There the SAGATx rule saved 5.9% against the reactive rule, linear AR 4.3%, and SAGATx and linear AR had the same forecast error. Training length and test period both changed since, so the two runs cannot separate those causes. Outputs are kept in `archive/milan_40day/`; do not mix them with the numbers above.

## Sensitivity to cost weights and a tail-latency SLA

The cost weights are assumptions, so the rules were re-tuned and re-tested under 11 alternatives: URLLC violation weight 0.5–8 (default 2), lost-traffic weight halved and doubled, core and server prices halved and doubled, and a URLLC SLA on the **99th-percentile** latency instead of the mean. Changing a weight changes what "cost" means, so compare rules only within a row. Run with `python sensitivity.py` (25 min on Milan, 8 CPU processes); outputs `sensitivity.md`, `.json` and `.png` in each results folder.

**Tail latency.** Each VNF is an M/M/1 stage, so a chain's sojourn time is a sum of exponentials. Its percentile is approximated by a gamma distribution with the same mean and variance (Wilson–Hilferty), which is within 0.6% of Monte Carlo at p99 (`models/hmarl/sfc_env.py: quantile_factor`, tested in `tests/`). The p99 of the URLLC chain is 2.9 times its mean, so ρmax falls from 0.75 to 0.28 at the same 5 ms bound. That bound is **infeasible** on this cluster: holding it needs about three times the URLLC replicas, which fill servers past 80%, and the resulting interference breaks the bound for every rule, the oracle included (URLLC violated in 95–100% of bins on synthetic data, 51–76% on Milan). The table therefore uses a p99 bound of 10 ms, which every rule can meet.

**Milan (main window).**

| Setting | Linear AR vs reactive | Cost-aware vs reactive | SAGATx vs reactive | Oracle vs reactive | SAGATx vs linear AR |
|:--|--:|--:|--:|--:|--:|
| Default | -3.6% (-8.3, +1.6) | -1.6% (-5.7, +3.1) | -5.8% (-9.7, -2.2) | -16.3% (-21.0, -11.5) | -2.3% (-5.4, -0.0) |
| URLLC violation weight 0.5 (default 2) | +0.3% (-1.8, +3.1) | +0.7% (-2.1, +4.7) | -1.6% (-3.4, +0.7) | -8.9% (-10.6, -7.2) | -1.9% (-3.2, -0.9) |
| URLLC violation weight 1 (default 2) | -0.6% (-3.9, +3.5) | -0.2% (-3.2, +3.4) | -2.8% (-5.3, +0.2) | -11.9% (-13.5, -10.5) | -2.2% (-3.6, -1.2) |
| URLLC violation weight 4 (default 2) | +2.0% (-0.9, +5.8) | +0.4% (-3.1, +4.7) | -2.1% (-4.8, +0.4) | -15.1% (-19.8, -10.5) | -4.1% (-8.0, -0.6) |
| URLLC violation weight 8 (default 2) | +2.9% (-2.3, +9.6) | -1.1% (-7.3, +6.6) | -0.9% (-4.3, +3.0) | -5.1% (-13.0, +3.0) | -3.7% (-6.7, -0.6) |
| Lost-traffic weight 2.5 (default 5) | -2.7% (-7.0, +2.1) | -1.1% (-4.3, +2.8) | -5.1% (-8.5, -2.4) | -15.2% (-19.5, -10.9) | -2.5% (-5.5, -0.3) |
| Lost-traffic weight 10 (default 5) | -1.9% (-6.4, +3.9) | +1.0% (-3.3, +6.9) | -5.5% (-8.4, -2.6) | -15.5% (-19.6, -11.6) | -3.7% (-7.3, -1.0) |
| Core price 0.005 (default 0.01) | -3.9% (-9.3, +3.2) | +1.1% (-4.1, +8.2) | -6.0% (-9.7, -2.1) | -19.5% (-24.6, -14.9) | -2.1% (-6.3, +0.9) |
| Core price 0.02 (default 0.01) | -3.3% (-5.9, -0.3) | -2.6% (-5.3, +0.6) | -6.7% (-8.6, -4.9) | -13.6% (-16.6, -11.0) | -3.5% (-5.7, -1.7) |
| Server price 0.025 (default 0.05) | -8.2% (-12.2, -3.5) | -4.8% (-9.0, +0.1) | -12.7% (-15.9, -9.7) | -21.4% (-26.3, -17.0) | -4.9% (-8.3, -2.3) |
| Server price 0.1 (default 0.05) | -3.8% (-8.1, +0.7) | -2.4% (-6.1, +1.6) | -7.5% (-11.0, -4.2) | -15.2% (-19.8, -10.5) | -3.8% (-6.5, -1.7) |
| URLLC SLA on p99 latency <= 10 ms (default: mean <= 5 ms) | +3.3% (-0.2, +7.9) | -2.1% (-5.1, +0.5) | -4.5% (-7.1, -2.4) | -13.1% (-18.6, -8.9) | -7.5% (-11.4, -4.6) |

![Sensitivity on Milan](results_milan/sensitivity.png)

**Synthetic.**

| Setting | Linear AR vs reactive | Cost-aware vs reactive | SAGATx vs reactive | Oracle vs reactive | SAGATx vs linear AR |
|:--|--:|--:|--:|--:|--:|
| Default | -0.2% (-1.0, +0.5) | -3.2% (-4.3, -1.9) | -5.4% (-6.7, -4.1) | -9.7% (-10.9, -8.6) | -5.2% (-6.5, -3.9) |
| URLLC violation weight 0.5 (default 2) | -0.6% (-1.3, -0.0) | -2.7% (-3.3, -2.1) | -4.4% (-5.1, -3.6) | -7.6% (-8.5, -6.7) | -3.8% (-4.6, -3.0) |
| URLLC violation weight 1 (default 2) | -0.3% (-1.2, +0.5) | -2.9% (-3.7, -2.0) | -5.1% (-6.0, -4.2) | -8.8% (-9.7, -8.0) | -4.7% (-5.9, -3.7) |
| URLLC violation weight 4 (default 2) | +0.8% (-0.7, +2.4) | -4.5% (-5.9, -2.9) | -6.4% (-8.3, -4.4) | -10.0% (-12.0, -7.7) | -7.1% (-8.5, -5.8) |
| URLLC violation weight 8 (default 2) | +0.8% (-0.7, +2.3) | -5.1% (-6.8, -3.6) | -8.0% (-10.4, -5.8) | -11.4% (-13.1, -9.9) | -8.7% (-11.0, -6.4) |
| Lost-traffic weight 2.5 (default 5) | -0.0% (-0.8, +0.8) | -3.6% (-4.6, -2.6) | -5.5% (-6.8, -4.2) | -9.8% (-11.0, -8.6) | -5.5% (-6.6, -4.3) |
| Lost-traffic weight 10 (default 5) | +0.1% (-0.8, +1.0) | -3.1% (-4.3, -1.9) | -5.8% (-7.1, -4.4) | -9.9% (-11.1, -8.8) | -5.8% (-7.3, -4.2) |
| Core price 0.005 (default 0.01) | +0.6% (-0.6, +1.9) | -3.9% (-5.8, -2.2) | -6.5% (-8.7, -4.3) | -11.2% (-13.0, -9.7) | -7.0% (-9.0, -5.1) |
| Core price 0.02 (default 0.01) | -1.4% (-2.2, -0.7) | -3.7% (-4.7, -2.8) | -5.1% (-5.8, -4.5) | -8.8% (-9.5, -8.1) | -3.8% (-4.5, -3.1) |
| Server price 0.025 (default 0.05) | +0.1% (-1.0, +1.1) | -3.6% (-5.0, -2.1) | -6.1% (-7.7, -4.6) | -10.7% (-12.0, -9.4) | -6.2% (-7.5, -4.8) |
| Server price 0.1 (default 0.05) | -0.6% (-1.4, +0.2) | -3.6% (-4.6, -2.5) | -5.2% (-6.2, -4.2) | -8.9% (-9.9, -7.8) | -4.7% (-5.7, -3.6) |
| URLLC SLA on p99 latency <= 10 ms (default: mean <= 5 ms) | -0.5% (-1.5, +0.5) | -3.9% (-4.9, -2.9) | -5.2% (-6.4, -4.1) | -8.3% (-9.4, -7.1) | -4.7% (-5.8, -3.6) |

- **SAGATx stays cheaper than the reactive rule in every Milan setting** (point estimate), and its interval excludes zero in 8 of 12. It is cheaper than linear AR in all 12, significantly in 10. On synthetic data it beats both in all 12.
- **Heavier URLLC weights shrink the saving on Milan** (−0.9% at weight 8), and even the oracle's falls to −5%. URLLC violations there come mostly from latency on crowded servers within a bin, which a demand forecast cannot see; extra headroom bought by any rule fixes them equally.
- **Cheaper servers make forecasting pay more** (−13% on Milan at half the server price): a forecast lets the rule pack replicas onto fewer powered-on servers.
- **With a p99 SLA the ranking holds:** Milan SAGATx −4.5% (CI −7.1 to −2.4), linear AR +3.3%; synthetic SAGATx −5.2%, linear AR −0.5%.

## Second dataset: Trentino

Telecom Italia *SMS, Call, Internet – TN*, the same 62 days and the same split as Milan (test 19 Dec–1 Jan). The province is an irregular grid of 117 × 98 squares, 6,575 of which exist. `make_data` picked the busiest 10 × 10 block whose squares all carry traffic: **rows 39–48, columns 47–56 (Trento city)**, 2.3% zero values. Per square it carries about 40% of the Milan window's internet traffic and 55–70% of its calls and SMS. Everything else (cluster, costs, tuner, seeds) is unchanged. Tables come from `results_trentino/tables.md`.

- **Forecasting pays more here than in Milan:** the SAGATx rule is 11.3% cheaper than the reactive rule (CI −14.8 to −8.2) and 3.1% cheaper than linear AR (−6.0 to −0.9), 55% of what a perfect forecast saves. SAGATx is again the most accurate forecaster (MAE 0.265, Graph WaveNet 0.274) and the cheapest rule; the other forecast rules save 6.5–9.4%.
- **Over the holidays SAGATx keeps its saving** (−12.7%, CI −16.6 to −8.5). The GNN rules no longer turn into a loss as on Milan; Graph WaveNet keeps a significant −8.3%, STGCN and DCRNN (−3.6%, −5.2%) do not.
- **The cost-aware rule is 2.1% dearer than the SAGATx rule** (CI +0.3 to +5.1), as on the other two datasets.
- **RL adds nothing:** HMARL and flat RL are both within 0.1% of the SAGATx rule. With the earlier tuner HMARL was 4.7% cheaper; the section below explains why.
- **Sensitivity:** the SAGATx rule is cheaper than reactive in 11 of 12 settings (10 significant) and cheaper than linear AR in 11 (8 significant). The exception is a URLLC violation weight of 0.5, where it costs 2.2% more (CI +0.2 to +4.7): with cheap violations, the reactive rule's lean provisioning wins. With p99 ≤ 10 ms it saves 4.3% (−7.2 to −2.2).

### Where the Trentino RL gain comes from

This section records why the tuner changed. With the earlier tuner (before 18 Dec 2026, `tune_rule(..., recheck=False)`), HMARL beat the Trentino SAGATx rule by 4.7% (CI −6.6 to −3.2) by keeping 4.0 servers powered on instead of 5.2. HMARL's workers left the rule's replica targets alone in 90–96% of decisions. The gain came from its site agent, which packs new replicas onto the fullest server in every low-load bin and at night, and mostly spreads them in the busiest third of bins (packing only 14–36% of the time there); all five seeds learned this, each with a different slice priority. The tuned rule keeps one placement mode, and the earlier `tune_rule` chose it **before** the per-slice refinement, with all slices sharing one setting. On Trentino "spread" won that early comparison, but with the refined settings "pack" is cheaper on the tuning days too (1.549 against 1.590), and on Milan and synthetic data the tuner happened to pick "pack".

`packing_study.py` tunes every rule three ways, on the tuning days only: the earlier tuner (**Rule**), the **re-checked rule**, whose tuner re-chooses pack or spread after refinement and refines once more (now the default), and a **packing rule** that packs while the planned load is below a threshold θ and spreads above it, with θ tuned from "always spread" to "always pack". The HMARL column is the agent retrained on the re-checked rule. On Trentino:

| Rule | Placement | Cost | Servers on | vs reactive rule (95% CI) | vs reactive, same version | vs SAGATx rule | vs HMARL + SAGATx |
|:--|:--|--:|--:|--:|--:|--:|--:|
| Reactive – Rule | always pack | 1.122 | 4.14 | +0.0% (+0.0, +0.0) | +0.0% (+0.0, +0.0) | +6.6% (+3.6, +9.9) | +12.2% (+8.8, +16.2) |
| Reactive – Re-checked rule | always pack | 1.129 | 4.11 | +0.6% (-0.2, +1.9) | +0.0% (+0.0, +0.0) | +7.2% (+3.8, +11.2) | +12.8% (+9.1, +17.4) |
| Reactive – Packing rule | always pack | 1.129 | 4.11 | +0.6% (-0.2, +1.9) | +0.0% (+0.0, +0.0) | +7.2% (+3.7, +11.2) | +12.8% (+9.1, +17.5) |
| Linear AR – Rule | always spread | 1.089 | 5.17 | -4.0% (-7.5, +0.2) | -4.0% (-7.4, +0.3) | +2.3% (+0.4, +5.0) | +7.7% (+5.2, +11.5) |
| Linear AR – Re-checked rule | always pack | 1.045 | 3.91 | -7.9% (-11.6, -4.1) | -8.5% (-12.6, -4.2) | -1.9% (-4.3, +1.0) | +3.3% (+0.9, +6.5) |
| Linear AR – Packing rule | pack below 80% load | 1.048 | 3.95 | -7.8% (-11.3, -3.7) | -8.3% (-12.3, -3.9) | -1.7% (-4.1, +1.1) | +3.5% (+1.1, +6.8) |
| SAGATx – Rule | always spread | 1.060 | 5.16 | -6.2% (-9.1, -3.5) | -6.2% (-9.0, -3.5) | +0.0% (+0.0, +0.0) | +5.3% (+3.9, +7.1) |
| SAGATx – Re-checked rule | always pack | 1.008 | 3.94 | -10.8% (-13.9, -7.9) | -11.3% (-14.8, -8.1) | -4.9% (-6.5, -3.6) | +0.1% (-0.1, +0.3) |
| SAGATx – Packing rule | always pack | 1.008 | 3.94 | -10.8% (-13.9, -7.9) | -11.3% (-14.8, -8.2) | -4.9% (-6.4, -3.6) | +0.1% (-0.1, +0.3) |
| Oracle – Rule | always pack | 0.888 | 3.56 | -20.0% (-25.2, -14.7) | -20.0% (-25.2, -14.7) | -14.7% (-19.4, -10.7) | -10.2% (-14.7, -6.5) |
| Oracle – Re-checked rule | always pack | 0.888 | 3.56 | -20.0% (-25.2, -14.8) | -20.4% (-25.9, -15.1) | -14.7% (-19.4, -10.7) | -10.2% (-14.7, -6.4) |
| Oracle – Packing rule | always pack | 0.888 | 3.56 | -20.0% (-25.2, -14.8) | -20.4% (-25.8, -15.0) | -14.7% (-19.4, -10.7) | -10.2% (-14.7, -6.4) |

- **The re-checked rule closes the whole gap:** the SAGATx rule picks "pack" and comes within 0.1% of HMARL (CI −0.1 to +0.3). Switching by load adds nothing: θ is tuned to "always pack". So RL found a placement the tuner missed, not a policy a rule cannot express.
- **The earlier tuner understated forecasting on Trentino.** The linear AR rule had the same miss. Re-checked, the SAGATx rule saves 11.3% against the reactive rule instead of 6.2%.
- **Milan and synthetic data barely move.** Their rules already packed. The extra refinement pass costs the Milan SAGATx rule 0.7% (CI −0.2 to +1.6, a sign of over-fitting the 8 tuning days), and load-switched placement saves 0.7% on synthetic data (CI −1.7 to +0.2), too little to adopt. Full tables are in `results*/packing.md`.

All main tables were rerun on 18 Dec 2026 with the re-checked tuner (agents retrained, every rule re-tuned; forecasters unchanged), so every number comes from one protocol. The earlier outputs are kept in `archive/original_tuner_2026-12-18/`.

### Forecasting

| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |
|:--|--:|--:|--:|--:|--:|--:|
| Persistence | 0.288 | 0.254 | 0.415 | 0.3195 | 1.256 | – |
| Seasonal naive (1 week) | 0.473 | 0.383 | 0.543 | 0.4663 | 1.784 | – |
| Climatology | 0.549 | 0.363 | 0.468 | 0.4600 | 1.989 | – |
| Linear AR | 0.313 | 0.220 | 0.362 | 0.2983 | 1.412 | – |
| Linear AR + neighbours | 0.297 | 0.213 | 0.361 | 0.2903 | 1.427 | – |
| GRU | 0.296 | 0.208 | 0.368 | 0.2908 ± 0.0020 | 1.755 | 92% |
| SAGATx | 0.265 | 0.189 | 0.340 | 0.2649 ± 0.0004 | 1.520 | 92% |
| SAGATx w/o graph | 0.271 | 0.192 | 0.341 | 0.2681 ± 0.0007 | 1.514 | 92% |
| SAGATx w/o cross-slice | 0.267 | 0.195 | 0.343 | 0.2688 ± 0.0012 | 1.497 | 92% |
| STGCN | 0.310 | 0.216 | 0.374 | 0.3002 ± 0.0022 | 1.863 | 88% |
| Graph WaveNet | 0.272 | 0.189 | 0.360 | 0.2737 ± 0.0022 | 1.672 | 90% |
| DCRNN | 0.273 | 0.193 | 0.372 | 0.2796 ± 0.0020 | 1.838 | 90% |

### Orchestration

| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 1.129 | baseline | 7.5% / 4.8% / 2.8% | 0.117% | 71.7 | 4.11 |
| Scheduled rule (climatology) | 1.216 | +3.5% (-3.4, +13.1) | 1.2% / 6.3% / 4.9% | 0.425% | 78.0 | 4.50 |
| Proactive rule (linear AR) | 1.045 | -8.5% (-12.4, -4.1) | 1.7% / 7.7% / 5.2% | 0.166% | 62.9 | 3.91 |
| Cost-aware rule (quantile) | 1.034 | -9.4% (-13.8, -4.8) | 1.3% / 5.2% / 10.0% | 0.285% | 64.2 | 3.89 |
| Proactive rule (STGCN) | 1.085 | -6.5% (-12.1, +0.5) | 1.9% / 5.8% / 10.0% | 0.469% | 65.0 | 4.00 |
| Proactive rule (Graph WaveNet) | 1.043 | -8.7% (-13.0, -4.1) | 1.4% / 6.5% / 10.2% | 0.339% | 62.1 | 3.79 |
| Proactive rule (DCRNN) | 1.078 | -7.0% (-11.6, -1.5) | 1.3% / 6.4% / 11.5% | 0.464% | 63.1 | 3.89 |
| Proactive rule (SAGATx) | 1.008 | -11.3% (-14.8, -8.2) | 1.5% / 5.2% / 7.1% | 0.199% | 63.1 | 3.94 |
| Oracle rule (true future) | 0.888 | -20.4% (-25.9, -15.1) | 2.7% / 4.3% / 2.2% | 0.043% | 57.9 | 3.56 |
| HMARL + SAGATx | 1.007 ± 0.002 | -11.4% (-14.8, -8.3) | 1.6% / 5.9% / 4.2% | 0.150% | 63.2 | 3.97 |
| HMARL + Persistence | 1.086 ± 0.002 | -3.8% (-5.2, -2.5) | 5.0% / 4.5% / 5.0% | 0.139% | 69.2 | 4.06 |
| Flat RL + SAGATx | 1.006 ± 0.001 | -11.4% (-14.9, -8.4) | 1.7% / 6.0% / 4.1% | 0.148% | 63.2 | 3.92 |

Before and from 24 Dec:

| Strategy | Before holidays (19 Dec–23 Dec): vs reactive | Holidays (24 Dec–01 Jan): vs reactive |
|:--|--:|--:|
| Reactive rule (persistence) | baseline | baseline |
| Scheduled rule (climatology) | -3.6% (-9.1, +1.4) | +9.9% (-1.5, +25.1) |
| Proactive rule (linear AR) | -8.9% (-12.8, -6.3) | -8.1% (-14.7, -0.2) |
| Cost-aware rule (quantile) | -9.6% (-15.4, -5.7) | -9.2% (-15.6, -0.8) |
| Proactive rule (STGCN) | -9.8% (-16.1, -5.9) | -3.6% (-12.8, +8.3) |
| Proactive rule (Graph WaveNet) | -9.2% (-15.1, -5.7) | -8.3% (-14.7, -0.2) |
| Proactive rule (DCRNN) | -9.1% (-14.4, -5.8) | -5.2% (-12.7, +4.6) |
| Proactive rule (SAGATx) | -9.7% (-15.8, -5.7) | -12.7% (-16.6, -8.5) |
| Oracle rule (true future) | -14.3% (-24.5, -7.7) | -26.0% (-27.4, -24.8) |
| HMARL + SAGATx | -9.9% (-16.2, -5.9) | -12.7% (-16.4, -8.6) |
| HMARL + Persistence | -3.2% (-5.6, -1.3) | -4.4% (-5.8, -3.0) |
| Flat RL + SAGATx | -9.8% (-16.2, -5.9) | -12.8% (-16.5, -9.1) |

### Sensitivity

| Setting | Linear AR vs reactive | Cost-aware vs reactive | SAGATx vs reactive | Oracle vs reactive | SAGATx vs linear AR |
|:--|--:|--:|--:|--:|--:|
| Default | -8.5% (-12.5, -4.1) | -9.4% (-13.7, -4.8) | -11.3% (-14.7, -8.2) | -20.4% (-25.8, -14.9) | -3.1% (-6.0, -0.8) |
| URLLC violation weight 0.5 (default 2) | -0.7% (-2.8, +2.0) | -2.5% (-4.3, -0.2) | +2.2% (+0.2, +4.7) | -6.4% (-7.5, -5.4) | +2.9% (+1.3, +5.0) |
| URLLC violation weight 1 (default 2) | -5.9% (-9.1, -2.9) | -5.9% (-9.5, -2.5) | -7.7% (-10.4, -5.3) | -15.6% (-19.9, -11.2) | -2.0% (-3.6, -0.8) |
| URLLC violation weight 4 (default 2) | +5.7% (+2.4, +10.3) | -10.8% (-16.7, -5.3) | -13.3% (-18.1, -9.0) | -18.8% (-24.9, -13.1) | -17.9% (-24.1, -12.3) |
| URLLC violation weight 8 (default 2) | -6.7% (-11.0, -1.0) | -26.9% (-37.5, -16.8) | -7.7% (-16.3, +0.8) | -31.2% (-43.3, -19.3) | -1.1% (-11.7, +9.3) |
| Lost-traffic weight 2.5 (default 5) | -4.2% (-7.3, -0.5) | -4.3% (-7.3, -0.4) | -5.4% (-7.7, -3.0) | -15.5% (-20.1, -11.2) | -1.3% (-3.3, +0.1) |
| Lost-traffic weight 10 (default 5) | -7.2% (-10.8, -3.1) | -9.5% (-13.6, -4.9) | -11.3% (-14.7, -8.0) | -19.7% (-25.4, -13.8) | -4.3% (-7.3, -1.9) |
| Core price 0.005 (default 0.01) | -3.9% (-8.0, +0.7) | -4.5% (-8.2, +0.3) | -6.1% (-8.9, -3.5) | -15.3% (-21.5, -10.2) | -2.3% (-5.2, -0.0) |
| Core price 0.02 (default 0.01) | -2.1% (-4.7, +1.4) | -3.5% (-5.9, -0.4) | -4.1% (-5.6, -2.3) | -12.9% (-15.1, -10.6) | -2.0% (-4.3, -0.5) |
| Server price 0.025 (default 0.05) | -7.7% (-11.7, -3.6) | -8.8% (-13.2, -4.0) | -10.1% (-13.7, -6.8) | -20.3% (-26.3, -14.5) | -2.6% (-5.6, -0.4) |
| Server price 0.1 (default 0.05) | -8.8% (-12.4, -5.3) | -10.0% (-14.2, -5.7) | -10.7% (-13.9, -7.7) | -19.3% (-24.5, -14.1) | -2.0% (-3.9, -0.5) |
| URLLC SLA on p99 latency <= 10 ms (default: mean <= 5 ms) | -2.1% (-5.4, +1.1) | -5.6% (-8.9, -3.1) | -4.3% (-7.2, -2.2) | -8.4% (-11.8, -5.6) | -2.3% (-5.1, -0.2) |

### Reproduce

Harvard Dataverse serves these files only after a guestbook form is filled in a browser, so they cannot be fetched by script:

1. Open [doi:10.7910/DVN/QLCABU](https://doi.org/10.7910/DVN/QLCABU), fill the guestbook, download the 62 `sms-call-internet-tn-*.txt` files (11.6 GB) into `data/raw/trentino/`.
2. `export SFC_CONFIG=config_trentino.yaml`, then `python -m data.make_data --real data/raw/trentino --full-grid data/raw/trentino_full.npz` (8 min), then `python -m data.make_data --from-full data/raw/trentino_full.npz`.
3. `bash pipeline_trentino.sh`: preprocessing, forecasters (GPU), HMARL, evaluation and sensitivity, about 70 minutes on an RTX 3050 laptop.

The grid geometry (`trentino-grid.geojson`, public) is in `data/raw/trentino_grid/`; the ids were checked against it (rows of 117, id = row × 117 + column + 1).

## Tuning sensitivity

How the rule is tuned changes the conclusions on Milan. On the earlier 40-day run, a **coarse** tuner that gave all three slices one safety margin k (−1 to 4) and utilisation target u (0.8 to 1.0) made the SAGATx rule lose to the reactive rule (+3.8%). The **current** tuner widens the ranges (k −2 to 8, u 0.6 to 1.0) and then tunes each slice in turn. SAGATx's URLLC uncertainty is narrow, so k·σ buys little headroom, while most URLLC violations come from crowded servers. Once URLLC alone may keep extra headroom (u = 0.8 with the others near 1.0), the SAGATx rule became the cheapest. Wider ranges over-fit the 8-day tuning period (the reactive rule's test cost rose from 1.399 to 1.408), and u from 0.5 to 1.1 made it worse still (1.427), so that range was not used. Synthetic results barely moved. Coarse-tuner outputs are in `archive/original_tuner/`.

| | Synthetic, coarse | Synthetic, current | Milan 40-day, coarse | Milan 40-day, current |
|:--|--:|--:|--:|--:|
| Reactive rule | 1.084 | 1.084 | 1.399 | 1.408 |
| Linear AR rule | 1.089 | 1.082 | 1.337 | 1.349 |
| SAGATx rule | 1.025 | 1.027 | **1.440** | **1.328** |
| Oracle rule | 0.981 | 0.981 | 1.246 | 1.246 |

A third change (18 Dec 2026) re-checks the placement mode after the per-slice refinement and refines once more. It matters only where the early, coarse comparison picked the wrong mode: on Trentino the SAGATx rule went from −6.2% to −11.3% against reactive; on Milan it moved from −6.4% to −5.8% (within noise); synthetic results did not change. See [Where the Trentino RL gain comes from](#where-the-trentino-rl-gain-comes-from).

## Run it

```bash
python -m venv venv && source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt

python -m data.make_data          # synthetic traffic, 63 days x 100 cells x 3 slices
python -m data.preprocess
python train_forecaster.py        # 10 neural models x 3 seeds + the quantile net (GPU if available, 4 at a time)
python train_hmarl.py             # 3 RL variants x 5 seeds (8 CPU processes)
python evaluate.py                # tables, figures, results/metrics.json (8 CPU processes)
python sensitivity.py             # cost-weight and p99 study
python packing_study.py           # placement study: re-checked tuner and load-switched packing
python -m pytest -q               # 27 tests
```

`train_forecaster.py` uses an NVIDIA GPU automatically when PyTorch was installed with CUDA (`--device cpu` overrides this); `--only NAME ...` trains a subset. For a GPU, install the CUDA build of PyTorch **before** `requirements.txt`; Windows steps are in [docs/WINDOWS_GPU.md](docs/WINDOWS_GPU.md). `train_hmarl.py`, `evaluate.py` and `sensitivity.py` run on the CPU, because the simulator is NumPy and its steps are too small for a GPU; they run their independent jobs in parallel processes (`--jobs 8`). Every job seeds itself, so the number of processes does not change the results. GPU and CPU runs give slightly different forecaster numbers, so use one machine for every figure in a paper. `bash run_pipeline.sh synth|milan|trentino [forecaster hmarl evaluate sensitivity]` runs the stages and writes `logs_<dataset>_<stage>.txt`.

Times on this PC (i5-14450HX, RTX 3050 6 GB): synthetic forecasters 30 min, agents 18 min, evaluation 22 min, sensitivity 60 min. Milan forecasters 45 min, agents 16 min, evaluation 8 min, sensitivity 25 min. Trentino: agents 14 min, evaluation 9 min, sensitivity 17 min. The eight extra windows take 2.5 h (about 15 min of GPU each, evaluations overlapping).

### Real data

Download the Telecom Italia *SMS, Call, Internet – MI* files from [Harvard Dataverse](https://doi.org/10.7910/DVN/EGZHFV) into `data/raw/milan/`, then:

```bash
export SFC_CONFIG=config_milan.yaml            # PowerShell: $env:SFC_CONFIG = "config_milan.yaml"
python -m data.make_data --real data/raw/milan --full-grid data/raw/milan_full.npz   # whole 100 x 100 grid, 1.1 GB
python -m data.make_data --from-full data/raw/milan_full.npz                         # cut the configured window
python -m data.preprocess
python train_forecaster.py && python train_hmarl.py && python evaluate.py && python sensitivity.py
python run_windows.py                          # the eight other windows, then the pooled summary
```

`python -m data.make_data --real data/raw/milan` alone also works and keeps only the configured window. The loader reads files in chunks (8 at a time), sums the country-code rows, treats blank fields as zero, and fills 10-minute bins with no records by interpolation, reporting how many (none in Milan). Internet, calls and SMS stand in for eMBB, URLLC and mMTC; that mapping is a proxy, since the data predates 5G. Calendar: 1 Nov (All Saints) and 7–8 Dec (Sant'Ambrogio, Immaculate Conception) fall in training and validation; the test holds 24–26 Dec, 31 Dec and 1 Jan.

## How it works

**SAGATx** (`models/sagatx/model.py`, 33k parameters). Temporal attention over 2 h of history, then two rounds of graph attention over the 8 neighbouring cells and cross-slice attention. It corrects a linear autoregression and outputs a mean and variance for the next six bins.

**Baselines** (`models/baselines/`). Persistence (the reactive rule), seasonal naive, climatology (the scheduled rule), linear AR with and without neighbours, GRU, and three spatio-temporal GNNs: **STGCN** (gated temporal convolutions around Chebyshev graph convolutions, 36k parameters), **Graph WaveNet** (dilated gated convolutions with diffusion over the grid plus a learned adjacency, 109k) and **DCRNN** (diffusion-convolutional GRU encoder–decoder, 58k). All neural models share SAGATx's input, Gaussian output and training loop. The **cost-aware** forecaster (`cost_aware.py`) predicts seven demand quantiles per site and slice with a pinball loss; the rule then uses one quantile level per slice, chosen on the tuning period, instead of mean + k·σ.

**Simulator** (`models/hmarl/sfc_env.py`). Four sites, each with 6 servers of 20 cores. Each slice runs a three-VNF chain. Replicas occupy cores immediately but serve only after a provisioning delay of 2 bins. Latency follows an M/M/1 curve, scaled for a percentile SLA when one is set, plus server hops and interference on servers above 80% use. Traffic is served or counted as lost.

**Controllers** (`models/baselines/controllers.py`). Replicas = ⌈(forecast + k·σ) / (u·ρmax)⌉. Per slice, k (−2 to 8) and u (0.6 to 1.0) are tuned, along with slice priority and placement, on the controller-training period: first a coarse pass with all slices sharing one (k, u), then placement and priority, then each slice refined in turn, then placement re-checked with the refined settings and each slice refined once more. k·σ covers forecast error; a low u keeps flat headroom for latency the forecast cannot see.

**HMARL** (`models/hmarl/agents.py`). PPO with an hourly site agent and three slice agents that hold each choice for 30 minutes. A slice agent moves the rule's target by −1 to +2 replicas. Rewards are the cost saved against the tuned rule on identical traffic.

**Data split:** synthetic 28 days train forecaster → 7 validate → 14 tune rules and train agents → 14 test. Milan 33 → 7 → 8 → 14.

## Limitations

- A simulated cluster; no real VNFs or packets. The Milan traffic is real but predates 5G, and its slices are proxies.
- Two cities from one operator and one year (2013). The Trentino run uses one window.
- The test period is 14 days, 9 of them holidays; the pre-holiday comparison rests on 5 days. The 8-day tuning period has no holidays and is short enough for the tuner to over-fit.
- The eight extra windows use one forecaster seed and no RL; the graph ablation was not run through the controller there.
- RL workers can move the rule's target by −1 to +2 replicas; sites do not share load and there is no live migration.
- The p99 latency uses an analytic approximation for a chain of M/M/1 stages and an average load per 10-minute bin; burstiness within a bin is not modelled.
- RL seeds share one SAGATx checkpoint (seed 0) and one traffic trace.

## Layout

```
config.yaml  config_milan.yaml  config_trentino.yaml   settings per dataset (outputs: results/, results_milan/, results_trentino/)
data/make_data.py         synthetic generator; Telecom Italia loader (Milan, Trentino), full-grid cache and window cutting
data/preprocess.py        leak-free split and normalisation
models/sagatx/model.py    SAGATx
models/baselines/         forecasters, STGCN / Graph WaveNet / DCRNN (st_gnn.py), quantile net (cost_aware.py), rule controllers
models/hmarl/             simulator (incl. percentile latency) and agents
train_forecaster.py  train_hmarl.py  evaluate.py
sensitivity.py            cost-weight and p99 study
packing_study.py          where the Trentino RL gain comes from (placement re-check, load-switched packing)
run_windows.py            the nine-window Milan study (configs in configs/windows/, outputs in results_windows/)
run_pipeline.sh           runs the stages for one dataset
tests/                    27 tests: simulator, leakage, graph models, quantiles, percentile latency, loaders
docs/AUDIT.md             problems found in the first version, with evidence
archive/                  earlier runs (40-day Milan, CPU synthetic, coarse tuner)
```
