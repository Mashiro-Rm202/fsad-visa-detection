# 历史记录：main 上的早期独立实现（`ca0abb9` / `d6f4c91`）

本目录只作存档，**不是当前结果**。当前代码和结论以 `experiments/visa6_userplan_2026-11-04/` 为准。

| 子目录 | 原位置 | 内容 |
|---|---|---|
| `results/` | `experiments/visa6_2026-11-04/` | 早期独立实现的 306 个配置：模板差分（不配准）、官方 AnomalyDINO、前景库变体 `mask_ref_images=True`、本地 DINO，以及自编码器和 AnomalyCLIP 这两个可选扩展 |
| `changes_zh.md` | `docs/changes_2026-11-04_zh.md` | 该实现的改动说明 |
| `workflow/` | `docs/workflow/` | 基于该实现制定的 23 步工作流程和状态表（`d6f4c91`），状态以那时为准 |

**和当前版本的关系**
- 官方 AnomalyDINO 的 72 份原始输出被当前版本复用：通过 `scripts/import_official_anomalydino.py` 用当前的评测代码重新计算指标。两者的图像 AUROC 完全一致。
- 前景库变体（方向 B，`mask_ref_images=True`）的图像 AUROC 平均下降 0.66 个点，作为负结果保留。当前 Part 3 的主方向是 A（448+672 融合）。
- 自编码器（12 组）和 AnomalyCLIP（6 组）目前只有本目录里的这一份结果，都是用旧实现跑的单个种子。

**注意事项**
- 生成这些结果的代码（`fsad/evaluation.py`、`fsad/methods/official_anomalydino.py`、`scripts/*_revised.py`、`scripts/verify_published_results.py` 等）没有合并到当前代码里，因为它们和当前的 `run.py`、`data.py` 不兼容。
- 需要复核时，请在原提交上查看和运行：
  ```bash
  git worktree add ../fsad-ca0abb9 d6f4c91
  cd ../fsad-ca0abb9 && python scripts/verify_published_results.py
  ```
- 文件里的相对链接按原目录结构编写，在本目录里可能失效；按原提交浏览即可。
