# 08 B：参考库前景筛选主改进

前置：07。先读 [交接约定](../CONVENTIONS.md)、[实验协议](../PROTOCOL.md)、[进度表](../STATUS.md) 和 [证据](../EVIDENCE.md)。

## 已有成果与接续点

72 组 official_anomalydino_foreground_bank 已发布；是上游 mask_ref_images=true 开关的受控研究。E 聚类压缩独立留在 12。

## 工作提示词

1. 复核 paired_improvement.csv、analysis.json 和 72 对参考 / 校准一致性，保留 B 是上游支持操作的贡献边界。
2. 重算 image AUROC 平均变化 -0.6554 个百分点、pixel 历史平均变化 -0.0901 个百分点与 bank 平均减少 62.22%；不因负结果换配置。
3. 引用 uncached 4-shot 官方 164.27、B 103.09 ms/图；报告六类每类10图、2预热、8 CPU线程、含提特征不含解码，不声称全测试集测速。
4. 区分 CPU bank 大小与 GPU peak；使用五个 FN 比较面板说明背景过滤可能误删正常模式，但因果解释保持假设。
5. 若发现证据缺口做最小核验，保持既有 B 主线；新算法使用新实验名。

## 交付与验收

保持已完成，方法说明与 handoffs/08.md 指向现有配对结果和限制；不把 B 当作 E 或精度提升。
