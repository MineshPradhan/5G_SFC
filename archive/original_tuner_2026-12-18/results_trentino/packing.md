| Rule | Placement | Cost | Servers on | vs reactive rule (95% CI) | vs reactive, same version | vs SAGATx rule | vs HMARL + SAGATx |
|:--|:--|--:|--:|--:|--:|--:|--:|
| Reactive – Rule | always pack | 1.122 | 4.14 | +0.0% (+0.0, +0.0) | +0.0% (+0.0, +0.0) | +6.6% (+3.6, +9.9) | +11.8% (+8.0, +16.4) |
| Reactive – Re-checked rule | always pack | 1.129 | 4.11 | +0.6% (-0.2, +1.9) | +0.0% (+0.0, +0.0) | +7.2% (+3.8, +11.2) | +12.5% (+8.4, +17.5) |
| Reactive – Packing rule | always pack | 1.129 | 4.11 | +0.6% (-0.2, +1.9) | +0.0% (+0.0, +0.0) | +7.2% (+3.7, +11.2) | +12.5% (+8.3, +17.6) |
| Linear AR – Rule | always spread | 1.089 | 5.17 | -4.0% (-7.5, +0.2) | -4.0% (-7.4, +0.3) | +2.3% (+0.4, +5.0) | +7.4% (+4.4, +11.6) |
| Linear AR – Re-checked rule | always pack | 1.045 | 3.91 | -7.9% (-11.6, -4.1) | -8.5% (-12.6, -4.2) | -1.9% (-4.3, +1.0) | +2.9% (+0.2, +6.6) |
| Linear AR – Packing rule | pack below 80% load | 1.048 | 3.95 | -7.8% (-11.3, -3.7) | -8.3% (-12.3, -3.9) | -1.7% (-4.1, +1.1) | +3.1% (+0.4, +6.9) |
| SAGATx – Rule | always spread | 1.060 | 5.16 | -6.2% (-9.1, -3.5) | -6.2% (-9.0, -3.5) | +0.0% (+0.0, +0.0) | +4.9% (+3.3, +7.2) |
| SAGATx – Re-checked rule | always pack | 1.008 | 3.94 | -10.8% (-13.9, -7.9) | -11.3% (-14.8, -8.1) | -4.9% (-6.5, -3.6) | -0.2% (-0.9, +0.5) |
| SAGATx – Packing rule | always pack | 1.008 | 3.94 | -10.8% (-13.9, -7.9) | -11.3% (-14.8, -8.2) | -4.9% (-6.4, -3.6) | -0.2% (-0.8, +0.5) |
| Oracle – Rule | always pack | 0.888 | 3.56 | -20.0% (-25.2, -14.7) | -20.0% (-25.2, -14.7) | -14.7% (-19.4, -10.7) | -10.5% (-14.5, -7.2) |
| Oracle – Re-checked rule | always pack | 0.888 | 3.56 | -20.0% (-25.2, -14.8) | -20.4% (-25.9, -15.1) | -14.7% (-19.4, -10.7) | -10.5% (-14.5, -7.2) |
| Oracle – Packing rule | always pack | 0.888 | 3.56 | -20.0% (-25.2, -14.8) | -20.4% (-25.8, -15.0) | -14.7% (-19.4, -10.7) | -10.5% (-14.5, -7.2) |

HMARL + SAGATx (from metrics.json): cost 1.010, servers on 4.00, vs reactive rule -10.6% (-14.0, -7.5).

| Rule | Before holidays (19 Dec–23 Dec): vs reactive rule | Holidays (24 Dec–01 Jan): vs reactive rule |
|:--|--:|--:|
| Reactive – Rule | +0.0% (+0.0, +0.0) | +0.0% (+0.0, +0.0) |
| Reactive – Re-checked rule | +0.0% (-0.1, +0.2) | +1.1% (-0.4, +3.3) |
| Reactive – Packing rule | +0.0% (-0.1, +0.2) | +1.1% (-0.4, +3.2) |
| Linear AR – Rule | -5.2% (-9.1, -2.4) | -2.8% (-8.6, +4.7) |
| Linear AR – Re-checked rule | -8.9% (-12.8, -6.1) | -7.0% (-12.9, -0.1) |
| Linear AR – Packing rule | -8.6% (-12.5, -5.8) | -7.0% (-12.9, +0.2) |
| SAGATx – Rule | -5.1% (-10.1, -1.9) | -7.1% (-10.3, -3.0) |
| SAGATx – Re-checked rule | -9.7% (-15.8, -5.7) | -11.8% (-14.9, -8.1) |
| SAGATx – Packing rule | -9.7% (-15.8, -5.7) | -11.8% (-14.9, -8.1) |
| Oracle – Rule | -14.3% (-24.5, -7.7) | -25.1% (-26.1, -24.2) |
| Oracle – Re-checked rule | -14.3% (-24.5, -7.7) | -25.1% (-26.1, -24.2) |
| Oracle – Packing rule | -14.3% (-24.5, -7.7) | -25.1% (-26.1, -24.2) |
