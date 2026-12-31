# Audit of the first version

The original code was rerun unchanged. Its published numbers reproduce closely (57 overload steps against 84 in the README, 4,633 against 4,647 for reactive). The problem is what they measure.

| # | Finding | Evidence | Now |
|--:|:--|:--|:--|
| 1 | **The trained agent always does the same thing.** | Over 20 episodes it chose `SCALE_UP` in 12,000 of 12,000 slice decisions. A one-line "always scale up" policy scores identically: reward 332.6, 64 overloads. | Agents start from a tuned rule and are scored against it. |
| 2 | **Scaling up deleted traffic for free.** | `server_cpu[max_idx] -= 0.12` removed load with no cost, delay or destination. | Traffic is fixed by the trace; replicas cost cores and take time to start. Tested. |
| 3 | **The forecast never reached the agent.** | The "predicted demand" observation was `np.random.uniform(0.2, 0.9)`. Replacing it with a constant changes nothing. | Agents and rules read SAGATx output. Tested. |
| 4 | **There was no graph attention.** | `edge_index` was accepted and ignored. Permuting the neighbouring cells changes a cell's forecast by exactly 0.0. | Masked attention over grid neighbours. Tested. |
| 5 | **It was neither hierarchical nor multi-agent.** | One flat PPO policy. | An hourly site agent and three slice agents, with a flat ablation. |
| 6 | **The forecast baseline was too weak.** | Only persistence was compared. Averaging the last 12 values already gives 0.486 / 0.610 / 0.606 MAE against SAGATx's 0.479 / 0.597 / 0.591. | Five non-neural or recurrent baselines and two ablations. |
| 7 | **The data had nothing to predict.** | A fixed daily curve plus independent noise; test days fell on a weekend after weekday training. | Nine weeks, correlated noise, spreading events; split by whole weeks. |
| 8 | **The data was described as Telecom Italia.** | `download_data.py` only generated synthetic values. | Labelled synthetic, plus a loader for the real files. |
| 9 | Config, validation split, `dropout`, `num_layers` and the normalisation layer were unused; nothing in the environment was seeded. | Code reading. | All used; runs are seeded. |
| 10 | `setup_project.py` wrote **older** copies of every file to a hard-coded Windows path. | Code reading. | Removed. |

**Consequence:** "98.2% fewer SLA violations" and "58.6% lower fragmentation" came from findings 1 and 2, not from prediction or learning. They should not be used in a paper, thesis or presentation.
