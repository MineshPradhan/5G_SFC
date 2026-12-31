## forecast

| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |
|:--|--:|--:|--:|--:|--:|--:|
| Persistence | 0.235 | 0.241 | 0.399 | 0.2918 | 1.219 | – |
| Seasonal naive (1 week) | 0.461 | 0.374 | 0.545 | 0.4601 | 2.016 | – |
| Climatology | 0.745 | 0.399 | 0.535 | 0.5594 | 2.150 | – |
| Linear AR | 0.271 | 0.215 | 0.362 | 0.2828 | 1.364 | – |
| Linear AR + neighbours | 0.258 | 0.209 | 0.361 | 0.2757 | 1.380 | – |
| GRU | 0.245 | 0.202 | 0.364 | 0.2703 | 1.815 | 90% |
| SAGATx | 0.227 | 0.184 | 0.334 | 0.2487 | 1.498 | 91% |
| SAGATx w/o graph | 0.234 | 0.185 | 0.335 | 0.2517 | 1.453 | 92% |
| SAGATx w/o cross-slice | 0.227 | 0.187 | 0.338 | 0.2509 | 1.384 | 91% |
| STGCN | 0.284 | 0.205 | 0.367 | 0.2854 | 1.941 | 88% |
| Graph WaveNet | 0.248 | 0.183 | 0.371 | 0.2676 | 2.016 | 87% |
| DCRNN | 0.259 | 0.190 | 0.369 | 0.2729 | 2.047 | 86% |

## orchestration

| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 0.935 | baseline | 0.5% / 1.5% / 3.3% | 0.142% | 66.1 | 3.93 |
| Threshold autoscaler (Kubernetes HPA) | 0.939 | +0.5% (-0.4, +1.4) | 1.3% / 1.6% / 4.2% | 0.185% | 64.7 | 4.00 |
| Scheduled rule (climatology) | 1.151 | +17.3% (+9.4, +26.5) | 0.8% / 2.2% / 9.4% | 0.794% | 74.8 | 4.43 |
| Proactive rule (linear AR) | 0.917 | -3.3% (-6.8, +0.6) | 1.4% / 3.0% / 5.6% | 0.173% | 60.4 | 3.74 |
| Cost-aware rule (quantile) | 0.903 | -4.4% (-7.0, -1.4) | 0.3% / 1.5% / 5.5% | 0.197% | 62.7 | 3.85 |
| Proactive rule (STGCN) | 1.013 | +5.7% (-0.7, +12.6) | 0.6% / 3.1% / 15.7% | 0.711% | 60.7 | 3.78 |
| Proactive rule (Graph WaveNet) | 0.982 | +3.3% (-4.1, +11.5) | 0.3% / 3.0% / 16.4% | 0.699% | 59.0 | 3.65 |
| Proactive rule (DCRNN) | 0.940 | -2.5% (-6.9, +2.8) | 0.9% / 2.1% / 8.1% | 0.367% | 61.7 | 3.79 |
| Proactive rule (SAGATx) | 0.873 | -7.5% (-9.3, -5.4) | 0.5% / 1.0% / 4.8% | 0.144% | 61.5 | 3.78 |
| Oracle rule (true future) | 0.754 | -19.1% (-20.9, -17.3) | 0.5% / 0.3% / 0.2% | 0.013% | 55.9 | 3.52 |

## delay

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|

## periods

| Strategy | Before holidays (19 Dec–23 Dec): vs reactive | Holidays (24 Dec–01 Jan): vs reactive |
|:--|--:|--:|
| Reactive rule (persistence) | baseline | baseline |
| Threshold autoscaler (Kubernetes HPA) | +1.5% (-0.2, +2.7) | -0.2% (-0.9, +0.5) |
| Scheduled rule (climatology) | +4.8% (+0.6, +9.6) | +26.8% (+17.1, +36.3) |
| Proactive rule (linear AR) | -8.3% (-9.9, -6.4) | +0.4% (-4.3, +5.2) |
| Cost-aware rule (quantile) | -8.2% (-9.3, -7.3) | -1.5% (-5.3, +1.8) |
| Proactive rule (STGCN) | -5.6% (-9.6, -0.7) | +14.3% (+8.7, +19.8) |
| Proactive rule (Graph WaveNet) | -7.0% (-10.6, -3.0) | +11.0% (+0.9, +20.3) |
| Proactive rule (DCRNN) | -7.6% (-8.9, -6.5) | +1.3% (-5.8, +8.7) |
| Proactive rule (SAGATx) | -9.5% (-10.9, -8.1) | -6.0% (-8.9, -3.3) |
| Oracle rule (true future) | -17.6% (-20.8, -14.9) | -20.2% (-22.0, -18.9) |

