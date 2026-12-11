# 运行操作指南（给运行代码的人或 AI）

本文说明如何运行**第二轮实验**（针对薄弱环节的补充实验，方案见 `docs/round2_plan.md`）。第一轮的结果已经发布在 `experiments/visa6_userplan_2026-11-04/`，不需要重跑。

请按顺序阅读：先看第 0 节的硬性规则，再在第 1 节判断自己属于哪种情况，然后只执行对应章节的命令。

---

## 0. 硬性规则（不要违反）

1. **只在分支 `claude/nice-dirac-z091c9` 上工作。** 不要推送到 `main`，也不要自行开 PR 或合并，合并由项目成员决定。
2. **不要修改下面这些已发布的记录**，它们已经审计过，有哈希校验：
   - `experiments/visa6_userplan_2026-11-04/`
   - `experiments/history/`
   - `splits/visa/`
3. **不要依据测试集指标调参或挑选变体。** 第二轮的所有设置都已在 `docs/round2_plan.md` 中固定。结果不好也要如实记录，不要换参数重跑。
4. **不要把以下内容提交到仓库**：数据集、模型权重、`configs/local.env`、结果文件夹（`results*/`，其中含有大体积的热力图和本机的绝对路径）。只提交 R7 打包生成的 `experiments/visa6_round2_<日期>/`。
5. **不要在代码里写死本机路径。** 所有本机相关的设置都放在 `configs/local.env`，见第 2.3 节。
6. 运行中如果出错，先记下完整的报错信息再处理，不要靠删除结果文件夹来“修复”问题。

---

## 1. 先判断属于哪种情况

| 情况 | 判断依据 | 看哪一节 |
|---|---|---|
| **A：原来那台 4060 电脑** | 本机有第一轮的结果文件夹（默认是 `results_supplement/`，里面有 `visa/anomalydino/.../maps.npz`） | 第 2 节 → 第 3 节 |
| **B：任何其他电脑** | 本机没有第一轮的结果文件夹 | 第 2 节 → 第 4 节 |

**为什么要区分这两种情况**：

第二轮的每个新变体都要和第一轮的基线做成对比较。最可靠的比较是两边都在**同一台电脑**上跑出来的：GPU 型号、驱动、PyTorch 版本不同，会带来很小的数值差异，有时也会让 PCA 掩码在阈值附近翻转。

- 在情况 A 中，第一轮的结果就是在这台电脑上产生的，直接拿第二轮和已发布的第一轮结果比较即可。
- 在情况 B 中，要先用 `Rbase` 在新电脑上重跑两个基线（原版 448 和 Part 3），之后只和这两个本机基线比较。同时 `Rbase` 和已发布结果的差值，本身就度量了跨设备的可复现性（预期接近 0）。

---

## 2. 通用准备（两种情况都要做）

### 2.1 代码

```bash
git clone https://github.com/Mashiro-Rm202/fsad-visa-detection.git
cd fsad-visa-detection
git checkout claude/nice-dirac-z091c9 && git pull
```

### 2.2 环境

```bash
conda create -n fsad python=3.11 -y && conda activate fsad
```

先按 https://pytorch.org 上的说明安装与本机 CUDA 版本匹配的 torch 和 torchvision，然后：

```bash
pip install -r requirements.txt
python -c "import torch; print(torch.__version__, torch.cuda.is_available())"
```

- Windows 上的 `.sh` 脚本需要用 Git Bash 或 WSL 运行，Python 脚本可以直接运行。
- Mac 没有 CUDA：可以设 `FSAD_DEVICE=mps`，但半精度（`A_half`）和显存数字都不能和 CUDA 机器上的结果对比。效率测量请在 NVIDIA GPU 上做。

### 2.3 本机设置文件（唯一需要按本机修改的地方）

```bash
cp configs/local.env.example configs/local.env
```

然后编辑 `configs/local.env`（这个文件已经被 git 忽略）：

