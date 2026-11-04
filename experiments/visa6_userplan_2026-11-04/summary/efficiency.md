Independent cache-disabled benchmark, 4-shot seed 0, six categories.

Five normal and five anomalous test images per category, two warmups. Disk decoding excluded; all prediction stages included. No competing experiment workers.

| method | mean ms/image | CUDA peak MB |
|---|---:|---:|
| anomalydino | 63.53 | 455.5 |
| anomalydino_A_res448_672 | 211.88 | 1196.3 |
| anomalydino_A_res672 | 167.60 | 1124.3 |
| anomalydino_B_refpca | 72.49 | 455.5 |
| template_diff | 156.29 | CPU |
| template_diff_noalign_open3 | 12.71 | CPU |

CUDA peak is the PyTorch allocator peak after warmup, including model and bank. CPU RSS in the detailed benchmark is a process-wide upper bound.

Original matrix timing is retained as `matrix_efficiency_uncontrolled.csv/.md`. It includes concurrent workers, cached-time replay and a scheduling pause; use the independent benchmark above for efficiency comparisons.
