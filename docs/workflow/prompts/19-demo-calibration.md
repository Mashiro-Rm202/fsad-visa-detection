# 19 校准、演示与录像

前置：03、05、08。先读 [交接约定](../CONVENTIONS.md)、[实验协议](../PROTOCOL.md)、[进度表](../STATUS.md) 和 [证据](../EVIDENCE.md)。

## 已有成果与接续点

`demo/app.py` 已有 Gradio；最新用户分支保存 24 张代表性输出和 `demo_examples/summary.csv`，其中 candle/000 等真实异常仍有 FN。尚无最终录像或可运行 `anomaly_demo.zip`。

## 工作提示词

1. 保留已有20正常图95%图像分位与99%像素分位，验证配置/参考变化时重建模型和阈值；不要用测试标签把FN修成成功演示。
2. 核查UI类别、shot/seed与真实参考；默认类别模式按课程固定5%名义FPR，手动阈值/自传参考留作明确扩展模式。
3. 检查同输入重复输出、未知类别、无效图、缺权重、跨纵横比与显示色阶。演示显示归一化不得改变主指标。
4. 准备正常、明显缺陷和实际难例，录制含输入、原始分数、判断及热力图的操作；保留真实FN及限制。
5. 使用 `demo/export_examples.py --method anomalydino_A_res448_672 --video demo.mp4 --zip anomaly_demo.zip` 为 A 导出最终代表输出及视频包；该工具从已有运行读取结果，需要真实路径。`package_supplement.py` 只导出轻量证据，不代替最终录像和 ZIP。

## 交付与验收

交付录像、代表输出、可运行说明与实际ZIP，写handoffs/19.md；功能记录与检测准确率分开。