| 变量 | 含义 | 情况 A | 情况 B |
|---|---|---|---|
| `FSAD_DATA_ROOT` | VisA 1cls 数据所在的文件夹 | 原来用的路径 | 新准备的数据路径（见 2.4） |
| `FSAD_DINOV2_HUB` | 本地 DINOv2 的 torch.hub 目录；留空表示从 GitHub 下载 | 原来的缓存路径 | 第一次联网运行后，一般在 `$HOME/.cache/torch/hub/facebookresearch_dinov2_main` |
| `FSAD_DEVICE` | `auto`、`cuda`、`cuda:1`、`mps` 或 `cpu` | `cuda` | 按本机设置 |
| `FSAD_THREADS` | CPU 线程数上限 | `4`（运行时还想正常使用电脑，就设小一些） | 专用机器可以设大，或者留空表示不限 |
| `PYTHON` | shell 脚本使用的解释器 | conda 环境里 python 的路径 | 留空表示用 PATH 里的 python |
| `FSAD_RESULTS` | 结果的根目录 | `results` | `results` |
| `FSAD_ROUND1_RESULTS` | 第一轮结果文件夹，只有 R0 需要 | `results_supplement` | 留空 |

优先级：命令行参数 > 环境变量 > `configs/local.env` > 默认值。

### 2.4 数据

VisA 约 1.9 GB，从 https://github.com/amazon-science/spot-diff 下载，解压到某个目录（例如 `$HOME/data/VisA`），然后转换成 1cls 格式：

```bash
python scripts/prepare_visa.py --visa-root $HOME/data/VisA --save-folder $HOME/data/VisA_pytorch
```

转换后，`FSAD_DATA_ROOT` 设为 `$HOME/data/VisA_pytorch/1cls`。用官方 spot-diff 脚本转换也可以；缺陷图的文件夹叫 `bad` 还是 `anomaly` 都不影响。

### 2.5 自检（必须全部通过，再进行下一步）

```bash
python tests/test_metrics.py && python tests/test_data.py
python scripts/make_splits.py --out /tmp/splits_check && diff -r splits/visa /tmp/splits_check && echo "DATA OK"
```

第二条命令必须打印 `DATA OK`。它会在本机数据上按官方规则重新生成参考图和校准图的列表，并和仓库里发布的列表逐一比对。如果不一致，说明数据或划分不同，**停止运行**，先排查数据问题。

---

## 3. 情况 A：原来那台 4060 电脑

确认 `configs/local.env` 里已经设置了 `FSAD_ROUND1_RESULTS=results_supplement`（按实际路径填写）。

```bash
bash scripts/run_round2.sh            # 默认步骤：R0 R1 R2 R3 R3b R4 R5 R6 R7
```

- 不需要跑 `Rbase`：第一轮就是在这台电脑上跑的，R6 会直接和已发布的第一轮结果做成对比较。
- 如果不想一次占用电脑太久，可以分批运行，已经完成的运行会自动跳过：

```bash
bash scripts/run_round2.sh R0 R1          # 约半小时
```

```bash
bash scripts/run_round2.sh R2 R3 R3b      # GPU，较长，建议放在夜里
```

```bash
bash scripts/run_round2.sh R4             # 只用 CPU，可以和 GPU 任务错开
```

```bash
bash scripts/run_round2.sh R5             # 测速，运行时不要有其他任务占用 GPU
```

```bash
bash scripts/run_round2.sh R6 R7          # 汇总和打包，几分钟
```

**报告时引用的比较**：`round2_bootstrap.md` 中与第一轮方法名比较的那几行，例如 `anomalydino_A_max vs anomalydino_A_res448_672`。

---

## 4. 情况 B：一台新电脑

### 4.1 先做冒烟测试（几分钟）

```bash
FSAD_SHOTS=1 FSAD_SEEDS=0 FSAD_CATEGORIES=candle bash scripts/run_round2.sh Rbase R3b R6
```

用来检查环境、数据、权重是否都正常。这次的输出写在 `results/round2/` 下，跑正式实验前请删掉：

```bash
rm -rf results/round2
```

否则正式运行时，这些已存在的小规模结果会被跳过，但它们的配置是不完整的。

### 4.2 正式运行

```bash
bash scripts/run_round2.sh Rbase R1 R2 R3 R3b R4 R5 R6 R7
```

- 新电脑上没有第一轮的热力图，所以不跑 R0。R2 会在 patch 层面精确检验同样的问题。如果需要 R0，就把旧电脑上的 `results_supplement/` 整个复制过来，并设置 `FSAD_ROUND1_RESULTS`。
- 一定要先跑 `Rbase`：之后 R1 会把校准图分数和本机的基线放在一起分析，R6 也会额外输出与本机基线的成对比较。

