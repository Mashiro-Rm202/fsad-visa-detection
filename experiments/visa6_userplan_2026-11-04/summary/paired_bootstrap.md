Image-AUROC difference (percentage points), paired bootstrap over test images (2000 rounds, stratified by label, same resample for both methods, all seeds and shots). p = two-sided bootstrap p-value (floor 1/rounds).

| comparison | scope | Δ (pp) | 95% CI | p |
|---|---|---:|---|---:|
| anomalydino_A_res448_672 vs anomalydino | 1-shot, 6-cat mean | +0.89 | [+0.51, +1.29] | 0.0005 |
| anomalydino_A_res448_672 vs anomalydino | 2-shot, 6-cat mean | +0.80 | [+0.43, +1.18] | 0.0005 |
| anomalydino_A_res448_672 vs anomalydino | 4-shot, 6-cat mean | +0.59 | [+0.27, +0.95] | 0.0010 |
| anomalydino_A_res448_672 vs anomalydino | 8-shot, 6-cat mean | +0.57 | [+0.27, +0.89] | 0.0005 |
| anomalydino_A_res448_672 vs anomalydino | all shots, 6-cat mean | +0.71 | [+0.41, +1.04] | 0.0005 |
| anomalydino_A_res448_672 vs anomalydino | candle (all shots) | +1.26 | [+0.45, +2.21] | 0.0030 |
| anomalydino_A_res448_672 vs anomalydino | capsules (all shots) | +1.08 | [+0.35, +2.08] | 0.0040 |
| anomalydino_A_res448_672 vs anomalydino | cashew (all shots) | +1.24 | [+0.26, +2.31] | 0.0120 |
| anomalydino_A_res448_672 vs anomalydino | chewinggum (all shots) | +0.08 | [-0.30, +0.50] | 0.7340 |
| anomalydino_A_res448_672 vs anomalydino | fryum (all shots) | +0.53 | [-0.12, +1.30] | 0.1140 |
| anomalydino_A_res448_672 vs anomalydino | pipe_fryum (all shots) | +0.09 | [-0.63, +0.83] | 0.7910 |
| anomalydino_A_res448_672 vs anomalydino_A_res672 | 1-shot, 6-cat mean | +0.53 | [+0.06, +0.98] | 0.0300 |
| anomalydino_A_res448_672 vs anomalydino_A_res672 | 2-shot, 6-cat mean | +0.37 | [-0.09, +0.79] | 0.1130 |
| anomalydino_A_res448_672 vs anomalydino_A_res672 | 4-shot, 6-cat mean | +0.44 | [+0.03, +0.85] | 0.0330 |
| anomalydino_A_res448_672 vs anomalydino_A_res672 | 8-shot, 6-cat mean | +0.37 | [+0.02, +0.73] | 0.0390 |
| anomalydino_A_res448_672 vs anomalydino_A_res672 | all shots, 6-cat mean | +0.43 | [+0.05, +0.80] | 0.0310 |
| anomalydino_A_res448_672 vs anomalydino_A_res672 | candle (all shots) | -0.27 | [-1.02, +0.49] | 0.4920 |
| anomalydino_A_res448_672 vs anomalydino_A_res672 | capsules (all shots) | +0.26 | [-0.48, +1.18] | 0.5610 |
| anomalydino_A_res448_672 vs anomalydino_A_res672 | cashew (all shots) | +0.31 | [-1.17, +1.72] | 0.6740 |
| anomalydino_A_res448_672 vs anomalydino_A_res672 | chewinggum (all shots) | +0.28 | [-0.20, +0.90] | 0.3080 |
| anomalydino_A_res448_672 vs anomalydino_A_res672 | fryum (all shots) | +0.78 | [-0.15, +1.85] | 0.1110 |
| anomalydino_A_res448_672 vs anomalydino_A_res672 | pipe_fryum (all shots) | +1.20 | [+0.41, +2.04] | 0.0040 |
| anomalydino_B_refpca vs anomalydino | 1-shot, 6-cat mean | -0.08 | [-0.17, -0.00] | 0.0410 |
| anomalydino_B_refpca vs anomalydino | 2-shot, 6-cat mean | -0.06 | [-0.13, +0.01] | 0.0820 |
| anomalydino_B_refpca vs anomalydino | 4-shot, 6-cat mean | -0.04 | [-0.12, +0.02] | 0.1540 |
| anomalydino_B_refpca vs anomalydino | 8-shot, 6-cat mean | -0.04 | [-0.11, +0.01] | 0.1010 |
| anomalydino_B_refpca vs anomalydino | all shots, 6-cat mean | -0.06 | [-0.12, -0.00] | 0.0370 |
| anomalydino_B_refpca vs anomalydino | candle (all shots) | -0.03 | [-0.17, +0.13] | 0.7470 |
| anomalydino_B_refpca vs anomalydino | capsules (all shots) | -0.08 | [-0.20, +0.01] | 0.0900 |
| anomalydino_B_refpca vs anomalydino | cashew (all shots) | -0.14 | [-0.35, -0.02] | 0.0140 |
| anomalydino_B_refpca vs anomalydino | chewinggum (all shots) | -0.01 | [-0.02, +0.01] | 0.6190 |
| anomalydino_B_refpca vs anomalydino | fryum (all shots) | -0.01 | [-0.08, +0.05] | 0.7050 |
| anomalydino_B_refpca vs anomalydino | pipe_fryum (all shots) | -0.08 | [-0.38, +0.13] | 0.5740 |
| template_diff vs template_diff_noalign_open3 | 1-shot, 6-cat mean | +5.21 | [+1.54, +8.87] | 0.0030 |
| template_diff vs template_diff_noalign_open3 | 2-shot, 6-cat mean | +7.37 | [+4.07, +10.81] | 0.0005 |
| template_diff vs template_diff_noalign_open3 | 4-shot, 6-cat mean | +8.84 | [+5.54, +12.27] | 0.0005 |
| template_diff vs template_diff_noalign_open3 | 8-shot, 6-cat mean | +5.67 | [+2.26, +9.05] | 0.0005 |
| template_diff vs template_diff_noalign_open3 | all shots, 6-cat mean | +6.77 | [+3.71, +9.80] | 0.0005 |
| template_diff vs template_diff_noalign_open3 | candle (all shots) | -5.94 | [-10.16, -1.62] | 0.0080 |
| template_diff vs template_diff_noalign_open3 | capsules (all shots) | +2.39 | [-0.27, +5.21] | 0.0890 |
| template_diff vs template_diff_noalign_open3 | cashew (all shots) | +5.38 | [-3.00, +14.18] | 0.2210 |
| template_diff vs template_diff_noalign_open3 | chewinggum (all shots) | +21.81 | [+12.48, +30.68] | 0.0005 |
| template_diff vs template_diff_noalign_open3 | fryum (all shots) | -0.50 | [-9.75, +8.20] | 0.9020 |
| template_diff vs template_diff_noalign_open3 | pipe_fryum (all shots) | +17.50 | [+8.47, +26.31] | 0.0005 |
