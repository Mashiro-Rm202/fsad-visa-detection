Per test image: infer_ms = all inference stages incl. feature extraction (cached features are charged their first measured extraction time); fit_s = memory-bank / model fit; peak_mem_mb = max CUDA allocator peak over runs

| dataset | method | shots | resolution | infer_ms | extract_ms | score_ms | align_ms | fit_s | peak_mem_mb | bank_mb |
|---|---|---|---|---|---|---|---|---|---|---|
| visa | anomalydino_A_coreset10 | 1 | [448, 672] | 231.32 | 170.55 | 60.77 | nan | 2.45 | 174.06 | 4.86 |
| visa | anomalydino_A_coreset10 | 2 | [448, 672] | 233.45 | 170.55 | 62.91 | nan | 4.53 | 235.52 | 9.72 |
| visa | anomalydino_A_coreset10 | 4 | [448, 672] | 241.89 | 170.55 | 71.34 | nan | 17.78 | 377.78 | 19.44 |
| visa | anomalydino_A_coreset10 | 8 | [448, 672] | 252.52 | 170.55 | 81.97 | nan | 61.28 | 663.11 | 38.87 |
| visa | anomalydino_A_half | 1 | [448, 672] | 167.23 | 84.27 | 82.96 | nan | 0.7 | 521.16 | 48.59 |
| visa | anomalydino_A_half | 2 | [448, 672] | 192.88 | 84.27 | 108.61 | nan | 0.62 | 905.36 | 97.19 |
| visa | anomalydino_A_half | 4 | [448, 672] | 223.94 | 65.77 | 158.17 | nan | 1.71 | 1156.37 | 194.38 |
| visa | anomalydino_A_half | 8 | [448, 672] | 319.83 | 65.77 | 254.07 | nan | 2.67 | 1390.37 | 388.75 |
| visa | anomalydino_A_max | 1 | [448, 672] | 279.63 | 196.07 | 83.56 | nan | 1.62 | 560.26 | 48.59 |
| visa | anomalydino_A_max | 2 | [448, 672] | 297.82 | 196.07 | 101.75 | nan | 1.43 | 943.34 | 97.19 |
| visa | anomalydino_A_max | 4 | [448, 672] | 342.42 | 196.07 | 146.35 | nan | 3.14 | 1195.35 | 194.38 |
| visa | anomalydino_A_max | 8 | [448, 672] | 491.73 | 196.07 | 295.66 | nan | 6.77 | 1429.35 | 388.75 |
| visa | anomalydino_A_norot672 | 1 | [448, 672] | 324.15 | 247.69 | 76.45 | nan | 0.78 | 298.17 | 19.14 |
| visa | anomalydino_A_norot672 | 2 | [448, 672] | 342.71 | 247.69 | 95.02 | nan | 0.66 | 288.71 | 38.29 |
| visa | anomalydino_A_norot672 | 4 | [448, 672] | 363.67 | 247.69 | 115.98 | nan | 1.42 | 474.77 | 76.58 |
| visa | anomalydino_A_norot672 | 8 | [448, 672] | 396.99 | 247.69 | 149.3 | nan | 3.19 | 663.03 | 153.16 |
| visa | anomalydino_layers8_11 | 1 | 448 | 140.65 | 82.01 | 58.64 | nan | 0.59 | 408.26 | 29.88 |
| visa | anomalydino_layers8_11 | 2 | 448 | 168.17 | 82.01 | 86.16 | nan | 0.76 | 315.84 | 59.75 |
| visa | anomalydino_layers8_11 | 4 | 448 | 176.0 | 82.01 | 94.0 | nan | 1.31 | 528.77 | 119.5 |
| visa | anomalydino_layers8_11 | 8 | 448 | 206.91 | 82.01 | 124.9 | nan | 2.68 | 768.78 | 239.0 |
| visa | anomalydino_max448 | 1 | 448 | 97.92 | 51.04 | 46.88 | nan | 0.5 | 258.32 | 14.94 |
| visa | anomalydino_max448 | 2 | 448 | 100.24 | 51.04 | 49.2 | nan | 0.47 | 278.59 | 29.88 |
| visa | anomalydino_max448 | 4 | 448 | 107.86 | 51.04 | 56.82 | nan | 0.91 | 454.52 | 59.75 |
| visa | anomalydino_max448 | 8 | 448 | 127.14 | 51.04 | 76.1 | nan | 1.92 | 622.53 | 119.5 |
| visa | template_diff_ecc_check | 1 | [485, 448] | 294.24 | nan | 9.24 | 285.0 | 0.01 | 1715.23 | nan |
| visa | template_diff_ecc_check | 1 | [492, 448] | 54.89 | nan | 11.36 | 43.53 | 0.02 | 1692.26 | nan |
| visa | template_diff_ecc_check | 1 | [504, 448] | 73.22 | nan | 10.92 | 62.3 | 0.01 | 1715.23 | nan |
| visa | template_diff_ecc_check | 1 | [537, 448] | 211.29 | nan | 11.77 | 199.52 | 0.01 | 1715.23 | nan |
| visa | template_diff_ecc_check | 1 | [672, 448] | 319.73 | nan | 15.8 | 303.93 | 0.01 | 1715.23 | nan |
| visa | template_diff_ecc_check | 2 | [485, 448] | 283.11 | nan | 9.28 | 273.83 | 0.03 | 1715.23 | nan |
| visa | template_diff_ecc_check | 2 | [492, 448] | 59.82 | nan | 13.15 | 46.66 | 0.02 | 1698.54 | nan |
| visa | template_diff_ecc_check | 2 | [504, 448] | 69.01 | nan | 10.71 | 58.29 | 0.03 | 1715.23 | nan |
| visa | template_diff_ecc_check | 2 | [537, 448] | 205.29 | nan | 12.2 | 193.1 | 0.02 | 1715.23 | nan |
| visa | template_diff_ecc_check | 2 | [672, 448] | 298.89 | nan | 16.21 | 282.68 | 0.02 | 1715.23 | nan |
| visa | template_diff_ecc_check | 4 | [485, 448] | 275.19 | nan | 9.48 | 265.71 | 0.04 | 1715.23 | nan |
| visa | template_diff_ecc_check | 4 | [492, 448] | 42.68 | nan | 10.83 | 31.86 | 0.05 | 1702.77 | nan |
| visa | template_diff_ecc_check | 4 | [504, 448] | 65.21 | nan | 10.83 | 54.38 | 0.04 | 1715.23 | nan |
| visa | template_diff_ecc_check | 4 | [537, 448] | 179.57 | nan | 11.67 | 167.9 | 0.05 | 1715.23 | nan |
| visa | template_diff_ecc_check | 4 | [672, 448] | 277.75 | nan | 16.33 | 261.42 | 0.05 | 1715.23 | nan |
| visa | template_diff_ecc_check | 8 | [485, 448] | 297.66 | nan | 10.14 | 287.52 | 0.09 | 1715.23 | nan |
| visa | template_diff_ecc_check | 8 | [492, 448] | 41.57 | nan | 11.15 | 30.42 | 0.09 | 1715.16 | nan |
| visa | template_diff_ecc_check | 8 | [504, 448] | 70.17 | nan | 12.06 | 58.11 | 0.1 | 1715.23 | nan |
| visa | template_diff_ecc_check | 8 | [537, 448] | 153.41 | nan | 11.35 | 142.06 | 0.08 | 1715.23 | nan |
| visa | template_diff_ecc_check | 8 | [672, 448] | 261.44 | nan | 15.86 | 245.58 | 0.1 | 1715.23 | nan |
| visa | template_diff_orb | 1 | [485, 448] | 27.48 | nan | 12.79 | 14.69 | 0.02 | 1717.47 | nan |
| visa | template_diff_orb | 1 | [492, 448] | 16.56 | nan | 11.93 | 4.63 | 0.02 | 1693.46 | nan |
| visa | template_diff_orb | 1 | [504, 448] | 17.38 | nan | 12.62 | 4.76 | 0.01 | 1717.47 | nan |
| visa | template_diff_orb | 1 | [537, 448] | 27.02 | nan | 14.21 | 12.81 | 0.01 | 1717.47 | nan |
| visa | template_diff_orb | 1 | [672, 448] | 54.07 | nan | 18.07 | 36.0 | 0.01 | 1717.47 | nan |
| visa | template_diff_orb | 2 | [485, 448] | 28.72 | nan | 13.33 | 15.39 | 0.03 | 1717.47 | nan |
| visa | template_diff_orb | 2 | [492, 448] | 21.31 | nan | 14.9 | 6.41 | 0.03 | 1699.46 | nan |
| visa | template_diff_orb | 2 | [504, 448] | 17.3 | nan | 12.67 | 4.63 | 0.03 | 1717.47 | nan |
| visa | template_diff_orb | 2 | [537, 448] | 26.42 | nan | 13.79 | 12.63 | 0.02 | 1717.47 | nan |
| visa | template_diff_orb | 2 | [672, 448] | 57.82 | nan | 18.7 | 39.12 | 0.03 | 1717.47 | nan |
| visa | template_diff_orb | 4 | [485, 448] | 29.81 | nan | 13.78 | 16.02 | 0.06 | 1717.47 | nan |
| visa | template_diff_orb | 4 | [492, 448] | 16.57 | nan | 11.83 | 4.74 | 0.04 | 1701.22 | nan |
| visa | template_diff_orb | 4 | [504, 448] | 17.29 | nan | 12.61 | 4.68 | 0.05 | 1717.47 | nan |
| visa | template_diff_orb | 4 | [537, 448] | 26.76 | nan | 13.81 | 12.95 | 0.05 | 1717.47 | nan |
| visa | template_diff_orb | 4 | [672, 448] | 57.43 | nan | 19.08 | 38.35 | 0.05 | 1717.47 | nan |
| visa | template_diff_orb | 8 | [485, 448] | 28.03 | nan | 13.17 | 14.86 | 0.11 | 1717.47 | nan |
| visa | template_diff_orb | 8 | [492, 448] | 16.72 | nan | 11.84 | 4.88 | 0.09 | 1715.21 | nan |
| visa | template_diff_orb | 8 | [504, 448] | 15.82 | nan | 11.52 | 4.3 | 0.09 | 1717.47 | nan |
| visa | template_diff_orb | 8 | [537, 448] | 28.23 | nan | 14.63 | 13.61 | 0.1 | 1717.47 | nan |
| visa | template_diff_orb | 8 | [672, 448] | 53.65 | nan | 17.49 | 36.16 | 0.1 | 1717.47 | nan |