### 4.3 先检查跨设备的一致性

在 `round2_bootstrap.md` 中查看下面两行：
- `anomalydino_base448 vs anomalydino`
- `anomalydino_baseA vs anomalydino_A_res448_672`

它们比较的是同一个方法在两台电脑上的结果：

| 结果 | 结论 |
|---|---|
| 差值约为 0（\|Δ\| < 0.1 个百分点） | 跨设备可复现，报告里可以写明这一点 |
| 差值更大 | 如实记录。报告里**只使用本机内部的比较**（与 `_base448` 或 `_baseA` 的比较），并把跨设备差异作为一个发现写进报告 |

**报告时引用的比较**：与 `anomalydino_base448` 和 `anomalydino_baseA` 的比较。

---

## 5. 运行时的注意事项

- **耗时**（以 RTX 4060 Laptop 估算）：

| 步骤 | 耗时 |
|---|---|
| Rbase、R2、R3、R3b | 每组（72 个配置）约 1–3 小时，A 系列较慢 |
| R4 | 只用 CPU，每组约 3 小时 |
| R1、R5、R6、R7 | 都在半小时以内 |

- **后台运行并保存日志**：

```bash
nohup bash scripts/run_round2.sh R2 R3 R3b > round2_gpu.log 2>&1 &
```

- **中断后续跑**：`metrics.json` 在所有输出都写完之后才会生成，所以中断时只跑了一半的配置，下次会自动重新跑；已完成的配置会被跳过。不要手动删除已完成的结果。
- **显存不足**（8 GB 显卡跑 A 系列时可能出现）：只对出问题的那一步，在命令里加 `--opt bank_chunk=8192`，这只影响分块大小，不影响结果。在 `run_round2.sh` 中，可以在对应的 `--opt` 后面加上 `bank_chunk=8192`。
- **线程数**：`FSAD_THREADS` 越小，运行时电脑越流畅，但实验也越慢。
- **测速（R5）时**，不要同时运行其他 GPU 任务，否则测出的时间不可信。

---

## 6. 跑完之后

1. R7 会生成 `experiments/visa6_round2_<日期>/`，包含：
   - `runs.jsonl`
   - `predictions.csv.gz`
   - `calibration_scores.jsonl`
   - `summary/`
   - `environment.json`
   - `manifest.json`
   - `README.md`
   
   确认里面没有大文件，也没有本机的绝对路径。
2. 按 `docs/round2_plan.md` 中每一项的判读规则，把结论填进这个目录的 `README.md` 的 “Conclusions” 一节。每项要写清楚：结果、95% 置信区间、结论。数字只能来自 `summary/` 里的文件。
3. 提交并推送到工作分支（不要合并到 `main`）：

```bash
git add experiments/visa6_round2_*
git commit -m "Round 2 results on <机器名>"
git push origin claude/nice-dirac-z091c9
```

4. 结果文件夹 `results/round2/`（含热力图）保留在本机，后面画图要用。需要换电脑时，整个复制过去即可；画图脚本加上 `--data-root` 参数，会自动把旧路径映射到新电脑的数据目录。

---

## 7. 文件速查

| 文件 | 作用 |
|---|---|
| `configs/local.env.example` | 本机设置的模板 |
| `fsad/settings.py`、`scripts/common.sh` | 读取本机设置（Python 和 shell 各一份） |
| `scripts/run_round2.sh` | 第二轮的全部步骤（R0–R7、Rbase） |
| `docs/round2_plan.md` | 每个步骤的目的和判读规则（运行前已固定） |
| `scripts/paired_bootstrap.py` | 成对显著性检验 |
| `scripts/calibration_gap.py` | 分析校准阈值的误报偏差 |
| `scripts/score_aggregation.py` | 图像分数聚合方式的消融（基于已保存的热力图） |
| `scripts/package_round2.py` | 打包可提交的结果记录 |
| `experiments/visa6_userplan_2026-11-04/` | 第一轮已发布的结果（只读） |
| `scripts/run_round3.sh`、`docs/round3_plan.md` | 第三轮（E 完整、十二类、鲁棒性）的步骤和判读规则，见第 8 节 |
| `fsad/perturb.py` | 鲁棒性实验的 5 种固定扰动 |
| `scripts/check_consistency.py` | 当前代码能否复现已发布分数（第三轮 C0） |
| `scripts/round3_summary.py`、`scripts/robustness_devcheck.py` | 第三轮的汇总表和扰动强度说明 |
| `experiments/visa6_round2_2026-11-06/` | 第二轮已发布的结果（只读） |

