## forecast

| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |
|:--|--:|--:|--:|--:|--:|--:|
| Persistence | 0.315 | 0.271 | 0.631 | 0.4059 | 1.610 | – |
| Seasonal naive (1 week) | 0.562 | 0.363 | 0.781 | 0.5687 | 2.144 | – |
| Climatology | 0.608 | 0.439 | 0.622 | 0.5564 | 2.306 | – |
| Linear AR | 0.388 | 0.249 | 0.537 | 0.3911 | 1.774 | – |
| Linear AR + neighbours | 0.385 | 0.245 | 0.537 | 0.3893 | 1.775 | – |
| GRU | 0.342 | 0.248 | 0.537 | 0.3757 | 2.008 | 92% |
| SAGATx | 0.331 | 0.227 | 0.521 | 0.3597 | 1.811 | 91% |
| SAGATx w/o graph | 0.331 | 0.222 | 0.518 | 0.3569 | 1.790 | 92% |
| SAGATx w/o cross-slice | 0.334 | 0.227 | 0.521 | 0.3606 | 1.803 | 92% |
| STGCN | 0.368 | 0.238 | 0.549 | 0.3849 | 2.175 | 89% |
| Graph WaveNet | 0.342 | 0.227 | 0.549 | 0.3727 | 2.085 | 90% |
| DCRNN | 0.349 | 0.230 | 0.542 | 0.3739 | 2.108 | 91% |

## orchestration

| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 1.470 | baseline | 2.7% / 5.7% / 11.1% | 1.537% | 74.0 | 4.27 |
| Threshold autoscaler (Kubernetes HPA) | 1.457 | -1.0% (-2.2, +0.2) | 3.9% / 7.7% / 10.0% | 1.495% | 69.9 | 4.19 |
| Scheduled rule (climatology) | 1.617 | +6.6% (+1.4, +12.9) | 1.6% / 6.3% / 16.4% | 2.301% | 78.5 | 4.65 |
| Proactive rule (linear AR) | 1.463 | -1.1% (-4.0, +1.8) | 1.2% / 7.0% / 11.2% | 1.527% | 72.6 | 4.37 |
| Cost-aware rule (quantile) | 1.417 | -4.1% (-6.0, -2.1) | 1.2% / 5.4% / 14.6% | 1.648% | 70.0 | 4.27 |
| Proactive rule (STGCN) | 1.461 | -2.3% (-5.6, +1.4) | 2.1% / 4.4% / 16.9% | 1.943% | 71.4 | 4.32 |
| Proactive rule (Graph WaveNet) | 1.448 | -3.1% (-6.0, -0.1) | 2.7% / 6.0% / 15.9% | 1.785% | 68.6 | 4.15 |
| Proactive rule (DCRNN) | 1.424 | -4.2% (-6.6, -1.7) | 1.3% / 5.1% / 11.7% | 1.653% | 71.9 | 4.32 |
| Proactive rule (SAGATx) | 1.393 | -5.6% (-7.6, -3.8) | 3.2% / 5.5% / 9.2% | 1.392% | 70.1 | 4.24 |
| Oracle rule (true future) | 1.181 | -19.1% (-20.7, -17.6) | 1.7% / 3.4% / 2.2% | 1.111% | 62.0 | 3.88 |

## delay

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|

## periods

| Strategy | Before holidays (19 Dec–23 Dec): vs reactive | Holidays (24 Dec–01 Jan): vs reactive |
|:--|--:|--:|
| Reactive rule (persistence) | baseline | baseline |
| Threshold autoscaler (Kubernetes HPA) | -0.3% (-1.7, +1.1) | -1.4% (-3.2, +0.1) |
| Scheduled rule (climatology) | -0.4% (-3.0, +2.1) | +11.3% (+4.1, +19.4) |
| Proactive rule (linear AR) | -4.8% (-6.7, -2.6) | +1.3% (-2.5, +4.9) |
| Cost-aware rule (quantile) | -6.1% (-7.5, -4.5) | -2.7% (-5.5, -0.2) |
| Proactive rule (STGCN) | -6.3% (-8.1, -4.7) | +0.4% (-4.3, +5.0) |
| Proactive rule (Graph WaveNet) | -6.1% (-8.7, -3.8) | -1.2% (-5.3, +2.9) |
| Proactive rule (DCRNN) | -6.4% (-8.5, -4.5) | -2.8% (-6.3, +0.8) |
| Proactive rule (SAGATx) | -6.7% (-8.8, -4.9) | -4.9% (-7.8, -2.5) |
| Oracle rule (true future) | -18.1% (-21.0, -15.2) | -19.8% (-21.6, -18.5) |

