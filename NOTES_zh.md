# 团队备忘（不放进最终报告）

## 2026-11-04：要求改版，代码迁移到 VisA

新版要求（`docs/project_brief.pdf`）改为只使用 VisA 的六个类别，校准和参考图的选法也规定得更严格了，详见 `TASKS_zh.md`。代码改动如下：

| 模块 | 改动 |
|---|---|
| `fsad/data.py` | 固定校准集：排序后前 20 张。参考图按官方规则 `pool[seed*k:(seed+1)*k]` 选取；新增读写 `splits/` 参考图列表的功能。原来“按种子随机抽 10 张验证图”的做法已删除。 |
| `fsad/protocol.py`（新） | 评测和保存的公共代码，供 `run.py` 和官方结果导入脚本共用。 |
| `scripts/run.py` | 默认 `--dataset visa`、6 个类别；新增 `--refs-from`、`--n-calib 20`、`--calib-percentile 95`；效率指标新增 `infer_ms`（包含特征提取）。 |
| 官方 AnomalyDINO | `run_official_anomalydino.sh` 把官方仓库固定到 `b9d1c26`，并打上 `scripts/patches/anomalydino_visa_course.patch`：只保留 6 类、排除校准图、导出参考图列表。 |
| `scripts/import_official_anomalydino.py`（新） | 读取官方保存的 patch 距离，按官方方式重建热力图，然后用我们的指标代码评测。 |
| 模板差分 | 分辨率改为短边 448，和 AnomalyDINO 一致；默认只和最近的 1 个模板比较；加入灰度开运算。 |
| 我们的 AnomalyDINO | 修复两处与官方不一致的地方：①旋转时的边界填充改为 reflect-101；②背景掩码的膨胀和闭运算改为和官方一样作用在扁平的 (N,1) 数组上（相当于只在水平方向做 1 维操作）。原来的 2D 版本保留为 `--opt mask_morph=2d`。 |
| `aggregate.py` | 主表格式为“每类 + 6 类不加权平均”，每格是 3 个种子的均值 ± 标准差；有类别缺失时 Mean 后面加 `*`。 |
| Demo | 阈值改为固定 20 张校准图分数的第 95 百分位。 |

**验证情况**（本地没有 GPU，也下不了 DINOv2 权重，所以用随机权重的替身骨干网络、在合成的 VisA 目录结构数据上测试）：

- 打补丁后的官方代码可以在 CPU 上跑通（替换了 cuda 相关调用），只评测 6 类，导出的参考图列表和 `make_splits.py` 的输出逐个文件一致。
- 导入脚本在原分辨率下评测，Image AUROC 和 Pixel AUROC 与官方评测代码的结果完全一致。
- 我们的 AnomalyDINO 和官方代码在 1/2-shot × 2 个种子上 Image AUROC 和 Pixel AUROC 逐位一致（无掩码/无旋转、仅旋转、仅掩码、agnostic 四种设置都测过）。修复之前，掩码设置下有几个点的差距。
- 以上测试**不代表真实效果**，真实数值要在 4060 上跑 VisA 才能得到。

注意：
- 官方代码的 `--no-save_examples` 选项本身有 bug（不会创建示例图目录，`create_sample_plots` 会报错），不要使用这个选项。我们的脚本没有使用。
- 官方代码的计时包括特征提取、掩码和 kNN，但没有记录显存。我们的 `infer_ms` 是各阶段耗时之和，命中特征缓存时按第一次实测的提取时间计入。
- 官方评测在原图分辨率下计算，我们默认 256×256。报告里的公平对比表统一使用我们的评测代码；复现表使用官方评测代码。

## 2026-11-04（续）：Part 3 候选和报告脚本

- Part 3 的 A、B 两个方向都做成了 `--method anomalydino` 的开关，默认全部关闭（行为与官方一致）。默认路径修改后又和官方代码对比了一次，仍然逐位一致。
  - A：`layers=[8,11]`（多层特征拼接，掩码固定用最后一层）、`resolutions=[448,672]`（每个分辨率各建一个 memory bank，热力图上采样后取平均或最大值融合）。
  - B：`mask_source=reference`（PCA 用参考图拟合一次，极性也在参考图上确定，避免单张测试图的分解被缺陷或背景变化翻转）、`mask_threshold=otsu`、`mask_ref_images=true`、`mask_min_fg=0.1`（掩码保留的 patch 太少时视为失效，不做掩码）。
- 官方代码补丁新增了每个类别的峰值显存记录（`peak_memory_seed=*.csv`），导入脚本会读取。
- `aggregate.py` 新增 `reproduction.md` 和 `delta_vs_<baseline>.md`（成对差值，并核对参考图是否相同）。
- 新增 `scripts/make_figures.py`（困难样例的多方法对比图，带放大）、`demo/export_examples.py`（Demo 代表性输出和打包）、`scripts/run_all.sh`（一键运行）。
- 已知限制：导入的官方结果没有对校准图打分，所以没有 OK/NG 阈值。FP/FN 失败案例改用我们未改动的复现版导出（它和官方一致）。

## Part 3 候选（结合 VisA 特点）

- **B 背景抑制**（已实现为开关）：VisA 的 capsules、fryum、pipe_fryum 背景和摆放变化较大。如果参考图 PCA 仍然不够好，下一步可以换成 SAM 前景分割。
- **A 多尺度**（已实现为开关）：candle、chewinggum 有不少细小缺陷，448 分辨率下 14 px 的 patch 偏粗。
- **E memory bank 压缩**：8-shot × 8 个旋转后 memory bank 较大，可以做 coreset 或聚类，再报告精度、速度和显存的权衡。
- **F 选择性预测**：只用 20 张校准图定阈值时，测试集 FPR 波动可能很大，可以作为这个方向的动机。

## 旧版记录（MVTec 阶段，2026-10，仅供参考）

- 旧要求以 MVTec AD 为主，另外要拍 wild set，相关结果已不再需要。
- AnomalyCLIP：`checkpoints/9_12_4_multiscale` 在 VisA 上训练（用于测 MVTec）；`9_12_4_multiscale_visa` 在 MVTec 上训练（用于测 VisA）。现在 `--dataset visa` 会自动选择后者。
- AnomalyCLIP 封装在 MVTec bottle、screw 上与官方 `test.py` 对齐（Image AUROC 完全一致）。

## 2026-11-04：本机 GPU 补跑完成

本次以用户分支 `aa9b546` 为代码基线，直接运行其 A（448+672 融合）、
B（参考库 PCA）、ECC+opening=3 模板及对照，共 432 个新配置；另将此前
72 份官方原始输出交给该分支的导入脚本重新评测。504 个配置已通过审计。

A 相对原版的 Image/Pixel AUROC 提高 0.713/0.374 个百分点，相对仅 672
仍提高 0.428/0.159 个百分点。B 保留为负结果。ECC 的图像 AUROC 提高，
像素 AUROC 下降；固定五个最难样例中 A 仍全部误判，不能省略这些限制。
细小缺陷的分层分析为探索证据，不能把 patch 平均当作已经证明的唯一原因。

矩阵运行存在并发和缓存回放，正式效率结论来自矩阵进程退出后的独立
`cache=False` 测速。环境、源文件哈希、全部预测、逐类差分和已填写的失败
解释见 [GPU 补跑归档](experiments/visa6_userplan_2026-11-04/README.md)。
本文件此前“本地没有 GPU”的说明属于早期合成数据测试记录。
