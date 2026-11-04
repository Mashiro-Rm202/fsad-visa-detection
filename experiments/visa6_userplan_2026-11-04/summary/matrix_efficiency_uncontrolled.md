Per test image: infer_ms = all inference stages incl. feature extraction (cached features are charged their first measured extraction time); fit_s = memory-bank / model fit; peak_mem_mb = max CUDA allocator peak over runs

| dataset | method | shots | resolution | infer_ms | extract_ms | score_ms | align_ms | fit_s | peak_mem_mb | bank_mb |
|---|---|---|---|---|---|---|---|---|---|---|
| visa | anomalydino | 1 | 448 | 115.63 | 65.19 | 50.44 | nan | 0.62 | 258.32 | 14.94 |
| visa | anomalydino | 2 | 448 | 121.55 | 65.19 | 56.36 | nan | 0.6 | 278.59 | 29.88 |
| visa | anomalydino | 4 | 448 | 150.01 | 65.19 | 84.82 | nan | 1.62 | 454.52 | 59.75 |
| visa | anomalydino | 8 | 448 | 151.18 | 65.19 | 85.99 | nan | 2.29 | 622.53 | 119.5 |
| visa | anomalydino_A_res448_672 | 1 | [448, 672] | 256.56 | 175.22 | 81.34 | nan | 1.49 | 560.26 | 48.59 |
| visa | anomalydino_A_res448_672 | 2 | [448, 672] | 283.72 | 175.22 | 108.5 | nan | 1.6 | 943.34 | 97.19 |
| visa | anomalydino_A_res448_672 | 4 | [448, 672] | 340.16 | 175.22 | 164.94 | nan | 3.3 | 1195.35 | 194.38 |
| visa | anomalydino_A_res448_672 | 8 | [448, 672] | 621.32 | 175.22 | 446.1 | nan | 6.36 | 1429.35 | 388.75 |
| visa | anomalydino_A_res672 | 1 | 672 | 200.15 | 136.61 | 63.54 | nan | 1.17 | 509.24 | 33.66 |
| visa | anomalydino_A_res672 | 2 | 672 | 219.59 | 136.61 | 82.98 | nan | 1.15 | 907.34 | 67.31 |
| visa | anomalydino_A_res672 | 4 | 672 | 264.11 | 136.61 | 127.5 | nan | 2.16 | 1123.35 | 134.62 |
| visa | anomalydino_A_res672 | 8 | 672 | 347.51 | 136.61 | 210.9 | nan | 4.31 | 1285.35 | 269.25 |
| visa | anomalydino_B_refpca | 1 | 448 | 106.65 | 63.72 | 42.93 | nan | 0.67 | 258.32 | 14.94 |
| visa | anomalydino_B_refpca | 2 | 448 | 110.78 | 63.72 | 47.06 | nan | 0.62 | 278.59 | 29.88 |
| visa | anomalydino_B_refpca | 4 | 448 | 152.23 | 63.72 | 88.51 | nan | 1.4 | 454.52 | 59.75 |
| visa | anomalydino_B_refpca | 8 | 448 | 329.6 | 63.72 | 265.88 | nan | 2.53 | 622.53 | 119.5 |
| visa | anomalydino_official | 1 | 448 | nan | nan | nan | nan | nan | nan | nan |
| visa | anomalydino_official | 2 | 448 | nan | nan | nan | nan | nan | nan | nan |
| visa | anomalydino_official | 4 | 448 | nan | nan | nan | nan | nan | nan | nan |
| visa | anomalydino_official | 8 | 448 | nan | nan | nan | nan | nan | nan | nan |
| visa | template_diff | 1 | [485, 448] | 392.91 | nan | 11.8 | 381.1 | 0.01 | 1723.68 | nan |
| visa | template_diff | 1 | [492, 448] | 59.82 | nan | 11.84 | 47.98 | 0.02 | 1696.89 | nan |
| visa | template_diff | 1 | [504, 448] | 92.79 | nan | 13.35 | 79.44 | 0.01 | 1506.77 | nan |
| visa | template_diff | 1 | [537, 448] | 245.12 | nan | 12.69 | 232.43 | 0.02 | 1396.48 | nan |
| visa | template_diff | 1 | [672, 448] | 354.0 | nan | 16.42 | 337.58 | 0.02 | 1723.68 | nan |
| visa | template_diff | 2 | [485, 448] | 385.89 | nan | 12.3 | 373.58 | 0.03 | 1723.68 | nan |
| visa | template_diff | 2 | [492, 448] | 55.74 | nan | 11.91 | 43.83 | 0.03 | 1703.48 | nan |
| visa | template_diff | 2 | [504, 448] | 83.55 | nan | 12.64 | 70.92 | 0.03 | 1506.77 | nan |
| visa | template_diff | 2 | [537, 448] | 259.31 | nan | 14.42 | 244.88 | 0.03 | 1449.87 | nan |
| visa | template_diff | 2 | [672, 448] | 276.03 | nan | 14.23 | 261.8 | 0.02 | 1723.68 | nan |
| visa | template_diff | 4 | [485, 448] | 383.55 | nan | 12.76 | 370.79 | 0.06 | 1723.68 | nan |
| visa | template_diff | 4 | [492, 448] | 51.16 | nan | 12.75 | 38.41 | 0.06 | 1709.55 | nan |
| visa | template_diff | 4 | [504, 448] | 64.03 | nan | 10.53 | 53.49 | 0.04 | 1506.77 | nan |
| visa | template_diff | 4 | [537, 448] | 253.69 | nan | 15.69 | 238.0 | 0.06 | 1478.96 | nan |
| visa | template_diff | 4 | [672, 448] | 249.52 | nan | 14.07 | 235.45 | 0.04 | 1723.68 | nan |
| visa | template_diff | 8 | [485, 448] | 367.18 | nan | 12.1 | 355.08 | 0.12 | 1723.68 | nan |
| visa | template_diff | 8 | [492, 448] | 52.44 | nan | 13.97 | 38.47 | 0.12 | 1723.68 | nan |
| visa | template_diff | 8 | [504, 448] | 74.31 | nan | 12.26 | 62.05 | 0.1 | 1510.4 | nan |
| visa | template_diff | 8 | [537, 448] | 189.6 | nan | 13.31 | 176.29 | 0.12 | 1506.77 | nan |
| visa | template_diff | 8 | [672, 448] | 251.52 | nan | 14.74 | 236.78 | 0.09 | 1723.68 | nan |
| visa | template_diff_noalign_open3 | 1 | [485, 448] | 14.26 | nan | 14.02 | 0.24 | 0.02 | 1726.04 | nan |
| visa | template_diff_noalign_open3 | 1 | [492, 448] | 12.32 | nan | 12.12 | 0.2 | 0.02 | 1700.18 | nan |
| visa | template_diff_noalign_open3 | 1 | [504, 448] | 10.45 | nan | 10.26 | 0.19 | 0.01 | 1726.04 | nan |
| visa | template_diff_noalign_open3 | 1 | [537, 448] | 11.59 | nan | 11.38 | 0.21 | 0.01 | 1726.04 | nan |
| visa | template_diff_noalign_open3 | 1 | [672, 448] | 17.15 | nan | 16.9 | 0.25 | 0.02 | 1726.04 | nan |
| visa | template_diff_noalign_open3 | 2 | [485, 448] | 12.65 | nan | 12.41 | 0.25 | 0.04 | 1726.04 | nan |
| visa | template_diff_noalign_open3 | 2 | [492, 448] | 12.28 | nan | 12.05 | 0.24 | 0.03 | 1704.48 | nan |
| visa | template_diff_noalign_open3 | 2 | [504, 448] | 10.59 | nan | 10.39 | 0.21 | 0.03 | 1726.04 | nan |
| visa | template_diff_noalign_open3 | 2 | [537, 448] | 11.57 | nan | 11.34 | 0.23 | 0.02 | 1726.04 | nan |
| visa | template_diff_noalign_open3 | 2 | [672, 448] | 17.98 | nan | 17.7 | 0.27 | 0.03 | 1726.04 | nan |
| visa | template_diff_noalign_open3 | 4 | [485, 448] | 11.44 | nan | 11.2 | 0.24 | 0.06 | 1726.04 | nan |
| visa | template_diff_noalign_open3 | 4 | [492, 448] | 13.02 | nan | 12.77 | 0.25 | 0.06 | 1707.34 | nan |
| visa | template_diff_noalign_open3 | 4 | [504, 448] | 10.51 | nan | 10.29 | 0.22 | 0.05 | 1726.04 | nan |
| visa | template_diff_noalign_open3 | 4 | [537, 448] | 11.37 | nan | 11.14 | 0.22 | 0.04 | 1726.04 | nan |
| visa | template_diff_noalign_open3 | 4 | [672, 448] | 18.08 | nan | 17.79 | 0.29 | 0.07 | 1726.04 | nan |
| visa | template_diff_noalign_open3 | 8 | [485, 448] | 11.36 | nan | 11.09 | 0.27 | 0.12 | 1726.04 | nan |
| visa | template_diff_noalign_open3 | 8 | [492, 448] | 14.09 | nan | 13.8 | 0.29 | 0.14 | 1724.62 | nan |
| visa | template_diff_noalign_open3 | 8 | [504, 448] | 10.48 | nan | 10.25 | 0.23 | 0.1 | 1726.04 | nan |
| visa | template_diff_noalign_open3 | 8 | [537, 448] | 11.59 | nan | 11.35 | 0.25 | 0.09 | 1726.04 | nan |
| visa | template_diff_noalign_open3 | 8 | [672, 448] | 17.85 | nan | 17.54 | 0.3 | 0.14 | 1726.04 | nan |
