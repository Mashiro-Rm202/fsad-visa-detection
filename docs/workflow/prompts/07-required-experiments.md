# 07 六类必做主线实验

前置：05、06 的无对齐主线。先读 [交接约定](../CONVENTIONS.md)、[实验协议](../PROTOCOL.md)、[进度表](../STATUS.md) 和 [证据](../EVIDENCE.md)。

## 已有成果与接续点

模板 72、官方 DINO 72 配置已发布；B 的另 72 组归 08。本地 DINO 重实现是额外 72 组，不混入必做三方法 216 组计数。

## 工作提示词

1. 运行 verify_published_results.py，核查六类、四 shot、seeds 0/1/2 和 960 张测试图，参考 / 校准清单配对。
2. 用 scores 重算 image AUROC 和逐类 / seed 聚合，核对 published per_category、macro 表；正常测试图计入 pixel 指标的历史审计须注明来源。
3. 主指标与 image AP 已有，pixel AP/AUPRO 补评由 04 负责；ECC/ORB 由 06 负责，不因此将主线重新标为未完成。
4. 不修改已发布配置去优化测试成绩。需重新运行时先查原始地图 / 资源是否可取回，只补受影响配置。

## 交付与验收

主线范围保持已完成；交付 handoffs/07.md 的完整性 / 聚合证据。无需复制结果到旧规划目录。