---

## 8. 第三轮（E 完整、十二类、鲁棒性）

方案和判读规则见 [`docs/round3_plan.md`](round3_plan.md)，运行前已经固定。第 0 节的硬性规则同样适用；另外：

- `experiments/visa6_round2_2026-11-06/` 和第一轮一样只读。
- 第三轮会新建 `splits/visa_extra/`（其余 6 类的参考图和校准图列表），这个目录要和结果一起提交。`splits/visa/` 仍然不能修改。
- 第三轮的结果只和已发布的第一、二轮结果比较，所以**必须在原来那台 4060 上运行**。在新电脑上运行时，C0 会报告差异；这时要先按第 4 节在本机重跑基线，并且不要把新电脑的结果和已发布结果混在一张表里。

### 8.1 先拉取最新代码并自检

```bash
git pull origin claude/nice-dirac-z091c9
python -m pytest -q tests
```

### 8.2 冒烟测试（几分钟，确认流程能跑通）

```bash
FSAD_ROUND3_RESULTS=results/round3_smoke FSAD_SHOTS=1 FSAD_SEEDS=0 FSAD_CATEGORIES=candle FSAD_EXTRA_CATEGORIES=pcb1 FSAD_PERTURB="blur rotate" FSAD_EXTRA_SPLITS=results/round3_smoke/splits_extra bash scripts/run_round3.sh E1 T0 T1 R1 S
```

看到 `Round 3 done` 即可（统计步骤会因为配置不全而跳过一些比较，这是正常的）。冒烟测试不包含 C0，C0 是正式运行的第一步。然后删掉冒烟结果，不要提交：

```bash
rm -rf results/round3_smoke
```

### 8.3 正式运行

建议分批运行，每批都放到后台并保存日志。GPU 步骤一次只跑一批；只用 CPU 的模板步骤（`T1t`、`R1t`）可以同时在另一个终端运行。

```bash
nohup bash scripts/run_round3.sh C0 E1 E2 > round3_E.log 2>&1 &
```

```bash
nohup bash scripts/run_round3.sh T0 T1 R0 R1 > round3_TR.log 2>&1 &
```

```bash
nohup bash scripts/run_round3.sh T1t R1t > round3_cpu.log 2>&1 &
```

所有 GPU 步骤都结束、没有其他 GPU 任务时，再测速：

```bash
bash scripts/run_round3.sh E5
```

最后统计和打包：

```bash
bash scripts/run_round3.sh S P
```

注意：
- **C0 失败（打印 `DIFFERENT`，脚本停止）时，不要继续**。先看 `results/round3/summary/consistency_check.md`，把差异发给维护代码的人排查。
- `T0` 第一次运行时会生成 `splits/visa_extra/`；以后再运行，会用本机数据重新生成并比对，必须打印 `matches the data`。
- 耗时和中断续跑与第 5 节相同：已完成的配置会被跳过。

### 8.4 跑完之后

1. `P` 会生成 `experiments/visa6_round3_<日期>/`。和第 6 节一样，检查没有大文件和本机绝对路径。
2. 按 `docs/round3_plan.md` 每一项的判读规则，在这个目录的 `README.md` 中填写结论：结果、95% 置信区间、结论。数字只能来自 `summary/` 中的文件：
   - E：`round3_bootstrap_E.md`、`coreset_budget.md`、`efficiency.md`；
   - 十二类：`round3_bootstrap_twelve_other6.md`、`round3_bootstrap_twelve_all12.md`、`twelve_categories.md`；
   - 鲁棒性：`round3_bootstrap_robustness.md`、`robustness.md`、`robustness_devcheck.md`；
   - C0：`consistency_check.md`。
3. 提交结果目录和 `splits/visa_extra/`，推送到工作分支：

```bash
git add experiments/visa6_round3_* splits/visa_extra
git commit -m "Round 3 results on <机器名>"
git push origin claude/nice-dirac-z091c9
```

