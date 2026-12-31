## forecast

| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |
|:--|--:|--:|--:|--:|--:|--:|
| Persistence | 0.163 | 0.222 | 0.287 | 0.2240 | 1.424 | – |
| Seasonal naive (1 week) | 0.483 | 0.373 | 0.413 | 0.4230 | 1.723 | – |
| Climatology | 1.252 | 0.464 | 0.596 | 0.7707 | 1.883 | – |
| Linear AR | 0.225 | 0.207 | 0.301 | 0.2446 | 1.504 | – |
| Linear AR + neighbours | 0.209 | 0.196 | 0.292 | 0.2322 | 1.498 | – |
| GRU | 0.183 | 0.196 | 0.257 | 0.2122 | 1.575 | 90% |
| SAGATx | 0.152 | 0.169 | 0.243 | 0.1880 | 1.585 | 91% |
| SAGATx w/o graph | 0.156 | 0.170 | 0.245 | 0.1906 | 1.572 | 93% |
| SAGATx w/o cross-slice | 0.152 | 0.174 | 0.248 | 0.1913 | 1.545 | 91% |
| STGCN | 0.266 | 0.191 | 0.266 | 0.2409 | 1.903 | 86% |
| Graph WaveNet | 0.186 | 0.169 | 0.251 | 0.2020 | 1.881 | 85% |
| DCRNN | 0.207 | 0.176 | 0.245 | 0.2096 | 1.729 | 86% |

## orchestration

| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 0.809 | baseline | 1.0% / 1.4% / 2.2% | 0.144% | 55.8 | 3.40 |
| Threshold autoscaler (Kubernetes HPA) | 0.821 | +1.5% (+0.3, +2.7) | 2.8% / 1.8% / 2.5% | 0.171% | 54.0 | 3.50 |
| Scheduled rule (climatology) | 1.068 | +26.6% (+15.8, +40.0) | 0.1% / 2.0% / 6.5% | 0.413% | 72.2 | 4.37 |
| Proactive rule (linear AR) | 0.844 | +2.8% (-1.8, +8.5) | 2.0% / 3.1% / 5.3% | 0.287% | 52.3 | 3.35 |
| Cost-aware rule (quantile) | 0.780 | -4.4% (-6.9, -1.4) | 0.4% / 1.7% / 5.7% | 0.209% | 51.8 | 3.28 |
| Proactive rule (STGCN) | 0.830 | +0.3% (-4.5, +6.3) | 0.3% / 1.8% / 6.2% | 0.292% | 54.5 | 3.50 |
| Proactive rule (Graph WaveNet) | 0.824 | +0.5% (-4.6, +6.9) | 0.2% / 2.8% / 9.5% | 0.378% | 50.7 | 3.30 |
| Proactive rule (DCRNN) | 0.816 | -1.4% (-5.3, +3.6) | 0.8% / 2.1% / 7.2% | 0.294% | 52.3 | 3.33 |
| Proactive rule (SAGATx) | 0.786 | -3.5% (-6.2, -0.3) | 1.5% / 2.7% / 3.2% | 0.164% | 50.9 | 3.26 |
| Oracle rule (true future) | 0.665 | -17.2% (-19.0, -15.2) | 0.5% / 0.4% / 0.2% | 0.054% | 47.6 | 3.13 |

## delay

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|

## periods

| Strategy | Before holidays (19 Dec–23 Dec): vs reactive | Holidays (24 Dec–01 Jan): vs reactive |
|:--|--:|--:|
| Reactive rule (persistence) | baseline | baseline |
| Threshold autoscaler (Kubernetes HPA) | +2.6% (+0.5, +4.5) | +0.5% (-0.3, +1.5) |
| Scheduled rule (climatology) | +8.0% (+3.2, +15.5) | +42.6% (+31.1, +55.8) |
| Proactive rule (linear AR) | -4.3% (-7.1, -1.8) | +8.9% (+2.9, +16.4) |
| Cost-aware rule (quantile) | -7.1% (-9.3, -5.1) | -2.1% (-5.9, +2.2) |
| Proactive rule (STGCN) | -6.4% (-9.1, -4.2) | +6.0% (-1.1, +13.9) |
| Proactive rule (Graph WaveNet) | -7.4% (-9.0, -6.2) | +7.2% (+0.1, +15.2) |
| Proactive rule (DCRNN) | -7.6% (-9.7, -6.0) | +3.9% (-1.2, +10.2) |
| Proactive rule (SAGATx) | -6.1% (-8.4, -5.1) | -1.3% (-5.5, +3.6) |
| Oracle rule (true future) | -15.5% (-18.3, -12.5) | -18.7% (-20.2, -17.1) |

