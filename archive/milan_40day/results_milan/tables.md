## forecast

| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |
|:--|--:|--:|--:|--:|--:|--:|
| Persistence | 0.317 | 0.257 | 0.371 | 0.3152 | 1.010 | – |
| Seasonal naive (1 week) | 0.383 | 0.212 | 0.389 | 0.3282 | 1.268 | – |
| Climatology | 0.305 | 0.191 | 0.292 | 0.2628 | 1.441 | – |
| Linear AR | 0.239 | 0.158 | 0.265 | 0.2210 | 1.089 | – |
| Linear AR + neighbours | 0.241 | 0.157 | 0.267 | 0.2217 | 1.123 | – |
| GRU | 0.248 | 0.159 | 0.266 | 0.2244 ± 0.0008 | 1.164 | 92% |
| SAGATx | 0.247 | 0.153 | 0.262 | 0.2208 ± 0.0003 | 1.133 | 93% |
| SAGATx w/o graph | 0.245 | 0.154 | 0.262 | 0.2203 ± 0.0006 | 1.122 | 93% |
| SAGATx w/o cross-slice | 0.244 | 0.154 | 0.263 | 0.2201 ± 0.0004 | 1.136 | 93% |

## orchestration

| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 1.408 | baseline | 10.9% / 7.5% / 12.3% | 0.311% | 81.9 | 4.60 |
| Scheduled rule (climatology) | 1.387 | -1.6% (-3.2, -0.0) | 10.6% / 8.7% / 2.7% | 0.224% | 81.7 | 4.73 |
| Proactive rule (linear AR) | 1.349 | -4.3% (-6.7, -2.5) | 8.8% / 9.0% / 10.1% | 0.131% | 78.3 | 4.60 |
| Proactive rule (SAGATx) | 1.328 | -5.9% (-9.2, -3.3) | 3.9% / 12.9% / 6.8% | 0.084% | 75.7 | 4.51 |
| Oracle rule (true future) | 1.246 | -11.8% (-16.1, -8.6) | 7.3% / 8.8% / 6.7% | 0.081% | 72.8 | 4.42 |
| HMARL + SAGATx | 1.383 ± 0.012 | -1.5% (-6.9, +2.5) | 3.7% / 15.9% / 4.1% | 0.060% | 76.5 | 4.56 |
| HMARL + Persistence | 1.480 ± 0.029 | +5.5% (+2.0, +8.7) | 6.8% / 15.8% / 4.6% | 0.073% | 82.4 | 4.65 |
| Flat RL + SAGATx | 1.369 ± 0.025 | -3.2% (-8.2, +0.9) | 2.6% / 16.1% / 2.1% | 0.070% | 76.4 | 4.54 |

## delay

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|
| 1 bin | 1.364 | 1.370 | 1.282 | 1.300 | 1.223 |
| 2 bins | 1.408 | 1.387 | 1.349 | 1.328 | 1.246 |
| 3 bins | 1.514 | 1.395 | 1.367 | 1.343 | 1.259 |
| 4 bins | 1.590 | 1.404 | 1.408 | 1.350 | 1.272 |

