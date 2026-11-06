Test FPR (%) at the 95th-percentile threshold, mean over shots and seeds. first20 = protocol threshold; random20 = random 20 other training normals (median, 5–95 % range); large_sample = all extra training normals. If large_sample is still far above 5 %, training and test normals differ (shift), not only small-sample noise.

| method                   | category   |   fpr_first20 |   fpr_random20_median |   fpr_random20_p05 |   fpr_random20_p95 |   fpr_large_sample |   ks_train_vs_test |   first20_vs_extra_ks_p |
|:-------------------------|:-----------|--------------:|----------------------:|-------------------:|-------------------:|-------------------:|-------------------:|------------------------:|
| anomalydino              | candle     |          18.3 |                  10.8 |                4.1 |               24.4 |                8.1 |              0.131 |                   0.164 |
| anomalydino              | capsules   |           5   |                   5.1 |                0.4 |               16   |                3.1 |              0.156 |                   0.317 |
| anomalydino              | cashew     |           2.5 |                   6.5 |                2.3 |               16.3 |                5.5 |              0.128 |                   0.205 |
| anomalydino              | chewinggum |          17.5 |                  10.8 |                5.5 |               25   |                9.2 |              0.161 |                   0.435 |
| anomalydino              | fryum      |          12.5 |                   6.2 |                1.7 |               19.8 |                4.7 |              0.129 |                   0.665 |
| anomalydino              | pipe_fryum |          30.8 |                  11.2 |                3.5 |               21.8 |                8   |              0.132 |                   0.017 |
| anomalydino_A_res448_672 | candle     |          22.6 |                   9.4 |                4.2 |               24   |                7.2 |              0.118 |                   0.048 |
| anomalydino_A_res448_672 | capsules   |           6   |                   4.6 |                0   |               16.5 |                3.1 |              0.183 |                   0.157 |
| anomalydino_A_res448_672 | cashew     |           2.2 |                   5   |                1.8 |               15.2 |                3.8 |              0.122 |                   0.325 |
| anomalydino_A_res448_672 | chewinggum |          18.3 |                  13   |                6   |               24.7 |               10   |              0.131 |                   0.473 |
| anomalydino_A_res448_672 | fryum      |          10.8 |                   6.7 |                0.8 |               18.7 |                5.2 |              0.178 |                   0.679 |
| anomalydino_A_res448_672 | pipe_fryum |          34.7 |                  10.2 |                4.7 |               21   |                8.5 |              0.121 |                   0.003 |
