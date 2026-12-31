## forecast

| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |
|:--|--:|--:|--:|--:|--:|--:|
| Persistence | 0.248 | 0.264 | 0.467 | 0.3266 | 1.311 | – |
| Seasonal naive (1 week) | 0.563 | 0.440 | 0.710 | 0.5709 | 1.953 | – |
| Climatology | 0.696 | 0.406 | 0.549 | 0.5500 | 2.111 | – |
| Linear AR | 0.311 | 0.245 | 0.432 | 0.3294 | 1.564 | – |
| Linear AR + neighbours | 0.303 | 0.241 | 0.429 | 0.3244 | 1.560 | – |
| GRU | 0.286 | 0.254 | 0.434 | 0.3246 | 1.892 | 91% |
| SAGATx | 0.266 | 0.214 | 0.400 | 0.2937 | 1.628 | 91% |
| SAGATx w/o graph | 0.268 | 0.213 | 0.399 | 0.2936 | 1.619 | 91% |
| SAGATx w/o cross-slice | 0.262 | 0.218 | 0.405 | 0.2949 | 1.597 | 91% |
| STGCN | 0.295 | 0.224 | 0.444 | 0.3213 | 2.088 | 87% |
| Graph WaveNet | 0.268 | 0.205 | 0.413 | 0.2956 | 1.905 | 86% |
| DCRNN | 0.288 | 0.236 | 0.443 | 0.3224 | 2.039 | 90% |

## orchestration

| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |
|:--|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | 1.304 | baseline | 3.2% / 5.0% / 9.1% | 0.793% | 75.2 | 4.30 |
| Scheduled rule (climatology) | 1.452 | +7.8% (+3.6, +13.0) | 2.7% / 4.4% / 13.6% | 1.602% | 81.7 | 4.69 |
| Proactive rule (linear AR) | 1.256 | -4.2% (-6.7, -1.6) | 2.3% / 7.3% / 9.9% | 0.824% | 67.8 | 4.12 |
| Cost-aware rule (quantile) | 1.280 | -2.7% (-5.8, +0.6) | 2.3% / 5.0% / 18.8% | 1.367% | 67.1 | 4.02 |
| Proactive rule (STGCN) | 1.326 | -1.3% (-5.0, +2.6) | 3.2% / 4.8% / 14.8% | 1.598% | 69.9 | 4.15 |
| Proactive rule (Graph WaveNet) | 1.296 | -1.7% (-5.1, +1.8) | 2.4% / 4.8% / 22.4% | 1.569% | 65.7 | 3.97 |
| Proactive rule (DCRNN) | 1.325 | -1.1% (-5.4, +3.5) | 3.2% / 6.0% / 16.3% | 1.575% | 67.3 | 4.08 |
| Proactive rule (SAGATx) | 1.221 | -6.9% (-9.3, -4.9) | 2.6% / 5.7% / 9.7% | 0.785% | 67.8 | 4.11 |
| Oracle rule (true future) | 1.023 | -21.0% (-24.7, -17.1) | 2.9% / 3.9% / 2.0% | 0.456% | 59.7 | 3.72 |

## delay

| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |
|:--|--:|--:|--:|--:|--:|

## periods

| Strategy | Before holidays (19 Dec–23 Dec): vs reactive | Holidays (24 Dec–01 Jan): vs reactive |
|:--|--:|--:|
| Reactive rule (persistence) | baseline | baseline |
| Scheduled rule (climatology) | +1.8% (-1.0, +5.4) | +12.6% (+7.4, +18.9) |
| Proactive rule (linear AR) | -4.6% (-7.2, -2.3) | -3.9% (-8.1, +0.3) |
| Cost-aware rule (quantile) | -2.8% (-4.9, -1.0) | -2.6% (-8.1, +3.2) |
| Proactive rule (STGCN) | -1.2% (-3.8, +1.5) | -1.4% (-7.4, +5.1) |
| Proactive rule (Graph WaveNet) | -1.8% (-3.2, -0.6) | -1.5% (-7.7, +4.4) |
| Proactive rule (DCRNN) | -0.8% (-3.1, +1.8) | -1.3% (-8.7, +6.8) |
| Proactive rule (SAGATx) | -5.3% (-8.1, -2.7) | -8.2% (-11.2, -5.4) |
| Oracle rule (true future) | -16.4% (-23.7, -11.1) | -24.7% (-26.0, -23.5) |

