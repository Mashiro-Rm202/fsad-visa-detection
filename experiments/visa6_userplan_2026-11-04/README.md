# 用户分支补跑结果（2026-11-04）

本次直接使用 `claude/nice-dirac-z091c9` 的 `aa9b546`：方法源码和运行入口的 SHA-256 已逐文件核对。代码与结果归档在 `codex/complete-user-plan` 分支。

完成 **432 个新配置＋72 份既有官方输出重新评测**，共 504 个配置、80,640 条测试预测。六类 VisA × k=1/2/4/8 × seed=0/1/2；固定排序前 20 张校准，参考图与此前官方运行逐组相同，统一 256×256 像素评测。

[预先固定的方案](../../docs/supplement_plan_2026-11-04.md)在补跑前指定 A 为主方向、B 为对照；没有根据测试结果换方向或搜索参数。原始官方推理来自 `ca0abb9` 的已审计输出，本次通过用户分支的导入脚本重新计算共享指标，**不声称再次运行了官方推理或原分辨率官方评测**。

## 总体结果

下表为六类、四种 shot、三个 seed 的等权平均（%）。正式逐 shot 的类别均值及 seed 标准差见 [主表](summary/main_image_auroc.md)、[像素表](summary/main_pixel_auroc.md)和 [overall](summary/overall.md)。

| 方法 | Image AUROC | Pixel AUROC | AUPRO |
|---|---:|---:|---:|
| 原版 448 | 95.673 | 98.009 | 95.197 |
| A：448+672 融合 | 96.386 | 98.383 | 96.430 |
| 对照：仅 672 | 95.957 | 98.223 | 96.210 |
| B：参考库 PCA | 95.616 | 97.926 | 95.222 |
| 模板：ECC+opening=3 | 63.429 | 63.958 | 45.688 |
| 模板：不配准+opening=3 | 56.657 | 65.949 | 43.823 |
| 官方输出重新评测 | 95.673 | 98.009 | 95.197 |

## Part 3 的结论

A 相对 448：Image AUROC **+0.713**、Pixel AUROC **+0.374**、AUPRO **+1.233** 个百分点；相对仅 672：分别 **+0.428 / +0.159 / +0.220**。所以收益不完全由提高分辨率解释，但这些均值不等于统计显著性或因果证明。

A 相对 448 的六类平均图像 AUROC 均提高；像素 AUROC 在 chewinggum 略降约 0.006 个百分点，其余五类提高。B 是本分支实现的参考库 PCA（`mask_source=reference`），没有用上游 `mask_ref_images=True` 代替；相对 448 的两项 AUROC 为 **−0.056 / −0.083** 个百分点，保留为负结果。

固定校准协议下，A 的平均测试 FNR 从 **12.514% 降至 10.208%**，FPR 从 **14.444% 升至 15.759%**。不能把 AUROC 的改善表述成所有运行点都改善。

![Part 3 curves](summary/part3_focused.png)

[72 组配对差分](summary/controlled_comparisons.csv) · [逐组 A vs 448](summary/A_fusion_vs_448.csv) · [A vs 672](summary/A_fusion_vs_672.csv) · [B 对照](summary/B_reference_pca_vs_448.csv)

## 失败模式与五个固定困难案例

五例由原版 4-shot、seed 0 的困难程度排名选取，并优先覆盖不同类别；没有按 A 的成功样例挑图。每例包含全图、GT、热图和放大图。图像已经人工查看，CSV 的解释是视觉观察及明确标注的假设，不是已经证实的错误原因。

**A 在这五个最难案例上仍全部误判**；仅 672 修正了其中 cashew 正常图的误报。整体均值提高并没有解决所有难例。

| 案例 | GT | 原版 | A 融合 | 仅 672 |
|---|---|---|---|---|
| candle/035.JPG | 缺陷 | OK | OK | OK |
| cashew/063.JPG | 缺陷 | OK | OK | OK |
| pipe_fryum/027.JPG | 缺陷 | OK | OK | OK |
| candle/0400.JPG | 正常 | NG | NG | NG |
| cashew/367.JPG | 正常 | NG | NG | OK |

- **candle/035.JPG**：细窄且低对比度的标注区域；热图响应分散到其他正常区域。分辨率/聚合稀释是待验证假设，不能由单张图证明。
- **cashew/063.JPG**：标注是表面很小的黑点；热图主要表现为较宽的表面响应。以A及672单尺度对照验证细节分辨率假设。
- **pipe_fryum/027.JPG**：右下角缺口处已有局部响应，但整图分数仍低于校准阈值；这例不能称为完全没有定位到缺陷。
- **candle/0400.JPG**：数据标注为正常，多处正常表面产生高响应。自然外观、光照或参考覆盖不足是候选解释，尚未分离验证。
- **cashew/367.JPG**：数据标注为正常，表面中央及边缘产生较强响应。不能由图像单独确定是光照、纹理还是参考覆盖导致。

[五例对比与放大图](figures/difficult_examples.png) · [五例分数及解释](figures/difficult_examples.csv) · [30 个 FP/FN 导出](failure_analysis/failure_cases.csv)

