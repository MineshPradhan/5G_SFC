## forecast

| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |
|:--|--:|--:|--:|--:|--:|--:|
| Persistence | 0.376 | 0.433 | 0.566 | 0.4583 | 0.909 | – |
| Seasonal naive (1 week) | 0.588 | 0.598 | 0.709 | 0.6317 | 1.597 | – |
| Climatology | 0.410 | 0.419 | 0.502 | 0.4435 | 1.621 | – |
| Linear AR | 0.293 | 0.337 | 0.448 | 0.3593 | 1.028 | – |
| Linear AR + neighbours | 0.280 | 0.324 | 0.443 | 0.3492 | 0.934 | – |
| GRU | 0.291 | 0.322 | 0.435 | 0.3493 ± 0.0007 | 0.925 | 90% |
| SAGATx | 0.256 | 0.294 | 0.425 | 0.3251 ± 0.0023 | 0.737 | 91% |
| SAGATx w/o graph | 0.290 | 0.320 | 0.434 | 0.3479 ± 0.0011 | 0.889 | 91% |
| SAGATx w/o cross-slice | 0.260 | 0.305 | 0.437 | 0.3339 ± 0.0024 | 0.803 | 91% |

## orchestration

| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 1.084 | baseline | 3.9% / 2.0% / 0.3% | 0.016% | 77.3 | 4.47 |
| Scheduled rule (climatology) | 1.346 | +24.5% (+20.4, +28.9) | 7.0% / 4.6% / 2.1% | 0.214% | 85.0 | 5.71 |
| Proactive rule (linear AR) | 1.082 | -0.2% (-1.0, +0.5) | 5.1% / 2.0% / 0.5% | 0.037% | 75.6 | 4.48 |
| Proactive rule (SAGATx) | 1.027 | -5.4% (-6.7, -4.2) | 2.4% / 1.5% / 0.2% | 0.004% | 74.7 | 4.41 |
| Oracle rule (true future) | 0.981 | -9.7% (-10.9, -8.6) | 1.5% / 1.3% / 0.1% | 0.002% | 71.7 | 4.37 |
| HMARL + SAGATx | 1.028 ± 0.001 | -5.4% (-6.5, -4.2) | 3.0% / 1.1% / 0.3% | 0.006% | 74.8 | 4.42 |
| HMARL + Persistence | 1.078 ± 0.002 | -0.5% (-1.2, +0.1) | 3.3% / 1.8% / 0.4% | 0.014% | 77.7 | 4.49 |
| Flat RL + SAGATx | 1.029 ± 0.001 | -5.3% (-6.3, -4.2) | 3.3% / 1.0% / 0.2% | 0.006% | 74.9 | 4.44 |

## delay

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|
| 1 bin | 1.029 | 1.342 | 1.034 | 1.008 | 0.974 |
| 2 bins | 1.084 | 1.346 | 1.082 | 1.027 | 0.981 |
| 3 bins | 1.146 | 1.354 | 1.135 | 1.054 | 0.993 |
| 4 bins | 1.201 | 1.360 | 1.183 | 1.081 | 1.003 |

