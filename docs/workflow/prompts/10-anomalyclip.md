# 10 AnomalyCLIP

前置：03、04 已验证主线。先读 [交接约定](../CONVENTIONS.md)、[实验协议](../PROTOCOL.md)、[进度表](../STATUS.md) 和 [证据](../EVIDENCE.md)。

## 已有成果与接续点

CLIP 已有六类各一组，0-shot、518px、n=1；使用 MVTec 训练权重评 VisA。

## 工作提示词

1. 复核 anomalyclip.py 的 checkpoint 选择和发布 model_info，确认 _visa checkpoint 源训练集为 MVTec。
2. 核对源码版本、提示配置、所用层与官方推理入口；为原结果补来源校验说明，不用测试标签选提示。
3. 核验六类图像指标、pixel AUROC 与可用效率，明确518px输入和额外预训练条件；零样本没有参考shot稳定性，不能凑72配置。
4. 新机器资源 / 独立环境由22处理；若任何出处不明，标出证据缺口而非编造版本。新像素 AP/AUPRO 补评统一走04。
5. 保留CLIP难例，后续融合复用固定预测，不改变单模型基线。

## 交付与验收

六类扩展保持已完成；交付来源 / 条件说明与 handoffs/10.md，不把零样本与DINO同条件混表。
