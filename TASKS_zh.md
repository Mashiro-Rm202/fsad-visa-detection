# 任务清单（按新版要求，2026-11-04 更新）

要求文档：`docs/project_brief.pdf`（Spring 2027 版）。截止日期以 Canvas 为准。进度和决策记录见 `NOTES_zh.md`。

> **当前状态（2026-11-04）**：第一到第三节已完成。GPU 补跑共 504 个配置并通过审计，Part 3 定为方向 A（448+672 融合），见 `experiments/visa6_userplan_2026-11-04/README.md`。剩下的是第四到第六节。

## 新版要求要点

- **数据**：只用 VisA 的 candle、capsules、cashew、chewinggum、fryum、pipe_fryum 六类，官方 1cls 划分。MVTec AD 和 wild set 不再需要。
- **必做三项对比**：模板差分（Part 1）、官方 AnomalyDINO（Part 2）、我们改进后的 AnomalyDINO（Part 3）。三者使用同一组参考图、同样的预处理和分辨率、同一套评测代码。AnomalyCLIP 和自编码器是可选项。
- **校准**：每类 `train/good` 排序后的前 20 张只用来定 OK/NG 阈值（取它们图像分数的第 95 百分位），不能进入 memory bank。
- **参考图**：由官方 AnomalyDINO 代码选取（排除校准图后，按 `pool[seed*k:(seed+1)*k]`），k = 1/2/4/8，种子 0/1/2。保存文件名，供基线和改进方法复用。
- **指标**：Image AUROC 是主指标；Pixel AUROC 计算时包含正常图。两者都要给出每个类别的数值和 6 类的不加权平均，每个 shot 报告 3 个种子的均值 ± 标准差。还要报告单图推理时间和峰值显存，并写明分辨率、计时是否包含特征提取。
- **定性分析**：5 个有代表性的困难样例，每个给出输入、mask 和热力图，并解释真实的错误。不要求凑固定数量的失败案例。
- **Part 3**：只做一个改进，与未改动的官方方法比较。如果没有提升，要用对照实验和失败案例解释原因。不做 Part 3 会被判为 Incomplete。
- **提交**：CVPR 模板 6–8 页报告（摘要末尾放 GitHub 链接，引用 Reading List 全部论文），公开 GitHub 仓库，`anomaly_demo.zip`（Demo 视频加代表性输出）。arXiv 变为可选。

## 一、数据和环境（4060）

- [ ] 环境：按 README 的 Setup 安装 CUDA 版 torch，再执行 `pip install -r requirements.txt`（已包含官方代码需要的 faiss-cpu、tifffile、tqdm）。官方 AnomalyDINO 的 requirements 写的是 `numpy==1.26`，但在 numpy 2.x 下测试过可以运行（CPU 冒烟测试），一般不需要降级。
- [ ] 下载 VisA（约 1.9 GB），解压到 `data/VisA`，然后二选一：
  ```bash
  python scripts/prepare_visa.py --visa-root data/VisA --save-folder data/VisA_pytorch
  ```
  或者在 spot-diff 仓库里运行官方的 `utils/prepare_data.py`（命令见 README）。
- [ ] 自检：
  ```bash
  python tests/test_metrics.py && python tests/test_data.py
  python scripts/make_splits.py --data-root data/VisA_pytorch/1cls --out splits/visa_rule
  ```
  检查输出的 6 类训练图数量是否为 900、542、450、453、450、450。

## 二、一键运行（4060）

代码已经全部写好，跑这一条就会按顺序完成所有实验（中断后可以重跑，已完成的部分会自动跳过）：

```bash
bash scripts/run_all.sh data/VisA_pytorch/1cls
```

依次执行：官方 AnomalyDINO（生成参考图列表）→ 核对参考图 → 模板差分 → 我们未改动的 AnomalyDINO → Part 3 的 A/B 候选（共 8 个变体）→ 汇总表 → 失败案例、对比图、Demo 输出。想顺带跑 AnomalyCLIP，就加上 `WITH_ANOMALYCLIP=1`。

跑完后按顺序检查：

- [ ] **参考图**：第 2 步应打印 `references identical`。然后把 `splits/visa/` 提交到仓库。
- [ ] **复现**：看 `results/summary/reproduction.md`。
  - “官方代码 + 官方评测”和“官方代码 + 我们的评测”的 Image AUROC 应该完全相同。
  - “我们的复现”应该和官方几乎一致（GPU 浮点误差在 0.1 以内）。
  - 如果差得多，先不要看 Part 3 的结果，把差异发给我排查。
- [ ] **主表**：`main_image_auroc.md`、`main_pixel_auroc.md`。Mean 后面带 `*` 表示有类别缺失。
- [ ] **效率**：`efficiency.md`。官方代码的峰值显存来自补丁新增的 `peak_memory_seed=*.csv`。

## 三、确定 Part 3 方向

要求是“先找到一个具体的失败模式，再给出一个有依据的改进”。建议按下面的顺序做，避免变成“在测试集上挑最好的变体”：

- [ ] 先看官方结果的失败案例（`failure_analysis/anomalydino/`，以及 `figures/` 里的对比图），把错误归类，例如：
  - 小缺陷被 14 px 的 patch 平均掉了 → 对应方向 A；
  - PCA 掩码失效、背景或摆放变化导致误报 → 对应方向 B；
  - `B_nomask` 和默认设置的差距可以说明掩码在 VisA 上有多重要。
