# Project 2 协作工作流程

全部 23 步中文提示词均保留。接手前先看 [进度表](STATUS.md)、[证据核对](EVIDENCE.md)、[实验协议](PROTOCOL.md) 和 [交接约定](CONVENTIONS.md)。已完成步骤复用结果，部分完成步骤只补验收缺项；完成新工作后更新状态并写 `handoffs/NN.md`。

当前代码基线 `ca0abb9914f07a57e88e5ba3f0adcfa0b5ab16dc`，核对日期 2026-11-04。当前主改进为 **B：参考库 PCA 前景筛选**，不是原先规划的 E。E 聚类 / coreset 压缩保留为独立待做扩展。已完成主线和扩展共 306 配置、48,960 图像预测；见 [发布结果](../../experiments/visa6_2026-11-04/README.md)。

B 参考库平均缩小 62.22%，4-shot 独立测速从 164.27 降到 103.09 ms/图，但图像 AUROC 平均下降 0.6554 个百分点。这是效率与精度的权衡，不是新发明的 PCA 算法或准确率提升。

对齐、AE、CLIP、A/C/D/E/F、十二类、pixel AP/AUPRO、鲁棒性均保留在范围内。A–F 是课程择一方向，本项目开展其余方向作为扩展。**不做 ArXiv，不增加 MVTec / wild 采集任务。**

## 使用提示词

> 请执行 `docs/workflow/prompts/NN-对应文件.md`。先读取共享协议、当前进度与已有证据，只补未完成工作；验证实际交付并更新交接。

## 步骤索引

| 步骤 | 提示词 | 依赖 / 复用条件 |
| --- | --- | --- |
| 01 | [环境与数据核验](prompts/01-environment-data.md) | 无 |
| 02 | [文献与概念](prompts/02-literature.md) | 无 |
| 03 | [数据清单与开发集](prompts/03-data-manifests.md) | 01；保留当前分段采样 |
| 04 | [统一评估及像素附加指标](prompts/04-evaluation.md) | 03 的已验证清单 |
| 05 | [官方 DINO 与本地复现](prompts/05-anomalydino.md) | 01、03、04 的已验证主线 |
| 06 | [模板与图像对齐](prompts/06-template-alignment.md) | 03、04、05 |
| 07 | [六类主线实验](prompts/07-required-experiments.md) | 05、06 的无对齐基线 |
| 08 | [B 前景筛选主改进](prompts/08-background-bank.md) | 07 |
| 09 | [自编码器](prompts/09-autoencoder.md) | 03、04；固定 2000 步 |
| 10 | [AnomalyCLIP](prompts/10-anomalyclip.md) | 03、04；MVTec 训练权重 |
| 11 | [A 多层 / 多尺度](prompts/11-multiscale.md) | 05、07 |
| 12 | [E 聚类 / coreset 压缩](prompts/12-memory-compression.md) | 05、07 |
| 13 | [C 合成缺陷与评分头](prompts/13-synthetic-defects.md) | 03、04、05 |
| 14 | [D 文本 / 视觉融合](prompts/14-feature-prompt-fusion.md) | 07、10 |
| 15 | [F 选择性预测](prompts/15-selective-prediction.md) | 03、04、07 |
| 16 | [十二类扩展](prompts/16-all-categories.md) | 03；逐方法实现验收后扩展 |
| 17 | [鲁棒性](prompts/17-robustness.md) | 各方法冻结配置 |
| 18 | [消融、效率与汇总](prompts/18-analysis-efficiency.md) | 07–17 的实际完成范围 |
| 19 | [校准、演示与录像](prompts/19-demo-calibration.md) | 03、05、08；可先补已有演示 |
| 20 | [流程图与困难案例](prompts/20-figures-failures.md) | 18、19 的已有产物 |
| 21 | [CVPR 报告](prompts/21-report.md) | 02、18、20；可先写主线 |
| 22 | [独立复现与仓库整理](prompts/22-reproducibility.md) | 分阶段核对，最终覆盖交付范围 |
| 23 | [最终打包与交接](prompts/23-delivery.md) | 19、21、22 |

已完成主线不会因文献、可选指标或额外扩展未完成而失效。不要为满足旧目录模板重复运行实验。新变更先保留旧结果并登记新的配置。

## 实际目录

- `fsad/`、`scripts/run.py`、`scripts/run_revised.py`：当前实现与运行入口。
- `configs/official_sources.json`：官方来源版本及源码哈希。
- `experiments/visa6_2026-11-04/`：已提交的图像分数、指标、环境、面板和演示静态证据。
- `results_revised/`：Git 忽略的完整运行结果，原始地图、AE 权重不随轻量发布传输。
- `data/`、`third_party/`：Git 忽略的资源；本机旧数据布局与本仓库转换器输出不同，见证据说明。
- `report/`、`docs/workflow/handoffs/`：报告与新工作交接。

公开图像分数可离线重算 image AUROC；pixel AUROC 独立重算需要原始地图或重新推理。本仓库已发布像素评价网格为 256×256；新增其他网格另列配置。
