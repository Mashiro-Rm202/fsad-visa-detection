# 第三轮实机结果（2026-11-13）

GPU运行代码 `9b9bccf64224c47113ce8ffa0e100e93215b0afc`，工作分支 `claude/nice-dirac-z091c9`。统计在此基础上增加了配对图像ID生成的兼容性修正（见下文），不改变分数、公式或随机种子。预先固定方案：[round3_plan.md](../../docs/round3_plan.md)。环境见 [environment.json](environment.json)。

- 1668个配置：E新增360，新增六类Part1/2/3共216，五种扰动×三种方法共1080，C0检查12。
- 276,072条逐图预测；独立测速42个方法×类别组合、420次预测。
- 原六类结果直接复用已发布记录；新六类参考/校准名单见 [splits/visa_extra](../../splits/visa_extra/)。
- 18:30按用户要求暂停并保留1630组，得到继续授权后补完38组；没有更改任何模型、参数、扰动强度或阈值规则。

## Conclusions

Part3主结果仍为方向A（448+672融合），不依据第三轮测试结果替换主方法或挑比例。下列差值为图像AUROC百分点；CI和p来自测试图层面的成对、标签分层bootstrap，2000轮、seed0，同一类别的所有shot/seed共享重采样。p未做多重比较校正；CI不代表独立新产线、像素指标或测速的区间。

### C0：一致性与100%直通

12个candle配置（3种方法×4个shot、seed0）逐图分数与第一轮完全一致，最大绝对差0，优于1e-4容差。A显式coreset=1.0，100%时恢复原方法。来源：[consistency_check.md](summary/summary_consistency_check.md)。

### E：同预算对照与预算曲线

主要比较k-center10%对随机10%：**+0.568 pp，95% CI [+0.304, +0.852]，p=0.0005**。主要比较的CI全部为正，支持同预算下k-center的选择有贡献。

随机10%对完整A：-0.422 pp，95% CI [-0.671, -0.176]，p=0.0005。
25%和50%的k-center对随机：+0.213 pp，95% CI [+0.046, +0.393]，p=0.0110；+0.021 pp，95% CI [-0.071, +0.111]，p=0.6420。

预算曲线为描述性结果，不据此选新比例；主E配置保留预注册10%。CPU bank存储量与CUDA分配器峰值分列；bank大小对应4-shot/seed0六类均值，精度对应72配置等权均值。测速不包含磁盘解码，fit与初始化另计，无测速CI；矩阵并发/缓存计时不用于效率结论。

| 选择 | 保留预算 | Image AUROC % | 独立ms/图 | CUDA峰值MiB | CPU bank MiB | 独立fit秒 |
|---|---:|---:|---:|---:|---:|---:|
| none (100 %) | 100% | 96.39 | 221.46 | 1196.3 | 194.4 | 3.98 |
| k-centre | 50% | 96.39 | 182.51 | 946.3 | 97.2 | 44.17 |
| k-centre | 25% | 96.40 | 171.39 | 528.2 | 48.6 | 24.42 |
| k-centre | 10% | 96.53 | 164.68 | 272.7 | 19.4 | 12.37 |
| random | 50% | 96.37 | 186.25 | 946.3 | 97.2 | 3.87 |
| random | 25% | 96.18 | 172.02 | 528.2 | 48.6 | 3.85 |
| random | 10% | 95.96 | 160.68 | 272.7 | 19.4 | 3.82 |

来源：[E成对统计](summary/summary_round3_bootstrap_E.md)、[预算表](summary/summary_coreset_budget.md)、[效率表](summary/summary_efficiency.md)、[联合数值表](summary/budget_efficiency.csv)。CPU bank大小仅为bank张量，不是进程总RAM。

![预算曲线](summary/summary_coreset_budget.png)

### T：新增六类留出检验与十二类汇总

新六类A对448：**+2.181 pp，95% CI [+1.610, +2.769]，p=0.0005**。新六类留出检验的CI全部为正，支持A的收益可推广到未用于选方法的类别。
十二类A对448：+1.447 pp，95% CI [+1.115, +1.779]，p=0.0005。

