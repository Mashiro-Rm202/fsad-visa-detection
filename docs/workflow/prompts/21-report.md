# 21 CVPR格式报告

前置：02、18、20；主线可先写草稿。先读 [交接约定](../CONVENTIONS.md)、[实验协议](../PROTOCOL.md)、[进度表](../STATUS.md) 和 [证据](../EVIDENCE.md)。

## 已有成果与接续点

docs/project_brief.pdf是任务书，不是报告；没有report/LaTeX或最终PDF。仓库地址已确定。

## 工作提示词

1. 用官方CVPR模板写摘要、引言、相关工作、方法、实验、结论；摘要末尾放https://github.com/Mashiro-Rm202/fsad-visa-anomaly，核对实际可访问状态。
2. 相关工作覆盖十篇推荐论文、VisA 和实际来源；说明官方推理复用/重新评价、本地复现、A 双尺度融合和 B 对照的贡献边界。
3. 主表放模板/官方/A，消融包括 672 单尺度和 B；写入 Pixel AP/AUPRO、独立效率及五例。AE/CLIP 数据、尺寸、n=1 单列；新增扩展按实际证据加入。
4. 保留256×256网格、float16地图限制、测速采样、真实Demo FN及 A 仍不能纠正五个最难例；待做扩展不能写成成果。
5. 正文6–8页不含参考，编译并逐页检查图表/引用/公式和页数，无占位符。

## 交付与验收

交付可编译LaTeX/BibTeX/图表及最终PDF和handoffs/21.md，不安排ArXiv。
