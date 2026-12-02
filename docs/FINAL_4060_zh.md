# 4060 收尾任务：干净环境复现、Demo 视频和 anomaly_demo.zip

> **已完成（2026-12-02）**，结果见 [`experiments/demo_and_reproduction_2026-12/`](../experiments/demo_and_reproduction_2026-12/README.md)。视频和 zip（共约 7 MB）保存在开发分支 `claude/nice-dirac-z091c9` 的 `experiments/demo_and_reproduction_2026-12/artifacts/`，`main` 上不保存。

给在 4060 电脑上运行的人或 AI。按顺序做，每一步的检查通过了再做下一步。预计 1–2 小时，其中 GPU 计算约 20–30 分钟。

## 0. 规则

- 只在分支 `claude/nice-dirac-z091c9` 上工作，**不要推送到 `main`**，不要开 PR，不要删分支。
- 不要修改已发布的结果：`experiments/visa6_*`、`experiments/history/`、`splits/`。新结果放进新文件夹（见第 6 步）。
- 不要提交数据集图片、模型权重、本机绝对路径、`configs/local.env`，也不要提交 `.mp4` 和 `.zip`（体积大，单独交给用户）。
- 任何一步结果和预期不符：停下来，记录完整输出，不要改代码去“修”数字，把情况报告给用户。
- 不要用测试标签调任何参数。

## 1. 拉取代码，确认本机设置

```bash
cd <仓库目录>
git fetch origin claude/nice-dirac-z091c9
git checkout claude/nice-dirac-z091c9
git pull --ff-only origin claude/nice-dirac-z091c9
git log --oneline -1
```

确认 `configs/local.env` 存在，且 `FSAD_DATA_ROOT`（VisA 1cls 目录）、`FSAD_DINOV2_HUB`（本地 DINOv2 hub 目录）、`FSAD_DEVICE=cuda` 都正确。第一轮用的就是这台机器上的这些设置。

## 2. 新建干净环境（不要复用原来的 py311 环境）

```bash
conda create -n fsad-clean python=3.11 -y
conda activate fsad-clean
pip install torch==2.12.1 torchvision==0.27.1 --index-url https://download.pytorch.org/whl/cu130
pip install -r requirements-lock.txt
pip install pytest playwright imageio-ffmpeg
python -m playwright install chromium ffmpeg
```

`playwright install` 如果提示缺系统库，运行 `python -m playwright install-deps chromium`（需要 sudo）。

检查（全部必须通过）：

```bash
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
python -m pytest -q tests
python scripts/verify_all_archives.py
pip freeze > /tmp/fsad-clean-freeze.txt
```

预期：`2.12.1+cu130 True NVIDIA GeForce RTX 4060 Laptop GPU`；9 个测试通过；四个归档都通过。

## 3. 复现检查（4-shot，seed 0，六个类别，三个方法）

结果写进一个新目录，不要覆盖 `results_supplement/` 等原有结果：

```bash
OUT=results/repro_2026-12
RUN="python scripts/run.py --refs-from splits/visa --shots 4 --seeds 0 --save-maps --out $OUT"
$RUN --method anomalydino --tag A_res448_672 --opt "resolutions=[448,672]"   # Part 3
$RUN --method anomalydino                                                  # Part 2（本地实现）
$RUN --method template_diff                                                # Part 1
python scripts/check_reproduction.py --results $OUT/visa | tee /tmp/repro_check.txt
```

预期：18 组都能匹配上归档。Part 2、Part 3 的 image AUROC 差值应为 0 或极小（小于 0.1 个百分点）；Part 1 在同一台机器上也应一致。如果有差异，`max|d-score|` 和 `flips` 两列会说明是多少张图、差多少。**不论结果如何都如实记录**，脚本退出码为 1 时不要重跑碰运气，直接报告。

## 4. 代表性输出

```bash
python demo/export_examples.py --results $OUT/visa --method anomalydino_A_res448_672 \
    --shots 4 --seed 0 --out results/anomaly_demo
```

预期：`24 outputs written`（六类各 4 张：正常、缺陷各 2 张，错例优先）。打开几张 `results/anomaly_demo/outputs/*.jpg` 看一下：每张图有输入（绿色为真值）、热力图、预测区域三栏，以及分数、阈值和 OK/NG。

## 5. Demo 视频

先在一个终端启动 Demo（保持运行）：

```bash
python demo/app.py --port 7860
```

