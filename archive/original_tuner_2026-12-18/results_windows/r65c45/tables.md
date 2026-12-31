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
| Reactive rule (persistence) | 0.946 | baseline | 2.4% / 2.4% / 9.4% | 0.396% | 59.1 | 3.61 |
| Scheduled rule (climatology) | 1.131 | +14.7% (+6.2, +24.7) | 0.5% / 2.8% / 5.6% | 0.589% | 74.7 | 4.35 |
| Proactive rule (linear AR) | 0.942 | -1.6% (-5.4, +3.3) | 1.9% / 3.7% / 7.1% | 0.325% | 58.6 | 3.67 |
| Cost-aware rule (quantile) | 0.951 | -0.6% (-4.8, +4.1) | 0.8% / 4.1% / 12.5% | 0.471% | 56.7 | 3.55 |
| Proactive rule (STGCN) | 0.995 | +1.4% (-4.1, +8.2) | 0.5% / 2.8% / 10.9% | 0.658% | 61.4 | 3.78 |
| Proactive rule (Graph WaveNet) | 0.920 | -4.3% (-6.5, -1.7) | 0.9% / 1.6% / 5.7% | 0.307% | 61.6 | 3.82 |
| Proactive rule (DCRNN) | 0.915 | -4.5% (-7.7, -0.3) | 1.6% / 1.5% / 9.3% | 0.432% | 58.9 | 3.66 |
| Proactive rule (SAGATx) | 0.888 | -6.8% (-8.9, -4.3) | 1.5% / 1.5% / 6.5% | 0.280% | 58.7 | 3.68 |
| Oracle rule (true future) | 0.744 | -20.8% (-22.8, -18.7) | 0.8% / 0.7% / 0.6% | 0.096% | 52.6 | 3.36 |

## delay

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|

## periods

| Strategy | Before holidays (19 Dec–23 Dec): vs reactive | Holidays (24 Dec–01 Jan): vs reactive |
|:--|--:|--:|
| Reactive rule (persistence) | baseline | baseline |
| Scheduled rule (climatology) | +0.5% (-5.4, +6.8) | +26.2% (+17.3, +35.5) |
| Proactive rule (linear AR) | -7.6% (-9.5, -6.3) | +3.3% (-1.7, +9.0) |
| Cost-aware rule (quantile) | -5.2% (-8.3, -2.7) | +3.0% (-3.2, +9.6) |
| Proactive rule (STGCN) | -5.1% (-8.3, -1.5) | +6.6% (-2.0, +15.8) |
| Proactive rule (Graph WaveNet) | -7.7% (-9.8, -5.8) | -1.5% (-4.1, +1.1) |
| Proactive rule (DCRNN) | -8.9% (-10.3, -7.9) | -0.9% (-5.7, +4.7) |
| Proactive rule (SAGATx) | -10.0% (-11.6, -8.8) | -4.2% (-6.7, -1.4) |
| Oracle rule (true future) | -18.6% (-22.1, -15.9) | -22.5% (-24.0, -20.9) |

