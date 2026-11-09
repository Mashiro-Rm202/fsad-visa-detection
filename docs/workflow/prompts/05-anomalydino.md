# 05 官方 AnomalyDINO、缓存与本地复现

前置：01、03、04 的已验证主线。先读 [交接约定](../CONVENTIONS.md)、[实验协议](../PROTOCOL.md)、[进度表](../STATUS.md) 和 [证据](../EVIDENCE.md)。

## 已有成果与接续点

官方 72 组原始证据已审计；用户分支重新导入官方输出并完成本地 DINO、A、B 等 72 组对照，image AUROC 对齐。当前代码集中在 `fsad/methods/anomalydino.py`，用户分支补丁和来源见 `scripts/patches/`；最新独立 benchmark 已存在。

## 工作提示词

1. 此步骤以复核、说明和复用为主，不再从 run_anomalydino.py / src 修改旧工程。
2. 检查固定上游版本、补丁和离线加载、PCA RNG、缓存与校准边界；官方 CPU FAISS 与本地 GPU 余弦近邻实现分别说明，不宣称已有跨会话磁盘缓存。
3. 复核 `experiments/visa6_userplan_2026-11-04/runs.jsonl` 中 72 组官方重导入与本地复现对应，说明用户分支的 504 组审计范围和“重新执行上游推理”是不同概念。
4. 当前测试入口是 `tests/test_metrics.py` 和 `tests/test_data.py`；旧 `test_official_details.py` 已移出当前代码。需要上游细节回归时先恢复对应固定源码，再记录真实检查。
5. 仅在配置或哈希变化时新增小规模回归；资源齐全可用 scripts/run.py 单类别/shot/seed 验证。跨机器完整模型复现留在 22。

## 交付与验收

保留已完成状态，交付官方 / 本地差异说明与 handoffs/05.md；已发布 144 组证据不改写，不为交接重跑全部矩阵。