再在另一个终端录制（视频文件放在 `results/anomaly_demo` **之外**，第 6 步打包时才复制进去）：

```bash
mkdir -p results/demo_video
python demo/record_demo.py --out results/demo_video/demo.mp4 --check   # 数据目录从 configs/local.env 读取
```

脚本会自动打开浏览器、依次上传四张测试图、选 Part 3 模型、4 张参考图、点 Detect，并在画面下方显示说明。四个案例：

| 类别 | 图片 | 真值 | 预期结果（归档的 Part 3 分数 / 阈值） |
|---|---|---|---|
| chewinggum | test/anomaly(或 bad)/035.JPG | 缺陷 | NG，0.3069 / 0.1480 |
| candle | test/good/0869.JPG | 正常 | OK，0.1325 / 0.1617 |
| pipe_fryum | test/anomaly(或 bad)/027.JPG | 缺陷 | OK（漏检，失败案例），0.1450 / 0.1833 |
| candle | test/good/0400.JPG | 正常 | NG（误报，失败案例），0.2469 / 0.1617 |

`--check` 会把画面上的分数和阈值与归档比较（容差 0.001），不一致时退出码为 1。

录完后检查：

```bash
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height -of compact results/demo_video/demo.mp4
cat results/demo_video/demo.json
```

预期：H.264、1440×900，时长 1–3 分钟（每个案例要先拟合参考图并对 20 张校准图打分，GPU 上每次几秒到十几秒）。用 `ffmpeg -ss <秒> -i demo.mp4 -frames:v 1 frame.png` 抽几帧看：分数表、热力图和底部说明都要清楚可读。

如果 Playwright 在 WSL 里无法运行：改为人工录屏（例如 Windows 的 OBS 或 Xbox Game Bar），在浏览器里打开 `http://127.0.0.1:7860`，按上表四个案例依次操作，每个结果停留 5 秒以上，导出 MP4。

## 6. 打包和归档

```bash
python demo/export_examples.py --results $OUT/visa --method anomalydino_A_res448_672 \
    --shots 4 --seed 0 --out results/anomaly_demo --video results/demo_video/demo.mp4 \
    --zip results/anomaly_demo.zip
unzip -l results/anomaly_demo.zip | tail -3
```

预期：zip 里有 `anomaly_demo/demo.mp4`、`anomaly_demo/summary.csv` 和 24 张 `outputs/*.jpg`。

把轻量证据提交到一个**新**文件夹 `experiments/demo_and_reproduction_2026-12/`：

```bash
D=experiments/demo_and_reproduction_2026-12
mkdir -p $D/outputs
cp /tmp/repro_check.txt $D/reproduction_check.txt
cp /tmp/fsad-clean-freeze.txt $D/pip_freeze.txt
cp results/demo_video/demo.json $D/demo_video_scores.json
cp results/anomaly_demo/summary.csv $D/demo_outputs_summary.csv
cp results/anomaly_demo/outputs/*.jpg $D/outputs/
```

（2026-12-02 起 `export_examples.py` 已自动写相对路径。）`demo_outputs_summary.csv` 和 `demo_video_scores.json` 里如果有本机绝对路径（例如 `/home/xzx/...`），把路径改成 `类别/test/文件夹/文件名` 的相对形式再提交。然后在该文件夹写一个简短的 `README.md`：运行日期、提交号（`git rev-parse HEAD`）、GPU 和驱动（`nvidia-smi`）、环境（conda 新建、`requirements-lock.txt`）、第 3 步的复现结论（逐组差值摘要）、第 5 步的四个案例分数，以及视频和 zip 的文件大小和 SHA-256（`sha256sum`）。视频和 zip 本身不提交。

```bash
git add experiments/demo_and_reproduction_2026-12
git commit -m "Demo outputs and clean-environment reproduction on the RTX 4060"
git push -u origin claude/nice-dirac-z091c9
```

## 7. 向用户汇报

- 第 2 步：环境版本、测试和归档检查结果。
- 第 3 步：18 组复现的差值表（贴 `reproduction_check.txt` 的内容）。
- 第 5 步：视频时长、四个案例的分数和判定、`--check` 是否通过、是自动录制还是人工录制。
- `results/anomaly_demo.zip` 和 `results/demo_video/demo.mp4` 的完整路径、大小和 SHA-256。
- 任何失败或与预期不符的地方，附完整报错。
