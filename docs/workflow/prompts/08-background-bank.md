# 08 B：参考 PCA 与前景筛选对照

前置：07。先读 [交接约定](../CONVENTIONS.md)、[实验协议](../PROTOCOL.md)、[进度表](../STATUS.md) 和 [证据](../EVIDENCE.md)。

## 已有成果与接续点

早期 72 组 `mask_ref_images=true` 的 foreground-bank 结果保留在历史归档；当前 B 是 `mask_source=reference, mask_ref_images=false`：参考图拟合 PCA、掩码用于测试图，不删 bank 特征。最新 72 组 B 与 A/448 成对审计；两种机制与结果分别标注，E 聚类压缩独立留在 12。

## 工作提示词

1. 复核 `summary/controlled_comparisons.csv`、`audit.json` 和 72 对参考 / 校准一致性，保留 B 是受控参考库筛选对照的贡献边界。
2. 对最新用户分支，引用 `summary/controlled_comparisons.csv` 的 B 相对 448 变化 −0.0564 image AUROC、−0.0834 pixel AUROC；历史 foreground-bank 的 −0.6554/−0.0901 只在历史来源清楚时单列。
3. 引用当前独立 benchmark 的 448 63.53、B 72.49 ms/图；报告六类每类10图、2预热、4 CPU线程、含提特征不含解码，不声称全测试集测速。
4. 区分历史 CPU bank 和当前 GPU bank；新 B 没有缩库，不能将历史 bank 减少率套到新结果上。五个当前困难案例含 FP/FN，机制解释保持假设。
5. 当前主方向为 A，B 保持已完成对照；新算法使用新实验名。

## 交付与验收

保持已完成，方法说明与 handoffs/08.md 指向现有配对结果和限制；不把 B 当作 E 或精度提升。
