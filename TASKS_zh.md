# 当前任务入口

当前任务以 `docs/project_brief.pdf` 和 [23 步工作流](docs/workflow/README.md) 为准；逐步状态见 [STATUS.md](docs/workflow/STATUS.md)，证据边界见 [EVIDENCE.md](docs/workflow/EVIDENCE.md)。

最新主分支已经合并六类 VisA 的 A 主改进（448+672 多分辨率融合）、672 单尺度控制、B 参考库对照、ECC 对齐消融和 504 配置审计。下一阶段优先完成干净环境复现、Demo 录像、流程图、CVPR 报告和最终 ZIP；E/C/D/F、十二类和鲁棒性仍按工作流单独执行。

项目范围固定为六类 VisA：candle、capsules、cashew、chewinggum、fryum、pipe_fryum；不重新加入 MVTec 或 wild set。项目明确不做 ArXiv。

旧版阶段清单和历史命令保留在 Git 历史及 `experiments/history/`，不要将其中的待办状态当作当前进度。
