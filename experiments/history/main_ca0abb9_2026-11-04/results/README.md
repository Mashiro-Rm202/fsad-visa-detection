# 六类 VisA 实验记录（2026-11-04）

本目录保存新版任务书对应的完整数值结果与精简可视化。306 个配置全部重新运行，未复用旧版实验结果。数据来源为 [VisA / SPot-the-Difference](https://github.com/amazon-science/spot-diff)，主干为 [DINOv2](https://github.com/facebookresearch/dinov2)，官方推理来源为 [AnomalyDINO](https://github.com/dammsi/AnomalyDINO)。

## 协议与实验规模

- 六类：candle、capsules、cashew、chewinggum、fryum、pipe_fryum。
- 使用官方 1cls 划分：共 3245 张正常训练图、960 张测试图；所有测试图及掩码均参与评测。
- 每类排序后的前 20 张正常训练图固定用于校准，并从所有参考库中排除。
- 排除校准图后，按官方规则 `sorted_remaining[seed*k:(seed+1)*k]` 选择参考图；k=1/2/4/8，seed=0/1/2。对照、变体及本地重实现复用完全相同的文件。
- 主实验输入短边 448、保持比例并裁到 14 的倍数；统一在 256×256 图谱上计算像素指标。类别等权平均，再计算三个 seed 的均值与样本标准差。
- 模板差分 72 个配置、官方 DINO 72 个、参考库前景筛选 72 个，本地 DINO 重实现 72 个；另有自编码器 12 个、AnomalyCLIP 6 个，共 **306 个配置、48960 条逐图测试预测**。

## 主要结果

下表为图像 AUROC（%，均值 ± seed 标准差）。逐类别及像素结果见 [完整汇总](summary/overall.md) 和 [逐类别表](summary/per_category.csv)。

| 方法 | 1-shot | 2-shot | 4-shot | 8-shot |
|---|---:|---:|---:|---:|
| 模板差分 | 53.66 ± 0.90 | 56.44 ± 4.47 | 57.57 ± 4.06 | 59.33 ± 0.91 |
| 官方 AnomalyDINO | 94.61 ± 0.99 | 95.32 ± 0.58 | 96.14 ± 0.49 | 96.62 ± 0.69 |
| DINO + 参考库前景筛选 | 93.51 ± 0.68 | 94.33 ± 0.27 | 95.80 ± 0.53 | 96.43 ± 0.81 |

官方 DINO 的 8-shot 像素 AUROC 为 **98.22 ± 0.03%**。本地重实现的图像 AUROC 在全部 72 个配置上与官方方法一致；像素 AUROC 最大绝对差约为 0.0000028 个百分点。

![图像 AUROC few-shot 曲线](summary/fewshot_image_auroc_visa.png)

![像素 AUROC few-shot 曲线](summary/fewshot_pixel_auroc_visa.png)

## 前景筛选：效率收益与准确率代价

这是在运行新版测试前固定的方向 B 实验，使用上游已经支持的 `mask_ref_images=True`，不声称提出了新的 PCA 掩码算法。

- 72 个配对配置平均参考库缩小 **62.22%**。
- 图像 AUROC 平均变化 **−0.6554 个百分点**，像素 AUROC 平均变化 **−0.0901 个百分点**；结果没有证明准确率提升。
- 独立 4-shot 测速：官方方法 **164.27 ms/图**，前景库变体 **103.09 ms/图**，延迟降低约 **37.24%**。
- 官方 FAISS 参考库位于 CPU；参考库压缩不能等同于显存下降。对应推理峰值显存分别约 120.48 / 121.41 MiB。

测速使用 RTX 4060 Laptop 8GB、WSL2 Debian、PyTorch 2.12.1+cu130；每类前 10 张排序后的测试图、2 张预热图，关闭特征缓存，包含预处理、特征提取与评分，不含磁盘解码。这里是每类 10 图的测速样本，不是整个测试集的耗时统计。见 [逐类别测速](summary/efficiency_cold_per_category.csv)、[硬件与测量定义](summary/benchmark_environment.json)。主实验运行中的缓存计时另存为 `summary/efficiency.csv`，不可代替这项独立测速。

可选扩展使用各自配置：AnomalyCLIP 为 0-shot、518px、单个 seed；自编码器为 256px、2000 步、8-shot / 全正常训练图、单个 seed。其结果单独列出，不当作主实验的同分辨率 few-shot 对照。

## 困难案例与 Demo

[五个真实漏检案例](difficult_examples/cases.csv)均逐图检查，说明区分了实测错误与视觉假设。有的缺陷已部分定位，但图像分数仍低于只用正常图设置的阈值；筛选参考库并未解决细小缺陷、重复结构和反光等问题。掩码也可能移除有用的正常参考模式，这是一项待进一步验证的机制解释。

![边缘缺口：模板、官方 DINO、前景库变体对照](difficult_examples/01_pipe_fryum_FN_027.jpg)

Demo 的真实 API 请求成功返回分数、OK/NG、热力图与轮廓。该请求使用的 candle 异常图被判为 OK，属于真实漏检，保留在 [功能验证记录](demo_smoke.json) 中；“功能验证通过”不表示该缺陷检出成功。

## 文件与复核

| 文件 | 内容 |
|---|---|
| [runs.jsonl](runs.jsonl) | 全部 306 个配置的指标、阈值、参考/校准文件清单和模型设置 |
| [predictions.csv.gz](predictions.csv.gz) | 48960 条完整精度的图像分数、标签和阈值判定 |
| [summary](summary) | 宏平均、逐类别、逐 seed、配对差值、复现一致性、测速及曲线 |
| [audit.json](audit.json) | 原始数据、掩码、官方源码、参考图及完整输出审计通过记录 |
| [environment.json](environment.json) | 实际 Python 与依赖版本 |
| [manifest.json](manifest.json) | 导出文件大小与 SHA-256 校验值 |
| [demo_run](demo_run) | 一次真实 Demo 请求的输出与说明 |

路径已转换为相对 VisA 数据根目录的路径。原始数据、模型权重、完整图谱和临时进度面板不包含在本目录。图像 AUROC 可直接从这里的逐图预测复算；像素 AUROC 源于已审计的完整本地图谱，需要数据及重跑才能独立复算。

在仓库根目录执行，无需 GPU 或数据集即可核验导出文件和图像指标：

```bash
python scripts/verify_published_results.py
```

代码与协议改动详见 [改动说明](../../docs/changes_2026-11-04_zh.md)，完整重跑命令见 [主 README](../../README.md)。
