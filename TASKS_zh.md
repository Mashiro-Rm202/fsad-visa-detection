# 当前任务入口

当前任务以 `docs/project_brief.pdf` 和 [工作流](docs/workflow/README.md) 为准；逐步状态见 [STATUS.md](docs/workflow/STATUS.md)，证据边界见 [EVIDENCE.md](docs/workflow/EVIDENCE.md)。**运行任何实验前先读 [操作指南](docs/RUNBOOK_zh.md)**（原 4060 与新电脑两种情况、`configs/local.env`、同机对比规则）。

已完成（2026-12-02）：
- 实验：[第一轮](experiments/visa6_userplan_2026-11-04/README.md)（504 配置：Part 1/2/3 主矩阵、672 单尺度对照、B 参考库对照、ECC 消融）、[第二轮](experiments/visa6_round2_2026-11-06/README.md)（576 配置：聚合方式、校准误报、A 的轻量变体、多层特征、ECC 接受检查与 ORB）、[第三轮](experiments/visa6_round3_2026-11-13/README.md)（1,668 配置：coreset 随机对照与预算曲线、留出六类、鲁棒性）、[Part 1 敏感性](experiments/visa6_template_sensitivity_2026-11-13/README.md)（42 配置）。
- 交付：CVPR 报告 `report/main.pdf`（正文 8 页）；4060 干净环境复现、Demo 视频和 `anomaly_demo.zip`（[记录](experiments/demo_and_reproduction_2026-12/README.md)）；MIT 许可证；已合并到 `main`，仓库已公开。

剩余：两位作者通读报告；在 Canvas 提交 PDF 和 zip（见 [提交清单](docs/SUBMISSION_zh.md)）。**C/D/F（合成缺陷、文本/视觉融合、选择性预测）经团队决定不做**（2026-11-09）；F 的动机由第二轮 R1 校准分析在讨论部分覆盖。

项目范围固定为六类 VisA：candle、capsules、cashew、chewinggum、fryum、pipe_fryum（十二类作为扩展单独报告）；不重新加入 MVTec 或 wild set。项目明确不做 ArXiv。

旧版阶段清单和历史命令保留在 Git 历史及 `experiments/history/`，不要将其中的待办状态当作当前进度。
