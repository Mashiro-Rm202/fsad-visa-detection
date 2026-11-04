# 历史团队备忘

> 当前任务以 [工作流](docs/workflow/README.md) 和 [进度表](docs/workflow/STATUS.md) 为准。下文仅供历史溯源，不作为新执行指令，ArXiv 已排除。

> 以下为旧版历史记录。当前要求以 `docs/project_brief.pdf` 和 README 为准：
> 六类 VisA、固定前 20 张正常校准图、官方 AnomalyDINO 与单一改进。
> 历史 MVTec 结果未用于 `results_revised`；运行和审计入口为 `scripts/run_revised.py`。

## 已完成（2026-10-10 初版）

| 模块 | 状态 |
|---|---|
| 统一评测流程 `scripts/run.py`（k-shot 采样、只用正常验证图定阈值、指标、保存热力图） | ✅ 合成数据跑通 |
| 指标：Image AUROC/AP/F1、Pixel AUROC/AP、AUPRO@0.3、阈值处 FPR/FNR | ✅ AUPRO 与暴力实现逐值一致 |
| Part 1a 配准+差分（ECC/ORB 对齐、颜色差+SSIM、多模板取最小） | ✅ 合成数据跑通 |
| Part 1b 卷积自编码器 | ✅ 跑通；Mac 上训练慢，正式实验放 4060 |
| Part 2a AnomalyDINO 复现（参数对齐官方代码） | ✅ 合成数据跑通，M4 上约 76ms/图 |
| Part 2b AnomalyCLIP 封装 | ✅ 10/14 在 bottle、screw 上与官方 test.py 对齐（image AUROC 完全一致） |
| 汇总表格/曲线 `aggregate.py`、失败案例导出 `failure_cases.py` | ✅ |
| Gradio demo `demo/app.py`（分数、OK/NG、热力图） | ✅ |
| VisA 格式转换 `prepare_visa.py` | ✅ 用模拟目录测过 |

注意：合成数据太简单，上面的数字只说明代码能跑，**不代表真实效果**。

## 下一步

1. 下载 MVTec AD → `data/mvtec_anomaly_detection/`（官网要填表同意协议，需要你们自己下）。
2. 向助教确认 “teacher-specified subset” 的具体类别，改 `configs/categories.yaml` 里的 `course_subset`。
3. 先跑 AnomalyDINO（Mac 就行）：
   `python scripts/run.py --data-root data/mvtec_anomaly_detection --method anomalydino --save-maps --save-panels 2`
4. 跑官方 AnomalyDINO（`scripts/run_official_anomalydino.sh`），和我们的复现数字对比，写进报告。
5. 4060 上跑 autoencoder 和 AnomalyCLIP。
6. 拍 wild set，按 README 里的目录放好，用 `--dataset custom`。

## 分工建议

- A：Part 1（template_diff 调参、autoencoder）+ wild set 拍摄与标注 + demo 视频
- B：Part 2（AnomalyDINO 官方/复现对比、AnomalyCLIP）+ Part 3
- 一起：失败案例分类（至少 20 个）、报告、arXiv、slides

## Part 3 候选

- **B 背景抑制**：现有 `masking` 选项就是起点，可以换成 SAM 前景 mask，或者对 memory bank 也做 mask（`mask_ref_images=true`）。
- **D 融合**：AnomalyCLIP 分数 + AnomalyDINO 距离，在正常验证图上做标准化后加权或门控。
- **A 多尺度**：`--opt "layers=[8,11]"` 已经能跑，可以再加多分辨率融合。
- **F 选择性预测**：合成数据上已经观察到，只用少量正常图定阈值时 FPR 波动很大，可以作为 motivation。

## 10/14 更新

- MVTec AD 已解压到 `data/mvtec_anomaly_detection`（15 类，train 3629 张、test 1725 张）；压缩包仍保留在项目根目录，已加入 .gitignore。
- AnomalyCLIP：`checkpoints/9_12_4_multiscale` 是在 VisA 上训练的，测 MVTec 用；`_visa` 是在 MVTec 上训练的，测 VisA 用。代码会自动选择。
- AnomalyCLIP 在 bottle 上 pixel AUROC 只有 82.5，官方代码也是 82.5。我印象中论文约 90，未核对论文原文，写报告前要查论文附录确认。
- 真实数据初测（AnomalyDINO，seed 0）：bottle 1-shot I-AUROC 99.9；screw 1-shot 87.4 → 4-shot 91.0。
