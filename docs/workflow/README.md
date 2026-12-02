# Project 2 协作工作流程

共 23 步编号；第 13–15 步（C/D/F）经团队决定不做（2026-11-09），提示词已移除、可在 Git 历史 `2fc0dc2` 中查看，其余 20 步提示词保留。运行实验前先读 [操作指南](../RUNBOOK_zh.md)。接手前先看 [进度表](STATUS.md)、[证据核对](EVIDENCE.md)、[实验协议](PROTOCOL.md) 和 [交接约定](CONVENTIONS.md)。已完成步骤复用结果，部分完成步骤只补缺项；每次完成新工作后更新状态并写 `handoffs/NN.md`。

当前代码基线为主分支（2026-12-02：三轮实验、报告、Demo 和复现记录均已合并，仓库已公开）。当前 Part 3 主改进为 **A：448+672 多分辨率融合**；B 用参考特征拟合 PCA、筛选测试图前景，作为负向对照，没有压缩 bank。第一轮证据包含 **504 个配置、80,640 条测试预测**，位于 [第一轮结果](../../experiments/visa6_userplan_2026-11-04/README.md)；第二轮新增 **576 个配置、92,160 条预测**（聚合方式、校准误报、A 的轻量变体含 E coreset 10%、多层、ECC 接受检查与 ORB），位于 [第二轮结果](../../experiments/visa6_round2_2026-11-06/README.md)；第三轮新增 **1,668 个配置**（E 的等预算随机对照与预算曲线、留出六类、鲁棒性），位于 [第三轮结果](../../experiments/visa6_round3_2026-11-13/README.md)；Part 1 敏感性 42 个配置位于 [敏感性结果](../../experiments/visa6_template_sensitivity_2026-11-13/README.md)。四个归档合计 2,790 个配置。

A 相对 448 单尺度的平均提升为 Image AUROC +0.713、Pixel AUROC +0.374、AUPRO +1.233 个百分点；相对 672 单尺度仍有提升。A 的代价是独立测得 211.88 ms/图和 1196.3 MiB CUDA 峰值。B 的 image/pixel AUROC 分别下降 0.056/0.083 个百分点，负结果必须保留。

## 使用提示词

> 请执行 `docs/workflow/prompts/NN-对应文件.md`。先读取共享协议、当前进度和已有证据，只补未完成工作；验收实际交付并更新交接。

| 步骤 | 提示词 | 依赖 / 复用条件 |
| --- | --- | --- |
| 01 | [环境与数据核验](prompts/01-environment-data.md) | 无 |
| 02 | [文献与概念](prompts/02-literature.md) | 无 |
| 03 | [数据清单与开发集](prompts/03-data-manifests.md) | 01；保留当前抽样 |
| 04 | [统一评估及像素附加指标](prompts/04-evaluation.md) | 03；复用 504 组评价 |
| 05 | [官方 DINO 与本地复现](prompts/05-anomalydino.md) | 01、03、04 |
| 06 | [模板与图像对齐](prompts/06-template-alignment.md) | 03、04、05 |
| 07 | [六类主线实验](prompts/07-required-experiments.md) | 05、06 |
| 08 | [B 参考 PCA 与前景筛选对照](prompts/08-background-bank.md) | 07 |
| 09 | [自编码器](prompts/09-autoencoder.md) | 历史归档结果 |
| 10 | [AnomalyCLIP](prompts/10-anomalyclip.md) | 历史归档结果 |
| 11 | [A 多层 / 多尺度](prompts/11-multiscale.md) | 05、07；多尺度和多层（`layers=[8,11]`，第二轮）均已完成 |
| 12 | [E 聚类 / coreset 压缩](prompts/12-memory-compression.md) | 05、07 |
| 13–15 | C 合成缺陷 / D 文本视觉融合 / F 选择性预测：**不做**（团队决定） | — |
| 16 | [十二类扩展](prompts/16-all-categories.md) | 03；方法验收后扩展 |
| 17 | [鲁棒性](prompts/17-robustness.md) | 冻结方法配置 |
| 18 | [消融、效率与汇总](prompts/18-analysis-efficiency.md) | 07–17 的实际范围 |
| 19 | [校准、演示与录像](prompts/19-demo-calibration.md) | 03、05、07 |
| 20 | [流程图与困难案例](prompts/20-figures-failures.md) | 18、19 |
| 21 | [CVPR 报告](prompts/21-report.md) | 02、18、20 |
| 22 | [独立复现与仓库整理](prompts/22-reproducibility.md) | 分阶段核对 |
| 23 | [最终打包与交接](prompts/23-delivery.md) | 19、21、22 |

## 实际目录

- `fsad/`、`scripts/run.py`、`scripts/run_supplement.sh`：当前实现与运行入口。
- `experiments/visa6_userplan_2026-11-04/`：第一轮 504 配置的轻量证据、表格、图、面板和演示输出。
- `experiments/visa6_round2_2026-11-06/`：第二轮 576 配置、校准分数、独立测速和成对 bootstrap。
- `experiments/visa6_round3_2026-11-13/`：第三轮 1,668 配置（coreset 对照、留出六类、鲁棒性）。
- `experiments/visa6_template_sensitivity_2026-11-13/`：Part 1 设计选择 42 配置。
- `experiments/demo_and_reproduction_2026-12/`：4060 干净环境复现和 Demo 记录（视频和 zip 在开发分支 `claude/nice-dirac-z091c9`）。
- `report/`：CVPR 报告源码，表和图由 `report/make_assets.py` 从归档生成。
- `configs/local.env.example`、`docs/RUNBOOK_zh.md`：本机设置模板和运行指南（不要在代码里写死路径）。
- `experiments/history/main_ca0abb9_2026-11-04/`：早期主线与 AE/AnomalyCLIP 历史证据。
- `splits/visa/`：校准和参考文件列表；`data/`、完整 maps、权重和运行临时目录不提交。
- `docs/workflow/handoffs/`：每步新增交接记录。

`python scripts/verify_all_archives.py` 可离线校验四个归档（文件哈希、来源文件、清单，以及从逐图预测重算的 image AUROC/AP 和 OK/NG）；完整像素指标复算需要原始地图。项目明确不做 ArXiv。
