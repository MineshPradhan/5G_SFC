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
| Reactive rule (persistence) | 1.399 | baseline | 12.6% / 9.3% / 6.5% | 0.200% | 79.7 | 4.52 |
| Scheduled rule (climatology) | 1.554 | +12.8% (+6.0, +22.2) | 7.3% / 24.2% / 0.9% | 0.047% | 75.8 | 4.48 |
| Proactive rule (linear AR) | 1.337 | -4.0% (-6.7, -1.8) | 8.9% / 12.6% / 1.6% | 0.060% | 74.9 | 4.48 |
| Proactive rule (SAGATx) | 1.440 | +3.8% (+0.8, +5.7) | 3.6% / 19.6% / 3.2% | 0.055% | 75.8 | 4.52 |
| Oracle rule (true future) | 1.246 | -10.8% (-13.5, -8.8) | 7.3% / 8.8% / 6.7% | 0.081% | 72.8 | 4.42 |
| HMARL + SAGATx | 1.377 ± 0.019 | -1.4% (-4.5, +1.0) | 2.3% / 16.3% / 3.0% | 0.051% | 77.0 | 4.58 |
| HMARL + Persistence | 1.454 ± 0.012 | +4.2% (+0.4, +7.7) | 6.9% / 15.8% / 3.4% | 0.072% | 80.7 | 4.56 |
| Flat RL + SAGATx | 1.370 ± 0.011 | -1.8% (-5.2, +0.9) | 1.6% / 16.3% / 2.9% | 0.058% | 77.0 | 4.55 |

## delay

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|
| 1 bin | 1.380 | 1.544 | 1.321 | 1.396 | 1.226 |
| 2 bins | 1.399 | 1.554 | 1.337 | 1.440 | 1.246 |
| 3 bins | 1.557 | 1.566 | 1.357 | 1.415 | 1.259 |
| 4 bins | 1.602 | 1.582 | 1.391 | 1.452 | 1.272 |

