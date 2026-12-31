## forecast

| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |
|:--|--:|--:|--:|--:|--:|--:|
| Persistence | 0.288 | 0.254 | 0.415 | 0.3195 | 1.256 | – |
| Seasonal naive (1 week) | 0.473 | 0.383 | 0.543 | 0.4663 | 1.784 | – |
| Climatology | 0.549 | 0.363 | 0.468 | 0.4600 | 1.989 | – |
| Linear AR | 0.313 | 0.220 | 0.362 | 0.2983 | 1.412 | – |
| Linear AR + neighbours | 0.297 | 0.213 | 0.361 | 0.2903 | 1.427 | – |
| GRU | 0.296 | 0.208 | 0.368 | 0.2908 ± 0.0020 | 1.755 | 92% |
| SAGATx | 0.265 | 0.189 | 0.340 | 0.2649 ± 0.0004 | 1.520 | 92% |
| SAGATx w/o graph | 0.271 | 0.192 | 0.341 | 0.2681 ± 0.0007 | 1.514 | 92% |
| SAGATx w/o cross-slice | 0.267 | 0.195 | 0.343 | 0.2688 ± 0.0012 | 1.497 | 92% |
| STGCN | 0.310 | 0.216 | 0.374 | 0.3002 ± 0.0022 | 1.863 | 88% |
| Graph WaveNet | 0.272 | 0.189 | 0.360 | 0.2737 ± 0.0022 | 1.672 | 90% |
| DCRNN | 0.273 | 0.193 | 0.372 | 0.2796 ± 0.0020 | 1.838 | 90% |

## orchestration

| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 1.122 | baseline | 6.5% / 4.8% / 2.8% | 0.115% | 71.8 | 4.14 |
| Scheduled rule (climatology) | 1.216 | +4.1% (-2.7, +13.6) | 1.2% / 6.3% / 4.9% | 0.425% | 78.0 | 4.50 |
| Proactive rule (linear AR) | 1.089 | -4.0% (-7.4, +0.3) | 1.4% / 7.2% / 5.2% | 0.174% | 62.2 | 5.17 |
| Cost-aware rule (quantile) | 1.034 | -8.8% (-12.8, -4.5) | 1.3% / 5.2% / 10.0% | 0.285% | 64.2 | 3.89 |
| Proactive rule (STGCN) | 1.085 | -5.9% (-11.4, +1.1) | 1.9% / 5.8% / 10.0% | 0.469% | 65.0 | 4.00 |
| Proactive rule (Graph WaveNet) | 1.091 | -4.1% (-7.8, +0.3) | 2.3% / 6.4% / 7.6% | 0.320% | 60.8 | 5.15 |
| Proactive rule (DCRNN) | 1.078 | -6.5% (-11.0, -1.1) | 1.3% / 6.4% / 11.5% | 0.464% | 63.1 | 3.89 |
| Proactive rule (SAGATx) | 1.060 | -6.2% (-9.0, -3.5) | 2.6% / 5.7% / 3.0% | 0.141% | 62.5 | 5.16 |
| Oracle rule (true future) | 0.888 | -20.0% (-25.2, -14.7) | 2.7% / 4.3% / 2.2% | 0.043% | 57.9 | 3.56 |
| HMARL + SAGATx | 1.010 ± 0.003 | -10.6% (-14.0, -7.5) | 2.4% / 6.1% / 3.2% | 0.139% | 62.8 | 4.00 |
| HMARL + Persistence | 1.093 ± 0.007 | -2.6% (-4.0, -1.3) | 5.7% / 4.6% / 4.3% | 0.130% | 69.5 | 4.07 |
| Flat RL + SAGATx | 1.057 ± 0.001 | -6.5% (-9.4, -3.7) | 2.9% / 5.5% / 3.0% | 0.142% | 62.5 | 5.12 |

## delay

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|
| 1 bin | 1.011 | 1.211 | 1.077 | 0.976 | 0.873 |
| 2 bins | 1.122 | 1.216 | 1.089 | 1.060 | 0.888 |
| 3 bins | 1.186 | 1.224 | 1.050 | 1.077 | 0.903 |
| 4 bins | 1.309 | 1.234 | 1.064 | 1.053 | 0.923 |

## periods

| Strategy | Before holidays (19 Dec–23 Dec): vs reactive | Holidays (24 Dec–01 Jan): vs reactive |
|:--|--:|--:|
| Reactive rule (persistence) | baseline | baseline |
| Scheduled rule (climatology) | -3.6% (-9.2, +1.4) | +11.1% (+0.2, +25.6) |
| Proactive rule (linear AR) | -5.2% (-9.1, -2.4) | -2.8% (-8.5, +4.7) |
| Cost-aware rule (quantile) | -9.6% (-15.4, -5.7) | -8.2% (-13.9, -0.5) |
| Proactive rule (STGCN) | -9.7% (-16.1, -5.9) | -2.5% (-11.4, +8.8) |
| Proactive rule (Graph WaveNet) | -4.0% (-8.3, -1.3) | -4.1% (-9.5, +4.0) |
| Proactive rule (DCRNN) | -9.1% (-14.4, -5.9) | -4.1% (-11.5, +5.3) |
| Proactive rule (SAGATx) | -5.1% (-10.1, -1.9) | -7.1% (-10.3, -3.0) |
| Oracle rule (true future) | -14.3% (-24.5, -7.7) | -25.1% (-26.1, -24.2) |
| HMARL + SAGATx | -9.1% (-16.5, -4.7) | -11.9% (-14.9, -8.6) |
| HMARL + Persistence | -2.2% (-4.8, -0.1) | -2.9% (-4.4, -1.5) |
| Flat RL + SAGATx | -5.2% (-10.3, -2.0) | -7.7% (-10.7, -3.6) |

