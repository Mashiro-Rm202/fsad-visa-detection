Independent cache-disabled benchmark, 4-shot seed 0, six categories.

Five normal and five anomalous test images per category, two warmups. Disk decoding excluded; all prediction stages included. No competing experiment workers.

Device: NVIDIA GeForce RTX 4060 Laptop GPU; CPU threads: 4; commit 00bb91a.

| method | mean ms/image | accelerator peak MB |
|---|---:|---:|
| anomalydino | 79.30 | 455.5 |
| anomalydino_A_res448_672 | 231.19 | 1196.3 |
| anomalydino_A_norot672 | 178.94 | 475.7 |
| anomalydino_A_half | 162.46 | 1156.2 |
| anomalydino_A_norot672_half | 111.85 | 435.7 |
| anomalydino_A_coreset10 | 166.90 | 272.7 |

CUDA peak is the PyTorch allocator peak after warmup, including model and bank. CPU RSS in the detailed benchmark is a process-wide upper bound.

Accuracy-matrix timing tables are `summary_tables_efficiency.csv/.md` in this archive. Accuracy-matrix timings include concurrent experiment workers and cached extraction-time replay. One half-precision worker was interrupted to retain GPU memory headroom and then resumed; 30 completed configurations were preserved. The 60-second diagnostic mentioned by the inherited benchmark script belongs to the first-round history, not this round. Use only the independent cache-disabled R5 measurements for efficiency comparisons.
