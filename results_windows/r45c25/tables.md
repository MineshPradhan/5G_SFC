## forecast

| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |
|:--|--:|--:|--:|--:|--:|--:|
| Persistence | 0.209 | 0.256 | 0.406 | 0.2903 | 1.081 | – |
| Seasonal naive (1 week) | 0.342 | 0.323 | 0.542 | 0.4022 | 1.794 | – |
| Climatology | 0.623 | 0.354 | 0.511 | 0.4958 | 1.908 | – |
| Linear AR | 0.220 | 0.213 | 0.361 | 0.2644 | 1.183 | – |
| Linear AR + neighbours | 0.216 | 0.210 | 0.359 | 0.2614 | 1.177 | – |
| GRU | 0.195 | 0.203 | 0.358 | 0.2523 | 1.368 | 91% |
| SAGATx | 0.197 | 0.198 | 0.348 | 0.2476 | 1.227 | 91% |
| SAGATx w/o graph | 0.203 | 0.199 | 0.351 | 0.2509 | 1.214 | 92% |
| SAGATx w/o cross-slice | 0.199 | 0.199 | 0.352 | 0.2498 | 1.171 | 87% |
| STGCN | 0.216 | 0.205 | 0.365 | 0.2622 | 1.507 | 86% |
| Graph WaveNet | 0.225 | 0.201 | 0.362 | 0.2628 | 1.345 | 88% |
| DCRNN | 0.204 | 0.202 | 0.359 | 0.2547 | 1.414 | 88% |

## orchestration

| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 1.081 | baseline | 1.5% / 4.2% / 5.0% | 0.266% | 69.9 | 4.07 |
| Threshold autoscaler (Kubernetes HPA) | 1.080 | -0.3% (-1.2, +0.6) | 2.0% / 4.2% / 5.0% | 0.295% | 69.1 | 4.18 |
| Scheduled rule (climatology) | 1.230 | +9.5% (+3.2, +17.0) | 3.1% / 4.2% / 11.9% | 1.142% | 71.3 | 4.37 |
| Proactive rule (linear AR) | 1.023 | -6.2% (-8.0, -4.5) | 2.4% / 3.9% / 5.5% | 0.243% | 65.3 | 3.99 |
| Cost-aware rule (quantile) | 1.030 | -5.8% (-8.5, -3.0) | 1.9% / 3.9% / 9.1% | 0.336% | 63.9 | 4.03 |
| Proactive rule (STGCN) | 1.050 | -5.2% (-8.7, -1.1) | 1.5% / 3.6% / 7.8% | 0.471% | 65.5 | 4.05 |
| Proactive rule (Graph WaveNet) | 1.045 | -4.4% (-6.7, -2.2) | 1.6% / 4.1% / 9.0% | 0.389% | 64.6 | 4.02 |
| Proactive rule (DCRNN) | 1.030 | -6.4% (-8.8, -3.9) | 2.0% / 3.0% / 9.3% | 0.426% | 64.7 | 4.02 |
| Proactive rule (SAGATx) | 1.005 | -7.8% (-9.5, -6.1) | 2.5% / 2.7% / 5.4% | 0.220% | 65.7 | 4.04 |
| Oracle rule (true future) | 0.857 | -20.5% (-22.1, -18.9) | 1.2% / 1.5% / 1.3% | 0.112% | 59.1 | 3.73 |

## delay

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|

## periods

| Strategy | Before holidays (19 Dec–23 Dec): vs reactive | Holidays (24 Dec–01 Jan): vs reactive |
|:--|--:|--:|
| Reactive rule (persistence) | baseline | baseline |
| Threshold autoscaler (Kubernetes HPA) | +0.2% (-1.5, +1.8) | -0.7% (-1.7, +0.3) |
| Scheduled rule (climatology) | +1.0% (-2.7, +5.9) | +14.9% (+7.0, +24.3) |
| Proactive rule (linear AR) | -8.0% (-8.9, -7.3) | -5.1% (-7.9, -2.8) |
| Cost-aware rule (quantile) | -8.7% (-10.3, -7.6) | -4.0% (-8.2, -0.2) |
| Proactive rule (STGCN) | -8.3% (-10.7, -6.9) | -3.3% (-8.6, +2.4) |
| Proactive rule (Graph WaveNet) | -7.2% (-8.2, -6.1) | -2.7% (-5.9, -0.1) |
| Proactive rule (DCRNN) | -8.7% (-10.1, -7.6) | -4.9% (-8.7, -1.5) |
| Proactive rule (SAGATx) | -9.3% (-10.5, -8.2) | -6.8% (-9.5, -4.6) |
| Oracle rule (true future) | -19.6% (-22.5, -17.1) | -21.1% (-22.7, -19.2) |

