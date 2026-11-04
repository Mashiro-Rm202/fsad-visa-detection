# 任务清单（按新版要求，2026-11-04 更新）

要求文档：`docs/project_brief.pdf`（Spring 2027 版）。截止日期以 Canvas 为准。进度和决策记录见 `NOTES_zh.md`。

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

## 二、Part 2：官方 AnomalyDINO 复现（必做，最先跑）

- [ ] 运行：
  ```bash
  bash scripts/run_official_anomalydino.sh data/VisA_pytorch/1cls
  ```
  脚本会自动 clone 官方仓库、固定到 `b9d1c26` 并打补丁，然后跑 6 类 × 1/2/4/8 shots × 3 个种子。参考图文件名写到 `splits/visa/`。
- [ ] 检查参考图：`diff -r splits/visa splits/visa_rule` 应该没有任何输出。然后把 `splits/visa/` 提交到仓库。
- [ ] 用我们的评测代码评测官方结果：
  ```bash
  python scripts/import_official_anomalydino.py --data-root data/VisA_pytorch/1cls --save-maps
  ```
  终端会把我们的 I-AUROC 和官方评测打印在一起。Image AUROC 应该完全相同；Pixel AUROC 只会因为评测分辨率（256 和原图）不同而略有差别。
- [ ] 复现表：官方 `results_VisA/.../metrics_seed=*.json` 的数值和 AnomalyDINO 论文里的 VisA 结果对比（论文使用的是全部 12 类，比较时要注明这一点）。

## 三、Part 1：模板差分（必做）

- [ ] 运行：
  ```bash
  python scripts/run.py --data-root data/VisA_pytorch/1cls --method template_diff --refs-from splits/visa --save-maps --save-panels 2
  ```
- [ ] 消融（可选，每项用 `--tag` 区分）：`--opt align=none --tag noalign`、`--opt n_templates=3 --tag top3`、`--opt open_size=0 --tag nomorph`。
- [ ] 分析：挑出由位姿、背景或光照变化导致误报的样例，作为报告里 Part 1 的分析内容。

## 四、Part 3：一个改进（必做）

- [ ] 先跑未改动的复现版，确认它和官方结果一致：
  ```bash
  python scripts/run.py --data-root data/VisA_pytorch/1cls --method anomalydino --refs-from splits/visa --save-maps
  ```
  在合成数据上我们的复现和官方代码已经逐位一致；在真实 VisA 上应该基本一致（DINOv2 在 GPU 上可能有微小的浮点差异）。
- [ ] 选一个方向，先从官方结果的失败案例里找出具体的失败模式，再决定。候选方向见 `NOTES_zh.md`。
- [ ] 每个改动用 `--tag` 单独跑，所有对照都必须使用 `--refs-from splits/visa`。
- [ ] 如果主指标没有提升，用对照实验和失败案例解释原因。

## 五、汇总、定性分析、效率

- [ ] `python scripts/aggregate.py --results results`，主表是 `results/summary/main_image_auroc.md` 和 `main_pixel_auroc.md`。如果 Mean 后面带 `*`，说明有类别缺失，需要补跑。
- [ ] 效率表 `results/summary/efficiency.md`：`infer_ms` 包含特征提取。官方代码的计时来自它自己的 `measurements_seed=*.csv`，没有记录显存，需要时可用 `nvidia-smi` 补测。
- [ ] 困难样例：
  ```bash
  python scripts/failure_cases.py --runs results/visa/anomalydino/*/shot4_seed0 --top 3
  ```
  从中挑 5 个有代表性的样例，在 CSV 的 `cause` 列里填写原因。

## 六、提交物

- [ ] Demo：`python demo/app.py --data-root data/VisA_pytorch/1cls`，录屏，然后把视频和代表性输出打包成 `anomaly_demo.zip`。
- [ ] 报告：CVPR 模板 6–8 页，包含流程图、对比图和放大图，摘要末尾放 GitHub 链接。
- [ ] GitHub 仓库公开，README 写清楚依赖、数据准备、权重、运行命令和代表性结果图。
- [ ] Presentation slides。
- [ ] （可选）arXiv、AnomalyCLIP（`--method anomalyclip`，使用 MVTec 训练的 prompt，报告里要写明训练数据来源）。
