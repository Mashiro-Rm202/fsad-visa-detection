Direction E on the Part 3 model (A), six course categories, mean over shots and seeds (%). k-centre vs. random selection of the same number of bank patches. fit_s comes from the accuracy matrix (may include concurrent jobs); latency and memory: efficiency.md (step E5). Significance: round3_bootstrap_E.md.

| method                   | selector     |   budget |   configs |   image_auroc |   pixel_auroc |   aupro |   pixel_ap |   test_fpr |   test_fnr |   bank_patches |   fit_s |
|:-------------------------|:-------------|---------:|----------:|--------------:|--------------:|--------:|-----------:|-----------:|-----------:|---------------:|--------:|
| anomalydino_A_res448_672 | none (100 %) |     1    |        72 |         96.39 |         98.38 |   96.43 |      51    |      15.76 |      10.21 |         124400 |    3.19 |
| anomalydino_A_coreset50  | k-centre     |     0.5  |        72 |         96.39 |         98.38 |   96.41 |      51    |      16    |      10.29 |          62200 |   82.31 |
| anomalydino_A_coreset25  | k-centre     |     0.25 |        72 |         96.4  |         98.37 |   96.35 |      51.1  |      16.31 |      10.07 |          31100 |   40.71 |
| anomalydino_A_coreset10  | k-centre     |     0.1  |        72 |         96.53 |         98.3  |   96.18 |      51.15 |      16.15 |      10.03 |          12440 |   21.51 |
| anomalydino_A_random50   | random       |     0.5  |        72 |         96.37 |         98.3  |   96.35 |      50.38 |      15.83 |      10.19 |          62200 |    2.71 |
| anomalydino_A_random25   | random       |     0.25 |        72 |         96.18 |         98.19 |   96.25 |      49.57 |      15.16 |      10.79 |          31100 |    2.99 |
| anomalydino_A_random10   | random       |     0.1  |        72 |         95.96 |         97.97 |   96    |      47.99 |      14.92 |      11.97 |          12440 |    3.06 |
