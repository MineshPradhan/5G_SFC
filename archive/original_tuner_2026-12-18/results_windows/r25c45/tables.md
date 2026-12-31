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
| Reactive rule (persistence) | 1.517 | baseline | 2.1% / 5.4% / 9.3% | 1.484% | 74.8 | 5.50 |
| Scheduled rule (climatology) | 1.617 | +3.4% (-1.4, +8.7) | 1.6% / 6.3% / 16.4% | 2.301% | 78.5 | 4.65 |
| Proactive rule (linear AR) | 1.463 | -4.1% (-6.7, -1.5) | 1.2% / 7.0% / 11.2% | 1.527% | 72.6 | 4.37 |
| Cost-aware rule (quantile) | 1.417 | -7.0% (-8.8, -5.1) | 1.2% / 5.4% / 14.6% | 1.648% | 70.0 | 4.27 |
| Proactive rule (STGCN) | 1.461 | -5.3% (-8.3, -2.2) | 2.1% / 4.4% / 16.9% | 1.943% | 71.4 | 4.32 |
| Proactive rule (Graph WaveNet) | 1.448 | -6.1% (-8.8, -3.4) | 2.7% / 6.0% / 15.9% | 1.785% | 68.6 | 4.15 |
| Proactive rule (DCRNN) | 1.424 | -7.1% (-9.4, -4.9) | 1.3% / 5.1% / 11.7% | 1.653% | 71.9 | 4.32 |
| Proactive rule (SAGATx) | 1.393 | -8.5% (-10.6, -6.6) | 3.2% / 5.5% / 9.2% | 1.392% | 70.1 | 4.24 |
| Oracle rule (true future) | 1.181 | -21.5% (-23.6, -19.6) | 1.7% / 3.4% / 2.2% | 1.111% | 62.0 | 3.88 |

## delay

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|

## periods

| Strategy | Before holidays (19 Dec–23 Dec): vs reactive | Holidays (24 Dec–01 Jan): vs reactive |
|:--|--:|--:|
| Reactive rule (persistence) | baseline | baseline |
| Scheduled rule (climatology) | -2.2% (-5.1, +0.3) | +7.1% (+0.1, +13.9) |
| Proactive rule (linear AR) | -6.6% (-8.7, -4.2) | -2.5% (-6.4, +0.8) |
| Cost-aware rule (quantile) | -7.9% (-9.6, -6.1) | -6.4% (-9.3, -3.7) |
| Proactive rule (STGCN) | -8.1% (-10.1, -6.3) | -3.4% (-8.1, +0.7) |
| Proactive rule (Graph WaveNet) | -7.8% (-10.6, -5.3) | -4.9% (-9.0, -1.2) |
| Proactive rule (DCRNN) | -8.2% (-10.7, -6.2) | -6.4% (-10.0, -3.2) |
| Proactive rule (SAGATx) | -8.4% (-10.9, -6.3) | -8.5% (-11.7, -5.8) |
| Oracle rule (true future) | -19.6% (-22.8, -16.6) | -22.8% (-25.2, -20.8) |

