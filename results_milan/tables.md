## forecast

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

## orchestration

| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 0.939 | baseline | 3.7% / 1.7% / 9.6% | 0.220% | 60.9 | 3.71 |
| Threshold autoscaler (Kubernetes HPA) | 0.963 | +2.6% (+1.3, +4.0) | 3.1% / 2.4% / 9.9% | 0.228% | 61.6 | 3.89 |
| Scheduled rule (climatology) | 1.189 | +21.9% (+8.7, +40.1) | 2.0% / 2.1% / 8.2% | 0.342% | 81.4 | 4.70 |
| Proactive rule (linear AR) | 0.921 | -3.6% (-8.3, +1.6) | 1.5% / 6.1% / 6.4% | 0.146% | 55.4 | 3.53 |
| Cost-aware rule (quantile) | 0.934 | -1.6% (-5.7, +3.2) | 0.8% / 5.5% / 13.1% | 0.290% | 54.6 | 3.48 |
| Proactive rule (STGCN) | 1.073 | +10.5% (+0.4, +24.6) | 2.8% / 8.5% / 19.8% | 0.752% | 53.2 | 3.38 |
| Proactive rule (Graph WaveNet) | 0.946 | -0.1% (-5.5, +6.1) | 0.6% / 6.5% / 12.0% | 0.299% | 54.4 | 3.49 |
| Proactive rule (DCRNN) | 0.946 | -0.5% (-6.4, +7.0) | 1.6% / 5.0% / 14.9% | 0.387% | 54.3 | 3.46 |
| Proactive rule (SAGATx) | 0.892 | -5.8% (-9.6, -2.2) | 1.1% / 4.0% / 11.6% | 0.214% | 54.6 | 3.50 |
| Oracle rule (true future) | 0.779 | -16.3% (-21.0, -11.6) | 2.1% / 3.2% / 0.8% | 0.008% | 51.5 | 3.36 |
| HMARL + SAGATx | 0.882 ± 0.005 | -6.8% (-10.4, -3.1) | 1.2% / 4.8% / 4.5% | 0.101% | 55.8 | 3.54 |
| HMARL + Persistence | 0.901 ± 0.002 | -4.2% (-7.3, -1.3) | 1.2% / 3.9% / 4.3% | 0.068% | 59.2 | 3.64 |
| Flat RL + SAGATx | 0.879 ± 0.003 | -7.2% (-11.1, -3.4) | 1.2% / 4.6% / 4.4% | 0.099% | 56.0 | 3.54 |

## delay

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|
| 1 bin | 0.840 | 1.214 | 0.891 | 0.844 | 0.759 |
| 2 bins | 0.939 | 1.189 | 0.921 | 0.892 | 0.779 |
| 3 bins | 1.010 | 1.199 | 0.937 | 0.899 | 0.790 |
| 4 bins | 1.159 | 1.220 | 0.960 | 0.942 | 0.809 |

## periods

| Strategy | Before holidays (19 Dec–23 Dec): vs reactive | Holidays (24 Dec–01 Jan): vs reactive |
|:--|--:|--:|
| Reactive rule (persistence) | baseline | baseline |
| Threshold autoscaler (Kubernetes HPA) | +2.4% (-0.2, +5.0) | +2.8% (+1.9, +3.5) |
| Scheduled rule (climatology) | -1.5% (-5.8, +4.0) | +47.4% (+32.5, +64.1) |
| Proactive rule (linear AR) | -8.2% (-14.3, -3.5) | +1.5% (-4.5, +8.4) |
| Cost-aware rule (quantile) | -5.6% (-9.4, -2.5) | +2.7% (-4.1, +9.3) |
| Proactive rule (STGCN) | -5.3% (-11.4, -0.5) | +27.8% (+13.5, +44.7) |
| Proactive rule (Graph WaveNet) | -5.7% (-11.6, -1.2) | +6.0% (-2.6, +13.9) |
| Proactive rule (DCRNN) | -7.4% (-11.3, -4.3) | +7.1% (-2.4, +16.9) |
| Proactive rule (SAGATx) | -6.8% (-13.3, -1.6) | -4.7% (-9.2, +0.0) |
| Oracle rule (true future) | -12.6% (-21.2, -5.8) | -20.4% (-22.0, -18.7) |
| HMARL + SAGATx | -5.6% (-12.2, -0.2) | -8.2% (-11.3, -4.5) |
| HMARL + Persistence | -3.8% (-9.8, +1.1) | -4.7% (-5.5, -3.7) |
| Flat RL + SAGATx | -6.0% (-13.4, +0.1) | -8.6% (-11.6, -5.2) |

