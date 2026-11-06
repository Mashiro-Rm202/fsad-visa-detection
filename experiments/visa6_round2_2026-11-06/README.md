# 第二轮实机结果（2026-11-06）

方案：[round2_plan.md](../../docs/round2_plan.md)。运行代码：`00bb91a5d8b17788b9352a416da98de9a4f3742c`，分支 `claude/nice-dirac-z091c9`。本机环境见 [environment.json](environment.json)。

- 新增 576 个完整配置（8组 × 6类 × 4个shot × 3个seed），92,160 条逐图预测。
- 校准 144 组：80组复用已验证的旧运行数值、只补参考图文件名元数据；64组在新版上重新计算。详见 [reused_calibration.json](reused_calibration.json)。
- 独立测速 36 个“方法×类别”组合、360次预测；cache关闭，4-shot、seed 0，每类5正常+5异常、2次预热。
- 第一轮504个metrics及246个已发布记录/划分文件保持原样；复算检查见 [audit.json](audit.json)。热力图、数据和权重未提交。

## Conclusions

主结论保持方向 A（448+672、默认 top-1% 聚合）。第二轮按预先固定方案完整报告正负结果，不根据测试集改方向或参数。以下差值为图像AUROC的百分点，95% CI与p来自同一测试图配对、按标签分层的2000轮bootstrap（seed 0），共享所有shot/seed的重采样。p未作多重比较校正；各项CI不代表延迟或像素指标的CI。

### R0 / R2：聚合方式

- R0主假设，A平滑热力图 `map_max` 对当前分数：+0.372 pp，95% CI [-0.238, +0.981]，p=0.2430。
- R0原版448 `map_max`：-0.168 pp，95% CI [-0.765, +0.440]，p=0.5970。
- R0次要对照 A `map_top01`：+0.856 pp，95% CI [+0.316, +1.391]，p=0.0030。它是平滑/量化后的热力图近似，不用于重新选择主方案。
- R2精确patch max，448对默认448：-1.101 pp，95% CI [-1.782, -0.383]，p=0.0010；A-max对默认A：-0.660 pp，95% CI [-1.359, +0.008]，p=0.0520。
- R0的融合/平滑图上取max，与R2在各分辨率patch上取max后融合，运算顺序不同；不能互相替代。R2的448-max显著下降；A-max点估计下降但95% CI包含0（p=0.052）。保留默认top-1%。两组的像素AUROC、AP、AUPRO与对应旧结果相同（数值容差见audit）。

来源：[score_aggregation_bootstrap.md](summary/score_aggregation_bootstrap.md)、[round2_bootstrap.md](summary/round2_bootstrap.md)。

### R1：20张校准图的误报偏差

- `anomalydino`：前20张阈值 FPR 14.44%；随机20张的中位数 8.43%、5–95%范围 [2.92, 20.57]%；100张阈值 6.41%。
- `anomalydino_A_res448_672`：前20张阈值 FPR 15.76%；随机20张的中位数 8.14%、5–95%范围 [2.92, 20.01]%；100张阈值 6.30%。

100张校准把整体FPR拉近5%，随机20张也存在较宽波动，支持小样本和固定前20张的选择效应共同影响。按类别仍有残留，例如chewinggum和pipe_fryum；不能宣称分布差异完全消失。随机20张范围是各配置抽样分位数范围的平均，不是总体95%置信区间；本项没有另算FPR总体CI。正式协议阈值保持不变。

来源：[calibration_gap.md](summary/calibration_gap.md)、[总体描述表](summary/calibration_gap_overall.csv)。

### R3 / R5：A的效率消融

- 672分支不做旋转扩充，对A：-0.138 pp，95% CI [-0.290, -0.024]，p=0.0150；对原版448：+0.575 pp，95% CI [+0.255, +0.906]，p=0.0010。
- 半精度，对A：-0.006 pp，95% CI [-0.019, +0.008]，p=0.4100。差异很小；这项是差异检验，未设置非劣效界值，不能据此宣称形式上的等效。
- 10% greedy k-center coreset，对A：+0.146 pp，95% CI [+0.046, +0.263]，p=0.0020；对原版448：+0.859 pp，95% CI [+0.502, +1.227]，p=0.0005。保留固定10%设置；bank压缩降低显存和推理开销，但构建额外耗时。
- coreset对A的像素AUROC -0.083 pp、AUPRO -0.245 pp；这些是点估计，不能把图像AUROC收益解释为所有指标均改善。

