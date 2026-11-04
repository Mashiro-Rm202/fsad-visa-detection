# 21 CVPR格式报告

前置：02、18、20；主线可先写草稿。先读 [交接约定](../CONVENTIONS.md)、[实验协议](../PROTOCOL.md)、[进度表](../STATUS.md) 和 [证据](../EVIDENCE.md)。

## 已有成果与接续点

docs/project_brief.pdf是任务书，不是报告；没有report/LaTeX或最终PDF。仓库地址已确定。

## 工作提示词

1. 用官方CVPR模板写摘要、引言、相关工作、方法、实验、结论；摘要末尾放https://github.com/Mashiro-Rm202/fsad-visa-anomaly，核对实际可访问状态。
2. 相关工作覆盖十篇推荐论文和VisA、各实际来源。明确官方源码、本地重实现和B已有开关的贡献边界。
3. 主表六类四shot三seed和pixel AUROC，独立效率、B负精度消融及五例；AE/CLIP额外数据/尺寸/n=1单列，扩展以实际完成证据写。
4. 保留256×256评价选择、测速样本限制、真实Demo FN与剩余局限；所有数字从真实表生成，不能把待做A–F写成果。
5. 正文6–8页不含参考，编译并逐页检查图表/引用/公式和页数，无占位符。

## 交付与验收

交付可编译LaTeX/BibTeX/图表及最终PDF和handoffs/21.md，不安排ArXiv。
