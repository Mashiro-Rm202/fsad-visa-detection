# 07 六类必做主线实验

前置：05、06 的已有模板主线。先读 [交接约定](../CONVENTIONS.md)、[实验协议](../PROTOCOL.md)、[进度表](../STATUS.md) 和 [证据](../EVIDENCE.md)。

## 已有成果与接续点

模板、官方 DINO、A 主改进、672 对照、B 对照和本地 DINO 已由六类四 shot 三 seed 矩阵覆盖；最新用户分支共 504 配置，并保留官方 72 组重新导入来源。

## 工作提示词

1. 核查 `experiments/visa6_userplan_2026-11-04/audit.json` 和 `manifest.json`，确认六类、四 shot、seeds 0/1/2、80,640 条预测及参考 / 校准清单配对。
2. 用 scores 重算 image AUROC 和逐类 / seed 聚合，核对 published per_category、macro 表；正常测试图计入 pixel 指标的历史审计须注明来源。
3. Image/Pixel AUROC、Image/Pixel AP、AUPRO 已在用户分支结果中生成；ECC 对齐和 A 的 672 对照也有独立结果，不因此将主线重新标为未完成。
4. 不修改已发布配置去优化测试成绩。需重新运行时先查原始地图 / 资源是否可取回，只补受影响配置。

## 交付与验收

主线范围保持已完成；交付 handoffs/07.md 的完整性 / 聚合证据。无需复制结果到旧规划目录。
