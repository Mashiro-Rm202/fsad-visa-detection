Independent cache-disabled benchmark, 4-shot seed 0, six categories.

Five normal and five anomalous test images per category, two warmups. Disk decoding excluded; all prediction stages included. No competing experiment workers.

Device: NVIDIA GeForce RTX 4060 Laptop GPU; CPU threads: 4; commit 9b9bccf.

| method | mean ms/image | accelerator peak MB |
|---|---:|---:|
| anomalydino_A_res448_672 | 221.46 | 1196.3 |
| anomalydino_A_coreset10 | 164.68 | 272.7 |
| anomalydino_A_coreset25 | 171.39 | 528.2 |
| anomalydino_A_coreset50 | 182.51 | 946.3 |
| anomalydino_A_random10 | 160.68 | 272.7 |
| anomalydino_A_random25 | 172.02 | 528.2 |
| anomalydino_A_random50 | 186.25 | 946.3 |

CUDA peak is the PyTorch allocator peak after warmup, including model and bank. CPU RSS in the detailed benchmark is a process-wide upper bound.

Accuracy-matrix fit times are retained in summary_coreset_budget.csv; per-run timing is in runs.jsonl. These include concurrency and cached-time replay. Only the independent E5 benchmark above supports latency comparisons.
