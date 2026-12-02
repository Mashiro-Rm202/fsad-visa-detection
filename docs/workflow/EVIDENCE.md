# 已有成果核对与验证边界

本次核对日期为 **2026-11-04**。远端 `main` 已更新到合并提交 `233a7a756d39ef3e383c0bbd49171a5c87c0309c`；本分支从该提交开始恢复工作流入口。用户分支补跑的来源提交是 `aa9b546`，结果位于 `experiments/visa6_userplan_2026-11-04/`。

## 已核对的最新成果

- 504 个配置：六类 VisA × 1/2/4/8-shot × seed 0/1/2 × 7 个方法/对照；其中 432 个是新增配置，72 个官方输出重新导入公共评测。
- 80,640 条测试图像预测，504 对参考/校准清单，统一 256×256 像素评价。
- 主方法是 **A：448+672 多分辨率融合**。相对 448 单尺度，Image AUROC +0.7128、Pixel AUROC +0.3735、AUPRO +1.233 个百分点；相对 672 单尺度仍分别 +0.4282、+0.1595、+0.2195。
- B 使用参考特征拟合 PCA，再筛选测试图的前景，是负向对照：相对 448，Image AUROC −0.0564、Pixel AUROC −0.0834 个百分点。当前 `mask_ref_images=false`，没有筛掉 bank 特征，不能与历史 `mask_ref_images=true` 或 E coreset 压缩混称。
- ECC 对齐消融已完成 72 对：Image AUROC +6.772 个百分点，但 Pixel AUROC −1.991 个百分点；说明对齐不是所有指标都改善。
- A 的独立 cache-disabled 测速为 211.88 ms/图、1196.3 MB；448 基线为 63.53 ms/图、455.5 MB；672 对照为 167.60 ms/图、1124.3 MB。样本为每类 5 正常+5 缺陷、2 warmup，不代表全测试集平均。
- 现有结果包含 image AP、pixel AP 和 AUPRO@0.30；五个固定困难案例、small-area 分析、30 个 FP/FN 面板和 24 张演示输出均已提交。
- AE/AnomalyCLIP 仍可从 `experiments/history/main_ca0abb9_2026-11-04/` 追溯；它们不是当前 A 主表的同条件方法。

## 第二轮（2026-11-06，RTX 4060，代码 `00bb91a`）

结果与结论见 [第二轮 README](../../experiments/visa6_round2_2026-11-06/README.md)，方案和预先固定的判读规则见 [round2_plan.md](../round2_plan.md)。图像 AUROC 差值为百分点，95% CI 来自按标签分层的成对 bootstrap（2000 轮）。

- 576 个新配置、92,160 条预测；第一轮 504 个 metrics 和 246 个已发布文件未改动（`audit.json`）。2026-11-09 复核：从 `predictions.csv.gz` 重算的 AUROC 与归档一致；144 组校准阈值与第一轮完全相同，参考/校准/额外训练图无重叠。
- 聚合：patch 级 max 对 448 为 −1.10 [−1.78, −0.38]，对 A 为 −0.66 [−1.36, +0.01]；保留 top-1%。pipe_fryum 是唯一受益类别。
- A 的轻量变体：E coreset 10% 对 A +0.15 [+0.05, +0.26]，CUDA 峰值 1196→273 MiB、延迟 231→167 ms/图，AUPRO −0.25；半精度 −0.006（72 组均在 ±0.1 内）；672 无旋转 −0.14 [−0.29, −0.02]。
- 多层 `layers=[8,11]`：对 448 +0.20 [−0.09, +0.49]，对 A −0.51；多尺度比多层有效。
- 模板：ECC 接受检查对原 ECC +0.18 [−0.27, +0.63]，只有 capsules 发生拒绝；ORB 对 ECC −8.62，多数类别大量配准失败。
- 校准误报：协议阈值 FPR 14.4%/15.8%（448/A）；随机 20 张中位数 8.4%/8.1%，与 20 个样本第 95 百分位的理论值 8.0% 一致；100 张阈值 6.4%/6.3%（理论 5.6%）。差距主要来自小样本估计偏差和固定前 20 张的选择效应（pipe_fryum、candle），训练/测试分布差异不到 1 个百分点。
- 运行修正：`paired_bootstrap.py` 的 p 值上限（已并入源码 `2b022b2`）；`relocate` 同时接受 `test/anomaly` 与 `test/bad`（`75f8f50`）。

