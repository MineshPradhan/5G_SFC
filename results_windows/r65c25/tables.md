## forecast

| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |
|:--|--:|--:|--:|--:|--:|--:|
| Persistence | 0.296 | 0.261 | 0.487 | 0.3479 | 1.477 | – |
| Seasonal naive (1 week) | 0.509 | 0.414 | 0.711 | 0.5450 | 2.601 | – |
| Climatology | 0.583 | 0.403 | 0.594 | 0.5266 | 2.735 | – |
| Linear AR | 0.308 | 0.236 | 0.456 | 0.3334 | 1.902 | – |
| Linear AR + neighbours | 0.302 | 0.232 | 0.455 | 0.3297 | 1.891 | – |
| GRU | 0.301 | 0.246 | 0.473 | 0.3399 | 2.494 | 93% |
| SAGATx | 0.275 | 0.210 | 0.434 | 0.3063 | 1.971 | 93% |
| SAGATx w/o graph | 0.278 | 0.208 | 0.432 | 0.3062 | 1.960 | 93% |
| SAGATx w/o cross-slice | 0.282 | 0.214 | 0.440 | 0.3119 | 1.988 | 93% |
| STGCN | 0.325 | 0.262 | 0.502 | 0.3631 | 2.663 | 93% |
| Graph WaveNet | 0.277 | 0.209 | 0.481 | 0.3225 | 2.566 | 93% |
| DCRNN | 0.303 | 0.242 | 0.486 | 0.3434 | 2.609 | 92% |

## orchestration

| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 1.364 | baseline | 6.3% / 5.8% / 13.1% | 0.997% | 73.6 | 4.20 |
| Threshold autoscaler (Kubernetes HPA) | 1.344 | -1.3% (-3.1, +0.3) | 9.8% / 5.1% / 12.6% | 0.988% | 70.4 | 4.18 |
| Scheduled rule (climatology) | 1.484 | +4.7% (-1.2, +12.6) | 5.1% / 5.6% / 18.2% | 1.737% | 77.5 | 4.46 |
| Proactive rule (linear AR) | 1.302 | -5.1% (-7.8, -2.5) | 7.0% / 6.6% / 11.5% | 0.948% | 67.8 | 4.08 |
| Cost-aware rule (quantile) | 1.310 | -4.7% (-7.9, -1.5) | 8.5% / 6.7% / 15.9% | 1.132% | 64.2 | 3.91 |
| Proactive rule (STGCN) | 1.400 | +0.5% (-4.8, +6.9) | 7.4% / 4.5% / 20.2% | 1.612% | 71.3 | 4.24 |
| Proactive rule (Graph WaveNet) | 1.349 | -2.2% (-6.6, +2.7) | 7.5% / 4.7% / 23.1% | 1.635% | 65.4 | 3.98 |
| Proactive rule (DCRNN) | 1.356 | -2.0% (-6.7, +3.5) | 6.0% / 4.9% / 20.4% | 1.504% | 69.0 | 4.14 |
| Proactive rule (SAGATx) | 1.272 | -7.2% (-9.9, -4.7) | 7.9% / 5.5% / 11.4% | 0.908% | 66.7 | 4.06 |
| Oracle rule (true future) | 1.093 | -19.3% (-23.6, -15.4) | 4.5% / 5.6% / 4.7% | 0.555% | 60.0 | 3.66 |

## delay

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|

## periods

| Strategy | Before holidays (19 Dec–23 Dec): vs reactive | Holidays (24 Dec–01 Jan): vs reactive |
|:--|--:|--:|
| Reactive rule (persistence) | baseline | baseline |
| Threshold autoscaler (Kubernetes HPA) | -0.9% (-4.5, +1.8) | -1.7% (-3.2, +0.2) |
| Scheduled rule (climatology) | -3.7% (-5.9, -1.6) | +11.5% (+2.6, +22.0) |
| Proactive rule (linear AR) | -6.6% (-12.1, -2.6) | -3.8% (-6.8, -0.8) |
| Cost-aware rule (quantile) | -6.2% (-11.3, -1.9) | -3.4% (-7.8, +0.7) |
| Proactive rule (STGCN) | -6.0% (-11.2, -2.7) | +5.8% (-2.2, +14.4) |
| Proactive rule (Graph WaveNet) | -6.6% (-11.3, -2.6) | +1.2% (-5.3, +8.2) |
| Proactive rule (DCRNN) | -6.9% (-12.0, -3.4) | +2.0% (-5.1, +10.0) |
| Proactive rule (SAGATx) | -6.8% (-12.8, -2.6) | -7.4% (-10.2, -5.0) |
| Oracle rule (true future) | -15.9% (-25.1, -10.1) | -22.1% (-25.2, -19.0) |

