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
| Reactive rule (persistence) | 1.129 | baseline | 7.5% / 4.8% / 2.8% | 0.117% | 71.7 | 4.11 |
| Threshold autoscaler (Kubernetes HPA) | 1.109 | -1.6% (-3.5, +0.0) | 3.6% / 4.4% / 9.6% | 0.272% | 69.7 | 4.19 |
| Scheduled rule (climatology) | 1.216 | +3.5% (-3.3, +13.3) | 1.2% / 6.3% / 4.9% | 0.425% | 78.0 | 4.50 |
| Proactive rule (linear AR) | 1.045 | -8.5% (-12.6, -4.4) | 1.7% / 7.7% / 5.2% | 0.166% | 62.9 | 3.91 |
| Cost-aware rule (quantile) | 1.034 | -9.4% (-13.8, -4.7) | 1.3% / 5.2% / 10.0% | 0.285% | 64.2 | 3.89 |
| Proactive rule (STGCN) | 1.085 | -6.5% (-12.0, +0.5) | 1.9% / 5.8% / 10.0% | 0.469% | 65.0 | 4.00 |
| Proactive rule (Graph WaveNet) | 1.043 | -8.7% (-12.9, -4.2) | 1.4% / 6.5% / 10.2% | 0.339% | 62.1 | 3.79 |
| Proactive rule (DCRNN) | 1.078 | -7.0% (-11.6, -1.5) | 1.3% / 6.4% / 11.5% | 0.464% | 63.1 | 3.89 |
| Proactive rule (SAGATx) | 1.008 | -11.3% (-14.7, -8.1) | 1.5% / 5.2% / 7.1% | 0.199% | 63.1 | 3.94 |
| Oracle rule (true future) | 0.888 | -20.4% (-25.9, -15.0) | 2.7% / 4.3% / 2.2% | 0.043% | 57.9 | 3.56 |
| HMARL + SAGATx | 1.007 ± 0.002 | -11.4% (-14.8, -8.2) | 1.6% / 5.9% / 4.2% | 0.150% | 63.2 | 3.97 |
| HMARL + Persistence | 1.086 ± 0.002 | -3.8% (-5.2, -2.5) | 5.0% / 4.5% / 5.0% | 0.139% | 69.2 | 4.06 |
| Flat RL + SAGATx | 1.006 ± 0.001 | -11.4% (-14.8, -8.4) | 1.7% / 6.0% / 4.1% | 0.148% | 63.2 | 3.92 |

## delay

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|
| 1 bin | 0.996 | 1.210 | 1.010 | 0.976 | 0.873 |
| 2 bins | 1.129 | 1.216 | 1.045 | 1.008 | 0.888 |
| 3 bins | 1.186 | 1.224 | 1.050 | 1.027 | 0.903 |
| 4 bins | 1.283 | 1.238 | 1.064 | 1.044 | 0.923 |

## periods

| Strategy | Before holidays (19 Dec–23 Dec): vs reactive | Holidays (24 Dec–01 Jan): vs reactive |
|:--|--:|--:|
| Reactive rule (persistence) | baseline | baseline |
| Threshold autoscaler (Kubernetes HPA) | -0.0% (-1.9, +1.3) | -2.9% (-5.4, -0.6) |
| Scheduled rule (climatology) | -3.6% (-9.1, +1.4) | +9.9% (-1.3, +25.2) |
| Proactive rule (linear AR) | -8.9% (-12.8, -6.3) | -8.1% (-14.7, -0.3) |
| Cost-aware rule (quantile) | -9.6% (-15.4, -5.7) | -9.2% (-15.7, -0.8) |
| Proactive rule (STGCN) | -9.8% (-16.1, -5.9) | -3.6% (-12.6, +8.5) |
| Proactive rule (Graph WaveNet) | -9.2% (-15.1, -5.7) | -8.3% (-14.6, -0.0) |
| Proactive rule (DCRNN) | -9.1% (-14.4, -5.8) | -5.2% (-12.8, +4.6) |
| Proactive rule (SAGATx) | -9.7% (-15.8, -5.7) | -12.7% (-16.6, -8.4) |
| Oracle rule (true future) | -14.3% (-24.5, -7.7) | -26.0% (-27.3, -24.8) |
| HMARL + SAGATx | -9.9% (-16.2, -5.9) | -12.7% (-16.4, -8.7) |
| HMARL + Persistence | -3.2% (-5.6, -1.4) | -4.4% (-5.8, -2.9) |
| Flat RL + SAGATx | -9.8% (-16.2, -5.8) | -12.8% (-16.5, -9.1) |