另做预先固定定义的小面积分层：短边缩放到 448 后，GT 面积不超过 14×14 像素的等效面积。这不是“缺陷一定落在一个 patch 内”的几何判断。固定 4-shot、seed 0 的 163 个小面积缺陷中，原版漏检 **53** 个，A 漏检 **35** 个；小面积 AUROC 在 5 类提高，但 pipe_fryum 下降 **2.44** 个百分点。

该分层是探索分析，只覆盖一个 shot/seed，且 FNR 受各自校准阈值影响；它支持继续研究细节分辨率，不能证明所有错误都由 patch 平均导致。所有纠错、退步和未变化样本均保存在 [完整转换清单](summary/prediction_transitions_4shot_seed0.csv)，并有 [分类统计](summary/prediction_transitions_summary.csv)。

## 模板配准消融

两组均使用用户分支的最近 **1** 个模板、灰度 opening=3、相同平滑和 448 短边；只改变 ECC affine / 不配准。ECC 的 Image AUROC **+6.772**、Pixel AUROC **−1.991**、AUPRO **+1.865** 个百分点。不能称配准全面改善：例如 cashew 的像素 AUROC 下降约 **18.88** 个百分点。

[完整配对消融](summary/ECC_vs_noalign_same_opening.csv)。这一对照控制了形态学设置；它不是对 opening 单独作用的消融，也不直接把旧 main 的模板结果当作同配置对照。

## 独立效率测量

实验矩阵有并发竞争、缓存时间回放和一次 60 秒调度诊断，因此不使用矩阵耗时作效率结论。全部矩阵进程退出后，逐组 `cache=False`，4-shot、seed 0、六类，每类 5 张正常＋5 张缺陷，预热 2 张校准图，CPU 线程数为 4。计时包括预处理、特征提取、评分和原尺寸地图，排除图片读取；模型初始化、建库另列。

| 方法 | ms/张 | 推理期 CUDA allocator 峰值 MB |
|---|---:|---:|
| 原版 448 | 63.53 | 455.5 |
| A：448+672 融合 | 211.88 | 1196.3 |
| 对照：仅 672 | 167.60 | 1124.3 |
| B：参考库 PCA | 72.49 | 455.5 |
| 模板：ECC+opening=3 | 156.29 | CPU |
| 模板：不配准+opening=3 | 12.71 | CPU |

CUDA 数值包含常驻模型和 memory bank，是预热后推理期的 PyTorch 分配器峰值，不是整张显卡或建库峰值。CPU RSS 是进程级上界，不能和 CUDA 峰值直接比较。A 约为原版 **3.34×** 的推理时间。

[逐图耗时、样本名单、建库时间](benchmark/cold_inference.json) · [测速协议](benchmark/protocol.json) · [效率说明](summary/efficiency.md)

## 审计、环境及代码改动

[审计通过](audit.json)：504 个参考/校准列表、完整测试样本、逐图分数复算、阈值判断、全部存储地图和方法配置均核对；原版与官方重新导入结果的 72 组 Image AUROC 完全一致，逐图分数最大绝对差为 **2.87×10⁻⁷**，Pixel AUROC 最大差为 **2.77×10⁻⁸**。地图按原分支规则以 float16 存储，正式像素指标在保存前用 float32 计算；不声称由量化地图逐位复算了像素指标。

WSL2 Debian 13.5、Python 3.11.15、PyTorch 2.12.1+cu130 / CUDA 13.0、RTX 4060 Laptop 8 GB；依赖和权重指纹见 [environment.json](environment.json)。[provenance.json](provenance.json)核对四个原始方法/入口文件的 SHA-256；[execution.json](execution.json)保留实际命令与调度变化。

已有方法代码没有替换。`fsad/protocol.py` 只修正存档：图像分数保留完整精度，`metrics.json` 在全部输出保存后原子写入，以便安全续跑。新增审计、受控比较、独立测速、聚焦曲线、归档和顺序复现脚本；临时进度页保持在项目外。

顺序重跑核心矩阵（第四个参数可选，为已有官方原始输出视图）：

```bash
PYTHON=/home/xzx/miniconda3/envs/py311/bin/python bash scripts/run_supplement.sh \
  /home/xzx/fsad_resources/data/visa results_supplement \
  /home/xzx/.cache/torch/hub/facebookresearch_dinov2_main \
  /mnt/d/project_run/.worktrees/user-plan/results_supplement/_control/official_raw
```

[runs.jsonl](runs.jsonl)保留全部指标、参考图、阈值和运行信息；[predictions.csv.gz](predictions.csv.gz)保留 80,640 条预测；[manifest.json](manifest.json)记录归档文件的 SHA-256。24 张[代表性导出](demo_examples/summary.csv)包含正确和错误案例，是保存结果的展示，不是交互录屏。

完整 maps、数据、权重和 ZIP 保留本机 `D:\project_run\.worktrees\user-plan\results_supplement`，不上传大文件。此前 main/`ca0abb9` 的实验已移到 [历史目录](../history/main_ca0abb9_2026-11-04/README.md)，本次以用户分支实现与本目录的补跑为准。
