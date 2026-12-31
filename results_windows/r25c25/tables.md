## forecast

| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |
|:--|--:|--:|--:|--:|--:|--:|
| Persistence | 0.337 | 0.293 | 0.541 | 0.3904 | 1.183 | – |
| Seasonal naive (1 week) | 0.576 | 0.423 | 0.709 | 0.5696 | 1.785 | – |
| Climatology | 0.547 | 0.383 | 0.582 | 0.5041 | 1.967 | – |
| Linear AR | 0.375 | 0.260 | 0.473 | 0.3694 | 1.401 | – |
| Linear AR + neighbours | 0.371 | 0.256 | 0.471 | 0.3661 | 1.385 | – |
| GRU | 0.351 | 0.265 | 0.469 | 0.3617 | 1.537 | 91% |
| SAGATx | 0.349 | 0.249 | 0.463 | 0.3537 | 1.459 | 91% |
| SAGATx w/o graph | 0.342 | 0.244 | 0.461 | 0.3491 | 1.443 | 91% |
| SAGATx w/o cross-slice | 0.342 | 0.245 | 0.463 | 0.3502 | 1.442 | 91% |
| STGCN | 0.365 | 0.253 | 0.473 | 0.3638 | 1.589 | 88% |
| Graph WaveNet | 0.345 | 0.232 | 0.451 | 0.3425 | 1.459 | 91% |
| DCRNN | 0.341 | 0.255 | 0.473 | 0.3562 | 1.641 | 90% |

## orchestration

| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 1.578 | baseline | 3.5% / 7.8% / 9.8% | 1.317% | 78.9 | 4.45 |
| Threshold autoscaler (Kubernetes HPA) | 1.576 | -0.2% (-1.0, +0.6) | 3.3% / 9.3% / 9.5% | 1.292% | 76.7 | 4.54 |
| Scheduled rule (climatology) | 1.741 | +6.6% (+1.4, +12.7) | 4.9% / 6.9% / 16.4% | 2.156% | 84.2 | 4.78 |
| Proactive rule (linear AR) | 1.548 | -2.4% (-4.0, -0.9) | 3.5% / 8.8% / 11.0% | 1.321% | 74.5 | 4.48 |
| Cost-aware rule (quantile) | 1.517 | -4.6% (-6.2, -3.1) | 3.5% / 6.8% / 11.5% | 1.353% | 75.1 | 4.49 |
| Proactive rule (STGCN) | 1.584 | -1.4% (-4.2, +1.8) | 3.7% / 5.8% / 19.8% | 1.799% | 75.9 | 4.43 |
| Proactive rule (Graph WaveNet) | 1.545 | -3.2% (-5.1, -1.0) | 2.9% / 6.5% / 13.8% | 1.497% | 76.5 | 4.50 |
| Proactive rule (DCRNN) | 1.561 | -3.0% (-5.4, -0.4) | 3.6% / 6.6% / 15.9% | 1.640% | 75.0 | 4.44 |
| Proactive rule (SAGATx) | 1.516 | -4.5% (-5.9, -3.0) | 3.6% / 6.1% / 10.1% | 1.286% | 77.1 | 4.57 |
| Oracle rule (true future) | 1.303 | -17.0% (-18.5, -15.5) | 2.0% / 5.3% / 2.9% | 1.004% | 66.9 | 4.06 |

## delay

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|

## periods

| Strategy | Before holidays (19 Dec–23 Dec): vs reactive | Holidays (24 Dec–01 Jan): vs reactive |
|:--|--:|--:|
| Reactive rule (persistence) | baseline | baseline |
| Threshold autoscaler (Kubernetes HPA) | +1.2% (+0.5, +1.8) | -1.1% (-1.9, -0.4) |
| Scheduled rule (climatology) | -1.1% (-2.6, +0.9) | +11.5% (+5.0, +18.8) |
| Proactive rule (linear AR) | -4.0% (-4.7, -3.2) | -1.4% (-3.7, +0.6) |
| Cost-aware rule (quantile) | -5.5% (-7.4, -4.1) | -4.0% (-6.3, -2.0) |
| Proactive rule (STGCN) | -5.1% (-6.7, -3.5) | +1.0% (-2.9, +4.8) |
| Proactive rule (Graph WaveNet) | -5.3% (-6.5, -4.4) | -1.8% (-4.7, +1.0) |
| Proactive rule (DCRNN) | -5.7% (-6.4, -5.1) | -1.2% (-5.0, +2.1) |
| Proactive rule (SAGATx) | -5.9% (-7.2, -4.8) | -3.6% (-5.7, -1.8) |
| Oracle rule (true future) | -15.9% (-19.6, -13.1) | -17.7% (-18.6, -16.9) |