## 结果文件和审计证据

- [补跑说明](../../experiments/visa6_userplan_2026-11-04/README.md)
- [审计记录](../../experiments/visa6_userplan_2026-11-04/audit.json)：状态 `passed`，504 配置、80,640 预测、504 对参考清单。
- [运行记录](../../experiments/visa6_userplan_2026-11-04/runs.jsonl) 和 [逐图预测](../../experiments/visa6_userplan_2026-11-04/predictions.csv.gz)
- [主表](../../experiments/visa6_userplan_2026-11-04/summary/main_image_auroc.md)、[像素表](../../experiments/visa6_userplan_2026-11-04/summary/main_pixel_auroc.md)、[完整指标](../../experiments/visa6_userplan_2026-11-04/summary/overall.md)
- [受控比较](../../experiments/visa6_userplan_2026-11-04/summary/controlled_comparisons.csv)、[效率表](../../experiments/visa6_userplan_2026-11-04/summary/efficiency.md)、[困难案例图](../../experiments/visa6_userplan_2026-11-04/figures/difficult_examples.png)
- [来源指纹](../../experiments/visa6_userplan_2026-11-04/provenance.json)、[环境快照](../../experiments/visa6_userplan_2026-11-04/environment.json)、[文件清单](../../experiments/visa6_userplan_2026-11-04/manifest.json)

## 本地核对

在当前 Windows 本地 `.venv` 中已执行：

```text
python tests/test_metrics.py
metrics tests passed
python tests/test_data.py
data tests passed
python scripts/verify_published_results.py --data-root ../data/VisA_pytorch/1cls
504 runs, 80640 predictions, 97 file hashes, 4 source hashes, 78 split lists verified
```

本次从逐图分数重新计算 504 组 image AUROC/AP，核对 432 组带阈值的 OK/NG、97 个发布文件哈希、4 个方法/入口指纹和 78 份名单，均通过。额外与本机 `../data/VisA_pytorch/1cls` 核对测试图片 ID/标签、异常掩码存在性和官方采样结果，均通过；不是原始图像/掩码逐字节审计。

本机数据和当前转换脚本均使用 `test/bad`，原运行用 `test/anomaly`，核验按类别、标签和文件名对应。完整 WSL2 地图不在本机，因而没有运行需要 maps 的完整 `audit_supplement.py`，也没有重跑 504 个 GPU 配置。

## 仍未覆盖的范围

- 公开目录不包含完整原始 maps、数据集、模型权重和原运行日志；`maps.npz` 按原分支规则以 float16 存储，而正式像素指标在保存前用 float32 计算。量化地图不能宣称逐位复现历史 pixel AP/AUPRO。
- `audit.json` 是补跑机器生成并随证据提交的审计记录；要在另一台机器重新验证，必须提供数据根目录、固定上游源码和模型权重。
- （2026-12-02 更新）E 的随机对照/预算曲线、十二类和鲁棒性已由第三轮补齐，报告已完成；C/D/F 经团队决定不做。
- （2026-12-02 更新）Demo 录像和 `anomaly_demo.zip` 已在 4060 上完成，见 `experiments/demo_and_reproduction_2026-12/`；真实异常样例中的漏检已保留在报告和视频中。
- 不安排 ArXiv，不重新引入 MVTec 或 wild set 任务。

## Part 1 敏感性实验（2026-12-02 核对）

- 归档：`experiments/visa6_template_sensitivity_2026-11-13/`，42 组（7 种设置 × 6 类，4-shot、seed 0），Windows 11 CPU，OpenCV 4.11。
- 逐图预测重算的 image AUROC 与 `summary_by_category.csv` 一致（最大差 6e-17）。
- `manifest.json` 的哈希是在 Windows 上按 CRLF 换行计算的；仓库里存的是 LF。把文本文件转回 CRLF 后哈希全部一致，内容没有变化。清单里的 `__pycache__/analyze.cpython-311.pyc` 没有提交，可忽略。
- 基线（32 px、等权）与第一轮同配置差 0.05 pp：逐图比较，差异几乎全部来自 capsules（59 张图分数差超过 1e-3，最大 0.027），其余五类在 1e-3 以内，推测是两台机器上 ECC 收敛不同。因此该实验只做内部比较，不与第一轮的数字混用。
