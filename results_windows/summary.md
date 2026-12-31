## Pooled cost

Pooled over 9 windows (r25c25, r25c45, r25c65, r45c25, r45c45, r45c65, r65c25, r65c45, r65c65); intervals resample test days, all windows together.

| Strategy | vs reactive | vs reactive, before holidays | vs reactive, holidays | vs linear AR rule |
|:--|--:|--:|--:|--:|
| Reactive rule (persistence) | +0.0% (+0.0, +0.0) | +0.0% (+0.0, +0.0) | +0.0% (+0.0, +0.0) | +3.1% (+0.1, +5.9) |
| Threshold autoscaler (Kubernetes HPA) | +0.1% (-0.8, +0.9) | +0.9% (-0.7, +2.1) | -0.5% (-1.2, +0.1) | +3.2% (+0.1, +5.9) |
| Proactive rule (linear AR) | -3.0% (-5.6, -0.0) | -6.2% (-8.3, -4.2) | -0.6% (-4.3, +3.0) | +0.0% (+0.0, +0.0) |
| Cost-aware rule (quantile) | -3.8% (-6.3, -1.0) | -6.0% (-8.1, -4.4) | -2.1% (-6.1, +1.7) | -0.8% (-2.1, +0.2) |
| Proactive rule (STGCN) | +0.4% (-3.5, +5.0) | -5.4% (-7.0, -4.0) | +4.8% (-0.8, +10.3) | +3.5% (+1.3, +5.9) |
| Proactive rule (Graph WaveNet) | -2.4% (-5.6, +1.2) | -6.2% (-8.3, -4.6) | +0.5% (-4.3, +5.0) | +0.6% (-1.3, +2.3) |
| Proactive rule (DCRNN) | -2.9% (-6.2, +1.0) | -6.4% (-8.1, -5.2) | -0.2% (-5.7, +5.2) | +0.1% (-1.6, +1.8) |
| Proactive rule (SAGATx) | -6.1% (-7.9, -4.3) | -7.1% (-9.7, -5.2) | -5.4% (-8.1, -2.8) | -3.2% (-4.6, -1.9) |
| Oracle rule (true future) | -19.0% (-21.2, -16.6) | -16.6% (-21.6, -12.8) | -20.8% (-21.6, -20.0) | -16.5% (-20.0, -13.2) |

## Per window: cost change vs reactive

| Strategy | r25c25 | r25c45 | r25c65 | r45c25 | r45c45 | r45c65 | r65c25 | r65c45 | r65c65 | windows cheaper than reactive |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Reactive rule (persistence) | +0.0% | +0.0% | +0.0% | +0.0% | +0.0% | +0.0% | +0.0% | +0.0% | +0.0% | 0 significant, 0 in total |
| Threshold autoscaler (Kubernetes HPA) | -0.2% | -1.0% | +0.6% | -0.3% | +2.6% | +1.5% | -1.3% | -0.3% | +0.5% | 0 significant, 5 in total |
| Proactive rule (linear AR) | -2.4% | -1.1% | -4.4% | -6.2% | -3.6% | +2.8% | -5.1% | -2.2% | -3.3% | 4 significant, 8 in total |
| Cost-aware rule (quantile) | -4.6% | -4.1% | -2.7% | -5.8% | -1.6% | -4.4% | -4.7% | -1.1% | -4.4% | 6 significant, 9 in total |
| Proactive rule (STGCN) | -1.4% | -2.3% | -1.3% | -5.2% | +10.5% | +0.3% | +0.5% | +0.9% | +5.7% | 1 significant, 4 in total |
| Proactive rule (Graph WaveNet) | -3.2% | -3.1% | -4.7% | -4.4% | -0.1% | +0.5% | -2.2% | -4.8% | +3.3% | 5 significant, 7 in total |
| Proactive rule (DCRNN) | -3.0% | -4.2% | -1.1% | -6.4% | -0.5% | -1.4% | -2.0% | -5.0% | -2.5% | 4 significant, 9 in total |
| Proactive rule (SAGATx) | -4.5% | -5.6% | -6.9% | -7.8% | -5.8% | -3.5% | -7.2% | -6.4% | -7.5% | 9 significant, 9 in total |
| Oracle rule (true future) | -17.0% | -19.1% | -21.0% | -20.5% | -16.3% | -17.2% | -19.3% | -21.2% | -19.1% | 9 significant, 9 in total |

## Per window: forecast MAE (seed 0 off the centre window)

| Forecaster | r25c25 | r25c45 | r25c65 | r45c25 | r45c45 | r45c65 | r65c25 | r65c45 | r65c65 | mean | best in |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Linear AR + neighbours | 0.3661 | 0.3893 | 0.3244 | 0.2614 | 0.2370 | 0.2322 | 0.3297 | 0.3211 | 0.2757 | 0.3041 | 0 |
| GRU | 0.3617 | 0.3757 | 0.3246 | 0.2523 | 0.2356 | 0.2122 | 0.3399 | 0.3057 | 0.2703 | 0.2975 | 0 |
| STGCN | 0.3638 | 0.3849 | 0.3213 | 0.2622 | 0.2530 | 0.2409 | 0.3631 | 0.3060 | 0.2854 | 0.3089 | 0 |
| Graph WaveNet | 0.3425 | 0.3727 | 0.2956 | 0.2628 | 0.2162 | 0.2020 | 0.3225 | 0.2810 | 0.2676 | 0.2847 | 1 |
| DCRNN | 0.3562 | 0.3739 | 0.3224 | 0.2547 | 0.2263 | 0.2096 | 0.3434 | 0.2855 | 0.2729 | 0.2939 | 0 |
| SAGATx | 0.3537 | 0.3597 | 0.2937 | 0.2476 | 0.2056 | 0.1880 | 0.3063 | 0.2710 | 0.2487 | 0.2749 | 4 |
| SAGATx w/o graph | 0.3491 | 0.3569 | 0.2936 | 0.2509 | 0.2131 | 0.1906 | 0.3062 | 0.2703 | 0.2517 | 0.2758 | 4 |
| SAGATx w/o cross-slice | 0.3502 | 0.3606 | 0.2949 | 0.2498 | 0.2079 | 0.1913 | 0.3119 | 0.2705 | 0.2509 | 0.2764 | 0 |
| Persistence | 0.3904 | 0.4059 | 0.3266 | 0.2903 | 0.2340 | 0.2240 | 0.3479 | 0.2917 | 0.2918 | 0.3114 | 0 |
