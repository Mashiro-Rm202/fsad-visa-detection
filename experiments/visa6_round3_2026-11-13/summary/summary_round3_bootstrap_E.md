Image-AUROC difference (percentage points), paired bootstrap over test images (2000 rounds, stratified by label, same resample for both methods, all seeds and shots). p = two-sided bootstrap p-value (floor 1/rounds).

| comparison | scope | Δ (pp) | 95% CI | p |
|---|---|---:|---|---:|
| anomalydino_A_coreset10 vs anomalydino_A_random10 | 1-shot, 6-cat mean | +0.43 | [+0.04, +0.81] | 0.0270 |
| anomalydino_A_coreset10 vs anomalydino_A_random10 | 2-shot, 6-cat mean | +0.93 | [+0.55, +1.34] | 0.0005 |
| anomalydino_A_coreset10 vs anomalydino_A_random10 | 4-shot, 6-cat mean | +0.46 | [+0.14, +0.84] | 0.0070 |
| anomalydino_A_coreset10 vs anomalydino_A_random10 | 8-shot, 6-cat mean | +0.45 | [+0.17, +0.76] | 0.0010 |
| anomalydino_A_coreset10 vs anomalydino_A_random10 | all shots, 6-cat mean | +0.57 | [+0.30, +0.85] | 0.0005 |
| anomalydino_A_coreset10 vs anomalydino_A_random10 | candle (all shots) | +1.75 | [+0.98, +2.59] | 0.0005 |
| anomalydino_A_coreset10 vs anomalydino_A_random10 | capsules (all shots) | +0.19 | [-0.06, +0.52] | 0.1510 |
| anomalydino_A_coreset10 vs anomalydino_A_random10 | cashew (all shots) | +1.30 | [+0.32, +2.47] | 0.0110 |
| anomalydino_A_coreset10 vs anomalydino_A_random10 | chewinggum (all shots) | -0.04 | [-0.26, +0.17] | 0.6440 |
| anomalydino_A_coreset10 vs anomalydino_A_random10 | fryum (all shots) | +0.76 | [+0.12, +1.52] | 0.0190 |
| anomalydino_A_coreset10 vs anomalydino_A_random10 | pipe_fryum (all shots) | -0.54 | [-1.11, -0.05] | 0.0290 |
| anomalydino_A_random10 vs anomalydino_A_res448_672 | 1-shot, 6-cat mean | -0.20 | [-0.59, +0.20] | 0.3240 |
| anomalydino_A_random10 vs anomalydino_A_res448_672 | 2-shot, 6-cat mean | -0.75 | [-1.11, -0.42] | 0.0005 |
| anomalydino_A_random10 vs anomalydino_A_res448_672 | 4-shot, 6-cat mean | -0.40 | [-0.75, -0.09] | 0.0120 |
| anomalydino_A_random10 vs anomalydino_A_res448_672 | 8-shot, 6-cat mean | -0.33 | [-0.59, -0.09] | 0.0040 |
| anomalydino_A_random10 vs anomalydino_A_res448_672 | all shots, 6-cat mean | -0.42 | [-0.67, -0.18] | 0.0005 |
| anomalydino_A_random10 vs anomalydino_A_res448_672 | candle (all shots) | -1.37 | [-2.09, -0.77] | 0.0005 |
| anomalydino_A_random10 vs anomalydino_A_res448_672 | capsules (all shots) | -0.01 | [-0.26, +0.22] | 0.9260 |
| anomalydino_A_random10 vs anomalydino_A_res448_672 | cashew (all shots) | -1.36 | [-2.45, -0.37] | 0.0080 |
| anomalydino_A_random10 vs anomalydino_A_res448_672 | chewinggum (all shots) | -0.02 | [-0.25, +0.19] | 0.9230 |
| anomalydino_A_random10 vs anomalydino_A_res448_672 | fryum (all shots) | -0.36 | [-0.94, +0.17] | 0.1910 |
| anomalydino_A_random10 vs anomalydino_A_res448_672 | pipe_fryum (all shots) | +0.59 | [+0.12, +1.20] | 0.0080 |
| anomalydino_A_coreset25 vs anomalydino_A_random25 | 1-shot, 6-cat mean | +0.14 | [-0.15, +0.41] | 0.3240 |
| anomalydino_A_coreset25 vs anomalydino_A_random25 | 2-shot, 6-cat mean | +0.36 | [+0.12, +0.62] | 0.0005 |
| anomalydino_A_coreset25 vs anomalydino_A_random25 | 4-shot, 6-cat mean | +0.15 | [-0.08, +0.38] | 0.1920 |
| anomalydino_A_coreset25 vs anomalydino_A_random25 | 8-shot, 6-cat mean | +0.20 | [+0.03, +0.39] | 0.0220 |
| anomalydino_A_coreset25 vs anomalydino_A_random25 | all shots, 6-cat mean | +0.21 | [+0.05, +0.39] | 0.0110 |
| anomalydino_A_coreset25 vs anomalydino_A_random25 | candle (all shots) | +0.70 | [+0.25, +1.23] | 0.0020 |
| anomalydino_A_coreset25 vs anomalydino_A_random25 | capsules (all shots) | +0.08 | [-0.08, +0.27] | 0.3500 |
| anomalydino_A_coreset25 vs anomalydino_A_random25 | cashew (all shots) | +0.53 | [-0.16, +1.22] | 0.1300 |
| anomalydino_A_coreset25 vs anomalydino_A_random25 | chewinggum (all shots) | -0.04 | [-0.15, +0.05] | 0.3750 |
| anomalydino_A_coreset25 vs anomalydino_A_random25 | fryum (all shots) | +0.30 | [-0.06, +0.76] | 0.1060 |
| anomalydino_A_coreset25 vs anomalydino_A_random25 | pipe_fryum (all shots) | -0.29 | [-0.73, +0.07] | 0.1250 |
| anomalydino_A_coreset50 vs anomalydino_A_random50 | 1-shot, 6-cat mean | -0.09 | [-0.27, +0.08] | 0.2860 |
| anomalydino_A_coreset50 vs anomalydino_A_random50 | 2-shot, 6-cat mean | +0.06 | [-0.07, +0.21] | 0.3590 |
| anomalydino_A_coreset50 vs anomalydino_A_random50 | 4-shot, 6-cat mean | +0.06 | [-0.10, +0.22] | 0.4610 |
| anomalydino_A_coreset50 vs anomalydino_A_random50 | 8-shot, 6-cat mean | +0.05 | [-0.07, +0.18] | 0.4210 |
| anomalydino_A_coreset50 vs anomalydino_A_random50 | all shots, 6-cat mean | +0.02 | [-0.07, +0.11] | 0.6420 |
| anomalydino_A_coreset50 vs anomalydino_A_random50 | candle (all shots) | +0.12 | [-0.10, +0.36] | 0.2670 |
| anomalydino_A_coreset50 vs anomalydino_A_random50 | capsules (all shots) | -0.03 | [-0.16, +0.09] | 0.5790 |
| anomalydino_A_coreset50 vs anomalydino_A_random50 | cashew (all shots) | +0.09 | [-0.27, +0.47] | 0.6420 |
| anomalydino_A_coreset50 vs anomalydino_A_random50 | chewinggum (all shots) | -0.01 | [-0.09, +0.06] | 0.7910 |
| anomalydino_A_coreset50 vs anomalydino_A_random50 | fryum (all shots) | +0.04 | [-0.17, +0.28] | 0.7520 |
| anomalydino_A_coreset50 vs anomalydino_A_random50 | pipe_fryum (all shots) | -0.09 | [-0.34, +0.12] | 0.4150 |
| anomalydino_A_coreset50 vs anomalydino_A_res448_672 | 1-shot, 6-cat mean | +0.01 | [-0.07, +0.08] | 0.8890 |
| anomalydino_A_coreset50 vs anomalydino_A_res448_672 | 2-shot, 6-cat mean | -0.01 | [-0.07, +0.05] | 0.7090 |
| anomalydino_A_coreset50 vs anomalydino_A_res448_672 | 4-shot, 6-cat mean | -0.02 | [-0.09, +0.05] | 0.5330 |
| anomalydino_A_coreset50 vs anomalydino_A_res448_672 | 8-shot, 6-cat mean | +0.04 | [-0.01, +0.09] | 0.1550 |
| anomalydino_A_coreset50 vs anomalydino_A_res448_672 | all shots, 6-cat mean | +0.00 | [-0.03, +0.04] | 0.8610 |
| anomalydino_A_coreset50 vs anomalydino_A_res448_672 | candle (all shots) | +0.03 | [-0.04, +0.11] | 0.4790 |
| anomalydino_A_coreset50 vs anomalydino_A_res448_672 | capsules (all shots) | -0.00 | [-0.07, +0.06] | 0.9240 |
| anomalydino_A_coreset50 vs anomalydino_A_res448_672 | cashew (all shots) | +0.05 | [-0.08, +0.18] | 0.4580 |
| anomalydino_A_coreset50 vs anomalydino_A_res448_672 | chewinggum (all shots) | -0.03 | [-0.09, +0.01] | 0.2130 |
| anomalydino_A_coreset50 vs anomalydino_A_res448_672 | fryum (all shots) | +0.01 | [-0.06, +0.08] | 0.8040 |
| anomalydino_A_coreset50 vs anomalydino_A_res448_672 | pipe_fryum (all shots) | -0.04 | [-0.12, +0.04] | 0.3060 |
| anomalydino_A_coreset25 vs anomalydino_A_res448_672 | 1-shot, 6-cat mean | +0.05 | [-0.08, +0.18] | 0.4500 |
| anomalydino_A_coreset25 vs anomalydino_A_res448_672 | 2-shot, 6-cat mean | +0.03 | [-0.07, +0.13] | 0.5860 |
| anomalydino_A_coreset25 vs anomalydino_A_res448_672 | 4-shot, 6-cat mean | -0.04 | [-0.13, +0.05] | 0.4650 |
| anomalydino_A_coreset25 vs anomalydino_A_res448_672 | 8-shot, 6-cat mean | +0.01 | [-0.07, +0.09] | 0.8200 |
| anomalydino_A_coreset25 vs anomalydino_A_res448_672 | all shots, 6-cat mean | +0.01 | [-0.05, +0.07] | 0.6980 |
| anomalydino_A_coreset25 vs anomalydino_A_res448_672 | candle (all shots) | +0.11 | [-0.03, +0.27] | 0.1240 |
| anomalydino_A_coreset25 vs anomalydino_A_res448_672 | capsules (all shots) | +0.09 | [-0.03, +0.24] | 0.1450 |
| anomalydino_A_coreset25 vs anomalydino_A_res448_672 | cashew (all shots) | -0.12 | [-0.34, +0.09] | 0.2450 |
| anomalydino_A_coreset25 vs anomalydino_A_res448_672 | chewinggum (all shots) | -0.04 | [-0.12, +0.02] | 0.1930 |
| anomalydino_A_coreset25 vs anomalydino_A_res448_672 | fryum (all shots) | +0.10 | [-0.02, +0.26] | 0.1260 |
| anomalydino_A_coreset25 vs anomalydino_A_res448_672 | pipe_fryum (all shots) | -0.07 | [-0.20, +0.05] | 0.2530 |
| anomalydino_A_random50 vs anomalydino_A_res448_672 | 1-shot, 6-cat mean | +0.10 | [-0.07, +0.27] | 0.2640 |
| anomalydino_A_random50 vs anomalydino_A_res448_672 | 2-shot, 6-cat mean | -0.07 | [-0.21, +0.06] | 0.2580 |
| anomalydino_A_random50 vs anomalydino_A_res448_672 | 4-shot, 6-cat mean | -0.08 | [-0.21, +0.06] | 0.2930 |
| anomalydino_A_random50 vs anomalydino_A_res448_672 | 8-shot, 6-cat mean | -0.02 | [-0.15, +0.10] | 0.7790 |
| anomalydino_A_random50 vs anomalydino_A_res448_672 | all shots, 6-cat mean | -0.02 | [-0.10, +0.07] | 0.6530 |
| anomalydino_A_random50 vs anomalydino_A_res448_672 | candle (all shots) | -0.09 | [-0.31, +0.11] | 0.3900 |
| anomalydino_A_random50 vs anomalydino_A_res448_672 | capsules (all shots) | +0.03 | [-0.10, +0.16] | 0.6280 |
| anomalydino_A_random50 vs anomalydino_A_res448_672 | cashew (all shots) | -0.04 | [-0.35, +0.28] | 0.7810 |
| anomalydino_A_random50 vs anomalydino_A_res448_672 | chewinggum (all shots) | -0.02 | [-0.10, +0.04] | 0.5810 |
| anomalydino_A_random50 vs anomalydino_A_res448_672 | fryum (all shots) | -0.03 | [-0.26, +0.18] | 0.7570 |
| anomalydino_A_random50 vs anomalydino_A_res448_672 | pipe_fryum (all shots) | +0.05 | [-0.12, +0.28] | 0.5960 |
| anomalydino_A_random25 vs anomalydino_A_res448_672 | 1-shot, 6-cat mean | -0.09 | [-0.35, +0.17] | 0.4860 |
| anomalydino_A_random25 vs anomalydino_A_res448_672 | 2-shot, 6-cat mean | -0.34 | [-0.56, -0.12] | 0.0020 |
| anomalydino_A_random25 vs anomalydino_A_res448_672 | 4-shot, 6-cat mean | -0.18 | [-0.41, +0.02] | 0.0870 |
| anomalydino_A_random25 vs anomalydino_A_res448_672 | 8-shot, 6-cat mean | -0.19 | [-0.36, -0.03] | 0.0300 |
| anomalydino_A_random25 vs anomalydino_A_res448_672 | all shots, 6-cat mean | -0.20 | [-0.35, -0.06] | 0.0050 |
| anomalydino_A_random25 vs anomalydino_A_res448_672 | candle (all shots) | -0.59 | [-1.03, -0.17] | 0.0030 |
| anomalydino_A_random25 vs anomalydino_A_res448_672 | capsules (all shots) | +0.01 | [-0.17, +0.17] | 0.9380 |
| anomalydino_A_random25 vs anomalydino_A_res448_672 | cashew (all shots) | -0.65 | [-1.30, -0.09] | 0.0230 |
| anomalydino_A_random25 vs anomalydino_A_res448_672 | chewinggum (all shots) | +0.00 | [-0.10, +0.09] | 0.9030 |
| anomalydino_A_random25 vs anomalydino_A_res448_672 | fryum (all shots) | -0.20 | [-0.59, +0.14] | 0.2430 |
| anomalydino_A_random25 vs anomalydino_A_res448_672 | pipe_fryum (all shots) | +0.22 | [-0.07, +0.60] | 0.1510 |
