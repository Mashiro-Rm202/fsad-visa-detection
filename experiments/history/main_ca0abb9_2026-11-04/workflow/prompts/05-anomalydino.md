# 05 官方 AnomalyDINO、缓存与本地复现

前置：01、03、04 的已验证主线。先读 [交接约定](../CONVENTIONS.md)、[实验协议](../PROTOCOL.md)、[进度表](../STATUS.md) 和 [证据](../EVIDENCE.md)。

## 已有成果与接续点

官方 72 组、本地 DINO 72 组已完成；所有 image AUROC 一致。实现位于 fsad/methods/official_anomalydino.py 与 anomalydino.py；发布源码审计和 uncached benchmark 已存在。

## 工作提示词

1. 此步骤以复核、说明和复用为主，不再从 run_anomalydino.py / src 修改旧工程。
2. 检查固定上游源码哈希、适配层的离线加载、PCA RNG、缓存与校准边界；说明缓存当前实现的生命周期，不宣称已有跨会话磁盘缓存。
3. 复算 runs.jsonl 与 reimplementation_agreement.csv 的 72 组对应，说明 pixel 最大差异是历史完整地图审计结果，不是这次用摘要重算。
4. 恢复第三方源码后运行 test_official_details；缺资源先恢复，不能把导入失败写成算法错误。
5. 仅在配置或哈希变化时新增小规模回归；资源齐全可用 scripts/run.py 单类别/shot/seed 验证。跨机器完整模型复现留在 22。

## 交付与验收

保留已完成状态，交付官方 / 本地差异说明与 handoffs/05.md；已发布 144 组证据不改写，不为交接重跑全部矩阵。