| 类别范围 | 方法 | Image AUROC % | Pixel AUROC % | AUPRO % |
|---|---|---:|---:|---:|
| course six | Part 1 template (ECC) | 63.43 ± 1.09 | 63.96 ± 0.26 | 45.69 ± 0.21 |
| course six | Part 2 AnomalyDINO 448 | 95.67 ± 0.33 | 98.01 ± 0.01 | 95.20 ± 0.15 |
| course six | Part 3 A (448+672) | 96.39 ± 0.15 | 98.38 ± 0.01 | 96.43 ± 0.12 |
| other six (new) | Part 1 template (ECC) | 67.77 ± 1.73 | 88.44 ± 0.40 | 59.72 ± 0.83 |
| other six (new) | Part 2 AnomalyDINO 448 | 86.29 ± 0.37 | 97.68 ± 0.06 | 89.76 ± 0.17 |
| other six (new) | Part 3 A (448+672) | 88.47 ± 0.25 | 98.10 ± 0.04 | 93.12 ± 0.06 |
| all twelve | Part 1 template (ECC) | 65.60 ± 1.35 | 76.20 ± 0.08 | 52.71 ± 0.52 |
| all twelve | Part 2 AnomalyDINO 448 | 90.98 ± 0.32 | 97.85 ± 0.03 | 92.48 ± 0.01 |
| all twelve | Part 3 A (448+672) | 92.43 ± 0.18 | 98.24 ± 0.01 | 94.78 ± 0.03 |

表中按类别/shot等权、先按seed汇总再给均值±seed标准差；不是bootstrap CI。逐shot、逐类别与其余Part1/2/3比较均保留，不改变课程六类主表。
来源：[留出六类统计](summary/summary_round3_bootstrap_twelve_other6.md)、[十二类统计](summary/summary_round3_bootstrap_twelve_all12.md)、[完整汇总](summary/summary_twelve_categories.md)。

### R：固定测试扰动

只扰动测试图，参考与20张校准图保持干净。亮度×0.7、模糊σ2（448尺度）、噪声σ0.08、JPEG质量30、旋转5°均事先固定。汇总表阈值差最大0，未重新校准。正常开发图强度说明是描述性结果，未据此调参；旋转同步变换真值掩码。

两个预设问题：扰动下A相对448是否仍有优势；A的变化相对448是否更好。差中差为(A扰动−A干净)−(448扰动−448干净)，正数表示A相对变化更有利，不能单凭正数认定两者均退化。

| 扰动 | 扰动下A−448 | 差中差 | 判读（名义95% CI） |
|---|---|---|---|
| brightness | +0.667 pp，95% CI [+0.346, +1.010]，p=0.0010 | -0.046 pp，95% CI [-0.188, +0.080]，p=0.5370 | A显著更高；变化差异未确立 |
| blur | +0.081 pp，95% CI [-0.629, +0.751]，p=0.7800 | -0.631 pp，95% CI [-1.375, +0.088]，p=0.0930 | A优势未确立；变化差异未确立 |
| noise | +0.358 pp，95% CI [-0.105, +0.825]，p=0.1180 | -0.355 pp，95% CI [-0.844, +0.118]，p=0.1480 | A优势未确立；变化差异未确立 |
| jpeg | +0.696 pp，95% CI [+0.223, +1.188]，p=0.0040 | -0.016 pp，95% CI [-0.468, +0.435]，p=0.9370 | A显著更高；变化差异未确立 |
| rotate | +0.490 pp，95% CI [+0.143, +0.851]，p=0.0005 | -0.223 pp，95% CI [-0.577, +0.138]，p=0.2280 | A显著更高；变化差异未确立 |

本轮A在变暗、JPEG和旋转条件下仍名义显著高于448；模糊、噪声条件下差异未确立。五种差中差的95% CI均包含0，不支持“A的退化显著更小”的论断。

各方法的干净→扰动变化：

