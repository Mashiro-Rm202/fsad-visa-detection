# 04 统一评估与像素附加指标

前置：03 已验证主线。先读 [交接约定](../CONVENTIONS.md)、[实验协议](../PROTOCOL.md)、[进度表](../STATUS.md) 和 [证据](../EVIDENCE.md)。

## 已有成果与接续点

fsad/evaluation.py、fsad/metrics.py 与 aggregate.py 已统一主指标、image AP 和三 seed 汇总。pixel AP/AUPRO 有实现 / 单测，但未出现在正式 306 组指标。

## 工作提示词

1. 先运行指标、协议和发布证据校验；复用已有原始图像分数及主指标，不重写另一套评价。
2. 取得原运行 maps.npz 或按冻结配置补推理，完成 pixel AP 与 AUPRO@0.30。注意 finish_run 保存地图为 float16、原指标在 float32 上计算，量化图补评不能宣称逐值重现原 float32 指标；说明精度差异，必要时另存 float32 新版本。
3. 统一 256×256 已发布网格与正常图零掩码，六类 / 十二类等权范围分开，mean/std 使用 ddof=1。新增原图网格分析单独标识。
4. 加强缺图、重复、NaN/Inf、地图尺寸 / 路径不一致校验；指标读取原始分数，无逐图归一化。
5. 原始地图和权重未发布时先列可获取来源；未真的补评前保持部分完成。

## 交付与验收

交付附加指标配置、真实 pixel AP/AUPRO 表和预测精度说明；主线数字不被静默替换，关键测试通过，写 handoffs/04.md。
