# 12 E：聚类 / coreset 记忆库压缩扩展

前置：05、07。先读 [交接约定](../CONVENTIONS.md)、[实验协议](../PROTOCOL.md)、[进度表](../STATUS.md) 和 [证据](../EVIDENCE.md)。

## 已有成果与接续点

`fsad/methods/anomalydino.py` 已实现 greedy k-center coreset（`coreset`、`coreset_dim`），第二轮已完成 A + coreset 10% 的 72 组和独立测速（`experiments/visa6_round2_2026-11-06/`）。剩余的随机对照、100% 直通检查和预算曲线已写成第三轮（`docs/round3_plan.md`，`scripts/run_round3.sh` 的 C0/E1/E2/E5），待运行。当前 B 不压缩 bank，其结果不能替代 E。

## 工作提示词

1. 从未压缩官方DINO出发，骨干/参考/评分冻结；实现一种聚类原型或coreset，增加等预算随机下采样控制。
2. 只用当前参考图特征拟合压缩，不加入校准、开发或测试特征。预先冻结100%、50%、25%、10%等预算及主配置，不能根据测试最高分挑预算。
3. 100%直通必须恢复基准。记录patch数、实际bank字节、随机种子、归一化、构库/压缩成本。
4. 主配置完成六类72组，预算消融按预定义矩阵执行，生成精度/CPU内存/检索与在线时间曲线。B可作为额外已有对照，但不能用其结果填充E表。

## 交付与验收

交付可关闭压缩模块、真实预算表、随机控制与handoffs/12.md；CPU bank和GPU显存分开，低精度结果保留。
