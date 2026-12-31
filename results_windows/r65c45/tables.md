## forecast

| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |
|:--|--:|--:|--:|--:|--:|--:|
| Persistence | 0.231 | 0.253 | 0.391 | 0.2917 | 1.448 | – |
| Seasonal naive (1 week) | 0.472 | 0.377 | 0.534 | 0.4612 | 1.784 | – |
| Climatology | 0.771 | 0.454 | 0.535 | 0.5866 | 1.930 | – |
| Linear AR | 0.363 | 0.248 | 0.396 | 0.3357 | 1.574 | – |
| Linear AR + neighbours | 0.339 | 0.239 | 0.384 | 0.3211 | 1.585 | – |
| GRU | 0.304 | 0.247 | 0.366 | 0.3057 | 1.808 | 91% |
| SAGATx | 0.275 | 0.210 | 0.329 | 0.2710 | 1.607 | 92% |
| SAGATx w/o graph | 0.268 | 0.211 | 0.331 | 0.2703 | 1.609 | 92% |
| SAGATx w/o cross-slice | 0.265 | 0.211 | 0.335 | 0.2705 | 1.594 | 92% |
| STGCN | 0.332 | 0.231 | 0.354 | 0.3060 | 1.922 | 85% |
| Graph WaveNet | 0.292 | 0.210 | 0.341 | 0.2810 | 1.787 | 92% |
| DCRNN | 0.296 | 0.217 | 0.344 | 0.2855 | 1.859 | 88% |

## orchestration

| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 0.950 | baseline | 2.3% / 3.2% / 9.3% | 0.398% | 58.1 | 3.58 |
| Threshold autoscaler (Kubernetes HPA) | 0.947 | -0.3% (-2.2, +1.6) | 2.1% / 3.1% / 7.0% | 0.352% | 59.4 | 3.76 |
| Scheduled rule (climatology) | 1.128 | +13.8% (+5.3, +23.7) | 0.5% / 2.9% / 5.3% | 0.570% | 74.6 | 4.34 |
| Proactive rule (linear AR) | 0.940 | -2.2% (-6.3, +2.8) | 1.9% / 3.5% / 7.1% | 0.325% | 58.7 | 3.68 |
| Cost-aware rule (quantile) | 0.951 | -1.1% (-5.5, +3.9) | 0.8% / 4.1% / 12.5% | 0.471% | 56.7 | 3.55 |
| Proactive rule (STGCN) | 0.995 | +0.9% (-4.8, +8.1) | 0.5% / 2.8% / 10.9% | 0.658% | 61.4 | 3.78 |
| Proactive rule (Graph WaveNet) | 0.920 | -4.8% (-7.1, -2.1) | 0.9% / 1.6% / 5.7% | 0.307% | 61.6 | 3.82 |
| Proactive rule (DCRNN) | 0.915 | -5.0% (-8.4, -0.6) | 1.6% / 1.5% / 9.3% | 0.432% | 58.9 | 3.66 |
| Proactive rule (SAGATx) | 0.897 | -6.4% (-8.8, -3.6) | 1.1% / 2.3% / 6.6% | 0.281% | 58.6 | 3.63 |
| Oracle rule (true future) | 0.744 | -21.2% (-23.1, -19.2) | 0.8% / 0.7% / 0.6% | 0.096% | 52.6 | 3.36 |

## delay

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|

## periods

| Strategy | Before holidays (19 Dec–23 Dec): vs reactive | Holidays (24 Dec–01 Jan): vs reactive |
|:--|--:|--:|
| Reactive rule (persistence) | baseline | baseline |
| Threshold autoscaler (Kubernetes HPA) | +1.8% (-1.1, +4.0) | -2.0% (-3.5, -0.4) |
| Scheduled rule (climatology) | +0.0% (-6.3, +6.8) | +24.9% (+15.6, +34.7) |
| Proactive rule (linear AR) | -8.3% (-10.1, -7.1) | +2.7% (-3.0, +8.7) |
| Cost-aware rule (quantile) | -5.6% (-8.8, -2.3) | +2.4% (-4.5, +9.2) |
| Proactive rule (STGCN) | -5.4% (-8.8, -1.1) | +6.0% (-3.1, +15.5) |
| Proactive rule (Graph WaveNet) | -8.0% (-10.4, -6.4) | -2.1% (-5.1, +0.9) |
| Proactive rule (DCRNN) | -9.3% (-10.7, -8.3) | -1.5% (-6.9, +4.3) |
| Proactive rule (SAGATx) | -8.9% (-11.0, -7.2) | -4.3% (-8.1, -0.6) |
| Oracle rule (true future) | -19.0% (-21.9, -16.3) | -22.9% (-24.4, -21.4) |

