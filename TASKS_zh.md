# 迁移到 4060 & 接下来的任务（2026-10-14）

> 此清单对应旧任务书，保留供追溯。新版无需执行这里的 MVTec/wild/arXiv 必需项。
> 新版运行说明见 README，结果位于 `results_revised`，完整性由 `scripts/audit_revised.py` 检查。

截止日期约为 11 月初。进度历史见 `NOTES_zh.md`。

---

## 一、迁移包里有什么

`transfer_to_4060/` 文件夹：

| 文件 | 内容 | 放到 4060 的哪里 |
|---|---|---|
| `project2_fsad_code.zip` | 代码、文档、`results_sanity/`（Mac 初测结果），以及精简后的 `third_party/AnomalyCLIP`（只保留 epoch_15 两个权重） | 解压到任意工作目录，例如 `D:\project2_fsad` |
| `mvtec_anomaly_detection.tar.xz` | MVTec AD 原始压缩包 | 解压到 `project2_fsad/data/mvtec_anomaly_detection/` |
| `model_cache.zip` | CLIP ViT-L/14@336px 权重和 DINOv2 torch.hub 缓存（代码 + ViT-S/14 权重） | 解压到用户目录下的 `.cache/`（见下） |

## 二、4060 上的环境配置

```bash
conda create -n fsad python=3.11 -y
conda activate fsad
# 去 https://pytorch.org 选 CUDA 版本的安装命令（例如 cu124），先装 torch + torchvision
pip install -r requirements.txt
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

**模型缓存**（避免重新下载约 1GB）：把 `model_cache.zip` 解压到用户目录：
- Windows：`C:\Users\<用户名>\.cache\`
- Linux：`~/.cache/`

解压后应该有：
- `.cache/clip/ViT-L-14-336px.pt`
- `.cache/torch/hub/facebookresearch_dinov2_main/`
- `.cache/torch/hub/checkpoints/dinov2_vits14_pretrain.pth`

**数据**：
- Windows：用 7-Zip，或在 PowerShell 里运行 `tar -xf mvtec_anomaly_detection.tar.xz -C data\mvtec_anomaly_detection`
- Linux：`tar -xJf mvtec_anomaly_detection.tar.xz -C data/mvtec_anomaly_detection`

解压后 `data/mvtec_anomaly_detection/bottle/train/good/` 下应有 209 张图。

**自检**（几分钟，确认迁移成功）：
```bash
python tests/test_metrics.py
python scripts/run.py --data-root data/mvtec_anomaly_detection --categories bottle --method anomalydino --shots 1 --seeds 0 --out results_check
```
应得到约 I-AUROC 99.9 / P-AUROC 98.8 / AUPRO 96.1（与 Mac 结果一致；GPU 和 MPS 的数值可能有 0.1 级别的浮点差异）。

> Windows 注意：`.sh` 脚本需要 Git Bash 或 WSL；Python 脚本都是跨平台的。

---

## 三、接下来的任务

### 第 2 周（10/14–10/20）：拿到 Part 1 + Part 2 全部主结果

- [ ] **向助教确认 course subset 类别**，修改 `configs/categories.yaml`。确认前先用暂定的 10 类跑。
- [ ] **AnomalyDINO 主实验**（Part 2a，报告主表 + few-shot 曲线）：
  ```bash
  python scripts/run.py --data-root data/mvtec_anomaly_detection --method anomalydino --shots 1 2 4 8 --seeds 0 1 2 --save-maps --save-panels 2
  ```
- [ ] **官方 AnomalyDINO 复现**：`bash scripts/run_official_anomalydino.sh`，需要 `pip install faiss-gpu` 或 `faiss-cpu`。与上一项结果对比，做成“官方 vs 我们”的复现表。
- [ ] **AnomalyCLIP**（Part 2b，zero-shot）：
  ```bash
  python scripts/run.py --data-root data/mvtec_anomaly_detection --method anomalyclip --save-maps --save-panels 2
  python scripts/run_official_anomalyclip.py --data-root data/mvtec_anomaly_detection --categories bottle cable hazelnut screw transistor carpet grid leather tile wood
  ```
- [ ] **Part 1a 配准差分**：
  ```bash
  python scripts/run.py --data-root data/mvtec_anomaly_detection --method template_diff --shots 1 2 4 8 --seeds 0 1 2 --save-panels 2
  ```
  可以再做对齐方式的消融：`--opt align=none --tag noalign`、`--opt align=orb motion=homography --tag orb`。
- [ ] **Part 1b 自编码器**（GPU 上训练快很多）：
  ```bash
  python scripts/run.py --data-root data/mvtec_anomaly_detection --method autoencoder --shots -1 8 --seeds 0 --opt steps=2000
  ```
- [ ] 汇总：`python scripts/aggregate.py --results results`
- [ ] 核对 AnomalyCLIP 论文附录的分类别表格（bottle pixel AUROC 我们和官方代码都是 82.5，我印象中论文约 90，未核对原文）。

### 第 3 周（10/21–10/27）：Part 3 + 泛化

- [ ] 选定 Part 3 方向（候选见 `NOTES_zh.md`；推荐 B 背景抑制或 D 融合），每个改动用 `--tag` 单独跑消融。
- [ ] 下载 VisA，运行 `scripts/prepare_visa.py`，再跑 `--dataset visa --categories visa_all`。
- [ ] 拍 wild set：一个日常物体、受控和变化两种条件、至少 3 种人为缺陷、画 mask。按 README 的目录放好，运行时加 `--dataset custom`。
- [ ] 效率表：`results/summary/efficiency.md`，内容是 4060 上的耗时、显存和 memory bank 大小。

### 第 4 周（10/28–11/初）：收尾

- [ ] 失败案例：`python scripts/failure_cases.py --runs results/mvtec/anomalydino/*/shot4_seed0 --top 3`，在 CSV 里填写 cause，**至少 20 个**。
- [ ] Demo 视频：`python demo/app.py --data-root data/mvtec_anomaly_detection`，录屏后打包成 `anomaly_demo.zip`。
- [ ] 报告（CVPR 模板 6–8 页）。摘要末尾放 GitHub 链接，引用 Reading List 全部论文。
- [ ] **arXiv**：尽早注册并找老师或助教背书，留出 1–2 个工作日审核。
- [ ] GitHub 公开仓库：注意 `.gitignore` 已排除数据、结果、第三方代码和压缩包。
- [ ] Presentation slides。
