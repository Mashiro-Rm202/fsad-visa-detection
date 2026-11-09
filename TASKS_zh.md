# 当前任务入口

当前任务以 `docs/project_brief.pdf` 和 [工作流](docs/workflow/README.md) 为准；逐步状态见 [STATUS.md](docs/workflow/STATUS.md)，证据边界见 [EVIDENCE.md](docs/workflow/EVIDENCE.md)。**运行任何实验前先读 [操作指南](docs/RUNBOOK_zh.md)**（原 4060 与新电脑两种情况、`configs/local.env`、同机对比规则）。

已完成：六类 VisA 的 A 主改进（448+672 多分辨率融合）、672 单尺度控制、B 参考库对照、ECC 对齐消融和 504 配置审计（[第一轮](experiments/visa6_userplan_2026-11-04/README.md)）；第二轮的聚合方式、校准误报分析、A 的轻量变体（672 无旋转、半精度、E coreset 10%）、多层特征、ECC 接受检查与 ORB，共 576 配置（[第二轮](experiments/visa6_round2_2026-11-06/README.md)，方案见 [round2_plan.md](docs/round2_plan.md)）。

下一阶段：E 的等预算随机对照和预算曲线、十二类扩展、鲁棒性、干净环境复现，以及 Demo 录像、流程图、CVPR 报告和最终 ZIP。**C/D/F（合成缺陷、文本/视觉融合、选择性预测）经团队决定不做**（2026-11-09）；F 的动机由第二轮 R1 校准分析在讨论部分覆盖。

项目范围固定为六类 VisA：candle、capsules、cashew、chewinggum、fryum、pipe_fryum（十二类作为扩展单独报告）；不重新加入 MVTec 或 wild set。项目明确不做 ArXiv。

旧版阶段清单和历史命令保留在 Git 历史及 `experiments/history/`，不要将其中的待办状态当作当前进度。