- [ ] 根据观察到的主要失败模式选定一个方向，写清楚理由。然后看 `delta_vs_anomalydino_official.md`。
  - 这张表是同类别、同种子、同一组参考图下的成对差值；`same_references` 必须为 True。
  - 表里还有提升和下降的类别数（变化不超过 0.1 个点视为没有变化），以及推理耗时的对比。
- [ ] 报告里放选定方向的主结果，以及它各个开关的消融。另一个方向可以作为补充或负结果，简短说明即可。
- [ ] 如果没有提升：用对比图和失败案例解释原因（例如掩码修好了但缺陷本身太小）。要求明确允许这种结论。
- [ ] 如果想调整某个变体的参数，只能依据校准图或训练图来判断，不能看测试集指标。

## 四、报告素材

- [ ] 困难样例：`figures/difficult_examples_shot4.png`（每个样例一行全图、一行放大）。对应的 CSV 里有 `explanation` 列，逐个填写错误原因。也可以用 `--images` 手动指定这 5 个样例。
- [ ] Part 1 分析：在 `results/visa/template_diff/*/shot*_seed0/panels/` 和对比图里，找出由位姿、背景或光照变化导致的误报。
- [ ] few-shot 曲线：`results/summary/fewshot_*.png`。
- [ ] 流程图（手画）：模板差分、AnomalyDINO、Part 3 的改动。

## 五、提交物

- [ ] Demo：`python demo/app.py --data-root data/VisA_pytorch/1cls`，录屏，然后打包：
  ```bash
  python demo/export_examples.py --method anomalydino --shots 4 --video demo.mp4 --zip anomaly_demo.zip
  ```
- [ ] 报告：CVPR 模板 6–8 页，包含流程图、对比图和放大图，摘要末尾放 GitHub 链接，引用 Reading List 全部论文。
- [ ] GitHub 仓库公开，README 里补上代表性结果图。
- [ ] Presentation slides。
- [ ] （可选）arXiv。

## 六、接下来的改进方向（依据补跑结果）

> **运行前先读 `docs/RUNBOOK_zh.md`**（操作指南，分“原 4060 电脑”和“新电脑”两种情况）。
>
> **更新**：下面第 1、2、3、4 条都已落实为代码和第二轮实验脚本，方案和判读规则见 `docs/round2_plan.md`，运行方式是 `bash scripts/run_round2.sh ...`。第 4 条（统计显著性）已经算完：A 在每个 shot 下都显著，结果见 `experiments/visa6_userplan_2026-11-04/summary/paired_bootstrap.md`。

Part 3 只需要一个改进，A 已经确定。下面这些是**加强 A 的论证和分析**，不是要换方向。按优先级排列，最好先把第五节的必交材料做完。

**A 的现状（72 组成对比较）**
- 图像 AUROC 平均提升 0.71，bootstrap 95% CI 为 [0.53, 0.90]，58/72 组提升。注意这 72 组之间并不独立，CI 只能作为参考。
- 收益主要来自 candle（+1.26）、cashew（+1.24）、capsules（+1.08）。chewinggum 和 pipe_fryum 接近 0。
- 1-shot 提升 0.89，8-shot 提升 0.57。
- 代价：推理时间是原版的 3.3 倍，显存是 2.6 倍。最难的 5 个样例仍全部判错。

1. **（推荐，成本低）图像分数聚合方式的消融**。pipe_fryum/027 这类样例的热力图已经找到了缺陷，但图像分数低于阈值。原因可能是 mean top-1% 把只占 1 到 3 个 patch 的缺陷平均掉了。
   - 在 A 和原版上各对比 `max`、top-k（k 固定，例如 3）、mean top-1%。参数要先定好再跑，不能看测试集指标来选。
   - 这直接对应“定位到了但没判为异常”这个失败模式，可以作为 A 的补充消融。
2. **（推荐）降低 A 的开销**。成本是 A 最大的弱点，可以尝试：
   - 级联：先跑 448，只有分数落在阈值附近一段区间内的图再跑 672；
   - 672 分支减少参考图的旋转数；
   - 用半精度。
   - 报告时给出精度和延迟的权衡曲线。
3. **（分析，不改方法）校准阈值的误报偏差**。名义误报率是 5%，实际是：
   - pipe_fryum 约 31%，candle 约 18%，chewinggum 约 18%；
   - cashew 和 capsules 很低，但 cashew 漏检率达 32%。
   - 可以比较“排序前 20 张校准图”和“测试正常图”的分数分布，说明固定校准集为什么不能代表测试分布。这是一个可靠性方面的发现（对应方向 F 的动机），写进讨论部分即可。
4. **统计表述**。用“按类别和种子分层的 bootstrap”或“逐 shot 的配对检验”来报告 A 的收益，不要直接把 72 组当成独立样本。
5. **（可选）困难样例的定性分析**。5 个最难样例在 A 下仍然判错，在报告里按失败类型分类说明：细窄低对比度缺陷、正常结构的强响应、定位到了但分数不够。

**不建议现在做的**：换到 C、D、E 等新方向，或者扩展到全部 12 类。这些在要求里都是可选项，投入大，而报告和 Demo 视频还没有完成。