| 方法 | 独立测速 ms/图 | CUDA分配器峰值 MiB | 平均fit秒数 |
|---|---:|---:|---:|
| `anomalydino` | 79.30 | 455.5 | 1.233 |
| `anomalydino_A_res448_672` | 231.19 | 1196.3 | 4.062 |
| `anomalydino_A_norot672` | 178.94 | 475.7 | 1.494 |
| `anomalydino_A_half` | 162.46 | 1156.2 | 1.953 |
| `anomalydino_A_norot672_half` | 111.85 | 435.7 | 0.863 |
| `anomalydino_A_coreset10` | 166.90 | 272.7 | 12.282 |

672无旋转、半精度和coreset作为精度与资源的权衡报告，主A不替换。`A_norot672_half`仅执行预先设置的测速，没有全量精度实验，不能拼接两项单独精度来声称组合精度。测速仅4-shot/seed0小样本，不代表所有shot、类别或冷启动延迟；fit和初始化另计，没有另算测速CI。实际bank、fit和逐图延迟见[详细测速](summary/benchmark_cold_inference.json)。

![精度与延迟](summary/accuracy_latency_tradeoff.png)

来源：[效率汇总](summary/summary_efficiency.md)、[图与数值来源](summary/accuracy_latency_tradeoff.csv)、[bootstrap](summary/round2_bootstrap.md)。

### R3b：多层与多尺度

448层[8,11]对原版448：+0.203 pp，95% CI [-0.091, +0.489]，p=0.1690；对A：-0.509 pp，95% CI [-0.892, -0.125]，p=0.0090。作为方向A内部消融保留；不追加层组合或与A组合搜索。

### R4：ECC接受检查与ORB

- ECC接受检查对原ECC：+0.183 pp，95% CI [-0.273, +0.628]，p=0.4160；对不配准+open3：+6.956 pp，95% CI [+3.771, +9.992]，p=0.0005。
- candle图像AUROC对原ECC：+0.000 pp，95% CI [+0.000, +0.000]，p=1.0000。
- cashew像素AUROC：接受检查 35.173%，原ECC 35.173%，不配准 54.054%。这是点估计，没有像素bootstrap CI。
- ORB对原ECC：-8.615 pp，95% CI [-11.696, -5.560]，p=0.0005。完整保留负结果；大量配准失败并回退到原模板，纹理不足是可能原因，未单独验证。
- 接受检查未同时消除candle/cashew原有退步，不能按预定判读规则升级为新的主模板基线。各类别接受/拒绝/失败次数见[alignment_counts.csv](summary/alignment_counts.csv)；计数包含校准及测试调用，并在12个shot/seed运行间累加，不是独立测试图数。

来源：[bootstrap](summary/round2_bootstrap.md)、[各类别全shot指标](summary/all_shot_per_category.csv)。

## 文件与复核

- `runs.jsonl`、`predictions.csv.gz`：576组指标及逐图预测；`calibration_scores.jsonl`：144组训练正常图分数。
- `summary/`：R0/R1/R6/R5原始小汇总及新增描述性汇总/权衡图。全shot指标均为6类别、4shot、3seed等权平均；方差/CI定义见各原始汇总。
- `runtime_provenance.json`、`weights_and_hardware.json`：源代码/权重摘要、线程与调度记录。只调度资源，未改变模型、参考图或实验参数。精度矩阵有并发和缓存时间回放，效率结论仅使用最后独立R5；继承脚本中旧的60秒诊断说明在本归档中已更正。
- 统计p值的边界修正见 `statistical_correction.json` 和 `runtime_fixes.patch`；它不改变预测、点估计或置信区间。
- `manifest.json`：除自身外所有归档文件的SHA-256。归档文本采用LF；`.gitattributes`保留这些证据的原始字节。

本轮未运行Rbase：第一轮和本轮使用同一台4060、同一数据划分和同一权重。未修改第一轮已发布记录，也未运行方案外的额外精度组合。

为遵守运行指南“只提交新结果目录”的约定，统计修正代码以补丁随结果归档，源文件已恢复到上述运行提交。复现修正后的统计前，先在仓库根目录执行：

```bash
git apply experiments/visa6_round2_2026-11-06/runtime_fixes.patch
bash scripts/run_round2.sh R6 R7
```
