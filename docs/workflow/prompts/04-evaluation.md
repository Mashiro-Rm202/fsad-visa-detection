# 04 统一评估与像素附加指标

前置：03 已验证主线。先读 [交接约定](../CONVENTIONS.md)、[实验协议](../PROTOCOL.md)、[进度表](../STATUS.md) 和 [证据](../EVIDENCE.md)。

## 已有成果与接续点

`fsad/metrics.py`、`scripts/aggregate.py` 与用户分支公共评价入口已统一主指标、image AP、pixel AP、AUPRO 和三 seed 汇总；504 组正式结果已经包含这些指标。仍需把精度边界写入后续补评流程。

## 工作提示词

1. 先运行 `python tests/test_metrics.py`、`python tests/test_data.py`，再核对 `experiments/visa6_userplan_2026-11-04/audit.json`；复用已有原始图像分数及主指标，不重写另一套评价。
2. 504 组已经有 pixel AP 与 AUPRO@0.30；若要新增网格或扩展，取得对应 maps.npz 或按冻结配置补推理。注意存档地图为 float16、正式指标在 float32 上计算，量化图补评不能宣称逐值重现原 float32 指标；说明精度差异，必要时另存 float32 新版本。
3. 统一 256×256 已发布网格与正常图零掩码，六类 / 十二类等权范围分开，mean/std 使用 ddof=1。新增原图网格分析单独标识。
4. 加强缺图、重复、NaN/Inf、地图尺寸 / 路径不一致校验；指标读取原始分数，无逐图归一化。
5. 当前 504 组评价保持已完成；新增扩展或历史 AE/CLIP 的附加指标缺口单列，实际生成后再标完成。

## 交付与验收

交付附加指标配置、真实 pixel AP/AUPRO 表和预测精度说明；主线数字不被静默替换，关键测试通过，写 handoffs/04.md。
