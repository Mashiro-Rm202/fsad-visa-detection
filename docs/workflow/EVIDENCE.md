# 已有成果核对与验证边界

2026-11-04 检出 `Mashiro-Rm202/fsad-visa-anomaly` main `ca0abb9914f07a57e88e5ba3f0adcfa0b5ab16dc`。本次保留实验文件，修订工作流及协作入口。

## 可审查证据

- [实验说明](../../experiments/visa6_2026-11-04/README.md)、[运行记录](../../experiments/visa6_2026-11-04/runs.jsonl)：模板、官方、本地 DINO、B 各 72 组，AE 12，CLIP 6；六类 960 测试图，48,960 图像预测。
- [审计](../../experiments/visa6_2026-11-04/audit.json)：历史数据 / 掩码、校准隔离、上游源码与完整输出核对。
- [环境](../../experiments/visa6_2026-11-04/environment.json)：WSL2 原正式运行环境，不是本机 Windows 重跑。
- [主表](../../experiments/visa6_2026-11-04/summary/overall.md)、[分析](../../experiments/visa6_2026-11-04/summary/analysis.json)、[uncached 测速](../../experiments/visa6_2026-11-04/summary/efficiency_cold.json)。
- [困难案例](../../experiments/visa6_2026-11-04/difficult_examples/cases.csv)、[Demo](../../experiments/visa6_2026-11-04/demo_smoke.json)：五个已目视审阅的 FN，API 成功但缺陷漏检。

## 本次重新执行的检查

```text
python scripts/verify_published_results.py
Published evidence verified: 306 runs, 48960 predictions, 35 file hashes; all image AUROCs match
python tests/test_metrics.py
metrics tests passed
python tests/test_protocol.py
revised protocol tests passed
```

此外本机 CUDA、RTX 4060、FAISS / OpenCV 导入通过。初次上游细节测试因没有 `third_party/AnomalyDINO` 报 `ModuleNotFoundError: src`；恢复固定版本后的结果见 [同步交接](handoffs/2026-11-04-sync.md)。

## 仍未覆盖

- 完整 pixel 地图、训练权重及大量原运行日志未上传，本次未复算 306 组 pixel AUROC、重训 AE、跑 CLIP 或启动 Demo。
- 原本本机数据是 `test/bad`，本仓库转换器用 `test/anomaly` 和 `_mask.png`；正式数据审计也预期后一布局。模型读取可兼容部分命名不等于审计已通过。
- 依赖不是锁版本文件，审计资源路径及部分脚本默认值依赖原环境；01/22 继续处理。
- 未见报告 LaTeX / 最终 PDF、录像和提交 ZIP。另一个远端分支未合并的实现不能计入 main 完成状态。

已完成只指公开六类研究范围；像素附加指标、对齐、多尺度、其他 A–F、十二类和鲁棒性按各自实际证据更新。