| 扰动 | 方法 | Image AUROC变化 |
|---|---|---|
| brightness | `template_diff` | -5.824 pp，95% CI [-7.538, -4.022]，p=0.0005 |
| brightness | `anomalydino` | -0.053 pp，95% CI [-0.224, +0.110]，p=0.5320 |
| brightness | `anomalydino_A_res448_672` | -0.100 pp，95% CI [-0.258, +0.054]，p=0.1800 |
| blur | `template_diff` | -0.523 pp，95% CI [-1.403, +0.369]，p=0.2530 |
| blur | `anomalydino` | -2.464 pp，95% CI [-3.664, -1.333]，p=0.0005 |
| blur | `anomalydino_A_res448_672` | -3.095 pp，95% CI [-4.201, -1.972]，p=0.0005 |
| noise | `template_diff` | +0.692 pp，95% CI [+0.333, +1.054]，p=0.0005 |
| noise | `anomalydino` | -1.054 pp，95% CI [-1.978, -0.178]，p=0.0180 |
| noise | `anomalydino_A_res448_672` | -1.409 pp，95% CI [-2.328, -0.452]，p=0.0060 |
| jpeg | `template_diff` | +0.074 pp，95% CI [-0.214, +0.354]，p=0.6200 |
| jpeg | `anomalydino` | -4.057 pp，95% CI [-5.187, -2.976]，p=0.0005 |
| jpeg | `anomalydino_A_res448_672` | -4.074 pp，95% CI [-5.233, -2.965]，p=0.0005 |
| rotate | `template_diff` | -3.403 pp，95% CI [-4.602, -2.246]，p=0.0005 |
| rotate | `anomalydino` | +0.348 pp，95% CI [-0.221, +0.921]，p=0.2140 |
| rotate | `anomalydino_A_res448_672` | +0.125 pp，95% CI [-0.302, +0.533]，p=0.5460 |

Pixel AUROC、AUPRO、FPR、FNR的干净值、扰动值和差值均见[robustness.md](summary/summary_robustness.md)，这些像素/阈值指标为点估计，没有另算CI。噪声因缩放会被平均，不能与原图σ直接混为输入尺度噪声。噪声种子由类别和文件名固定。
来源：[鲁棒性成对统计](summary/summary_round3_bootstrap_robustness.md)、[正常开发图强度及掩码检查](summary/summary_robustness_devcheck.md)。

### 范围与限制

本轮不做C/D/F，不增加比例、强度或层组合；不做十二类鲁棒性。新六类只用本地复现作为Part2，依据第一轮72配置官方/复现图像AUROC一致的证据。所有结果来自同一台RTX4060、相同权重与协议；留出六类只覆盖当前VisA划分，不等同于跨域验证。

## 复核与文件

在原4060、按操作指南配置数据与权重路径后，完整复现入口为：

```bash
python -m pytest -q tests
FSAD_ROUND3_RESULTS=results_round3 FSAD_PACKAGE_DEST=experiments/visa6_round3_2026-11-13 bash scripts/run_round3.sh
```

本次按脚本的相同参数拆分GPU变体以调度资源，完成配置通过最后生成的metrics.json续跑跳过。C0失败时仍必须停止。

- [audit.json](audit.json)：完整网格、数据路径/标签、参考校准、逐图AUROC/AP和阈值操作点复算；像素指标检查有限值/范围，未从float16地图重算后替换原float32评估。
- `runs.jsonl`、`predictions.csv.gz`：全部1668组指标及逐图分数；`summary/`含原始统计、描述表和图；热力图与数据/权重保留本机，未提交。
- [runtime_provenance.json](runtime_provenance.json)、[weights_and_hardware.json](weights_and_hardware.json)：源码与权重指纹、线程、调度/暂停记录；[extra_split_manifest.json](extra_split_manifest.json)覆盖新增78份名单（LF规范化哈希）。
- [statistics_compatibility_fix.json](statistics_compatibility_fix.json)：十二类统计在输入ID生成时两次SIGSEGV，首次列表/pathlib改法仍在鲁棒性和验证中失败。最终用纯字符串replace/rsplit提取相同basename并对齐Series索引，避免此环境下的大批量路径解析。修正前已完成的E和留出六类统计共121行，修正后同种子重算逐字节一致。修正代码随本次结果提交，完整诊断日志保留本机；未声称已确定底层环境故障根因。
- [resource_checks.jsonl](resource_checks.jsonl)：资源巡检与并发决定；[pause_checkpoint_2026-11-13.json](pause_checkpoint_2026-11-13.json)为18:30暂停时的历史快照，非最终未完成状态。
- `manifest.json`校验归档所有文件（除自身），文本统一LF并由本地`.gitattributes`保留字节。第一、二轮已发布记录及原六类划分保持原样。
- 新六类名单固定为LF，防止Windows检出时转为CRLF而使WSL中的T0逐文件比对误报。
