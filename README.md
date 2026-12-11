# Few-Shot Industrial Anomaly Detection on VisA

[![Report (PDF)](https://img.shields.io/badge/report-PDF-b31b1b.svg)](report/main.pdf)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)
![PyTorch 2.12](https://img.shields.io/badge/pytorch-2.12-ee4c2c.svg)

**Template differencing, AnomalyDINO and multi-resolution fusion with one to eight normal
reference images.** Term Project 2 of AIAA 3201 (Introduction to Computer Vision, Spring 2027),
HKUST (Guangzhou) — Zhixuan XU, Zichun ZHOU.

Given 1, 2, 4 or 8 defect-free images of a product, the system scores a new image, decides OK
or NG at a calibrated threshold and produces a heatmap of the suspicious region. All methods
share the same reference images, calibration images and evaluation code on six VisA
categories (candle, capsules, cashew, chewinggum, fryum, pipe_fryum).

![The three systems: Part 1 template difference, Part 2 AnomalyDINO at 448 px, Part 3 adds a 672 px branch and fuses both](docs/assets/pipeline.png)

**[Report (PDF)](report/main.pdf)** ·
**[Demo outputs and RTX 4060 reproduction](experiments/demo_and_reproduction_2026-12/README.md)** ·
**[Results](#results)** · **[Quick start](#quick-start)** ·
[Project brief](docs/project_brief.pdf)

## Highlights

- **Fusion helps, resolution alone does not.** Adding a 672 px memory bank to AnomalyDINO and
  averaging both branches raises image AUROC from 95.67 to 96.39 % (+0.71 points, 95 % CI
  [+0.41, +1.04]); 672 px alone is not significantly better than 448 px.
- **The gain transfers.** On six VisA categories never used to design the method it is
  +2.18 points [+1.61, +2.77].
- **The cost can be cut.** A k-centre coreset that keeps 10 % of the memory bank keeps the
  accuracy at 23 % of the GPU memory; a random subset of the same size does not.
- **Ranking is robust, the threshold is not.** The nominal 5 % false-alarm rate is about 15 %
  on clean test data and 30–79 % under mild blur, noise or JPEG compression.
- **Everything is checkable.** 2,790 evaluated configurations with per-image predictions;
  `python scripts/verify_all_archives.py` re-checks every published number without data or
  a GPU, and a clean-environment rerun on the RTX 4060 reproduces the archived scores exactly.

## Contents

[Quick start](#quick-start) · [Results](#results) · [Method](#method-summary) ·
[Evaluation protocol](#evaluation-protocol) · [Setup and data](#setup-and-data) ·
[Reproducing the experiments](#reproducing-the-experiments) · [Demo](#demo) ·
[Repository layout](#repository-layout) · [Citation](#citation) · [License](#license)

## Quick start

```bash
git clone https://github.com/Mashiro-Rm202/fsad-visa-detection.git && cd fsad-visa-detection
conda create -n fsad python=3.11 -y && conda activate fsad
pip install torch==2.12.1 torchvision==0.27.1 --index-url https://download.pytorch.org/whl/cu130
pip install -r requirements-lock.txt

# 1. check every published result (no data, no GPU, under a minute)
python scripts/verify_all_archives.py

# 2. with VisA prepared (see "Setup and data"): Part 3 on one category, 4 references, seed 0
python scripts/run.py --data-root data/VisA_pytorch/1cls --categories candle \
    --method anomalydino --opt "resolutions=[448,672]" --shots 4 --seeds 0 --refs-from splits/visa
#    expected: [candle] shot=4 seed=0 I-AUROC= 93.4 ...

# 3. interactive demo: upload an image, get score, OK/NG and heatmap
python demo/app.py --data-root data/VisA_pytorch/1cls
```

## Results

Image AUROC (%), unweighted mean over the six categories, mean ± std over three reference
draws (504 audited configurations: 6 categories × k ∈ {1, 2, 4, 8} × 3 seeds per method).
Latency and peak GPU memory: RTX 4060 Laptop, 4-shot, feature extraction included.

| Method | 1-shot | 2-shot | 4-shot | 8-shot | ms / image | CUDA peak |
|---|---:|---:|---:|---:|---:|---:|
| Part 1: template difference (ECC) | 58.9 ± 2.6 | 63.7 ± 4.6 | 66.2 ± 3.9 | 65.0 ± 3.1 | 156 (CPU) | – |
| Part 2: official AnomalyDINO (448) | 94.6 ± 1.0 | 95.3 ± 0.6 | 96.1 ± 0.5 | 96.6 ± 0.7 | 64 | 455 MiB |
| **Part 3: 448 + 672 fusion (ours)** | **95.5 ± 0.6** | **96.1 ± 0.4** | **96.7 ± 0.3** | **97.2 ± 0.6** | 212 | 1196 MiB |

Pixel AUROC (normal test images included with all-zero masks):

| Method | 1-shot | 2-shot | 4-shot | 8-shot |
|---|---:|---:|---:|---:|
| Part 1: template difference (ECC) | 64.4 ± 0.6 | 64.1 ± 0.3 | 63.8 ± 0.3 | 63.5 ± 0.3 |
| Part 2: official AnomalyDINO (448) | 97.8 ± 0.1 | 97.9 ± 0.1 | 98.1 ± 0.0 | 98.2 ± 0.0 |
| **Part 3: 448 + 672 fusion (ours)** | **98.2 ± 0.1** | **98.3 ± 0.1** | **98.5 ± 0.1** | **98.6 ± 0.0** |

- **Part 3 vs. Part 2** (72 pairs with identical references): image AUROC +0.71, pixel AUROC
  +0.37, AUPRO +1.23 points; image AUROC improves in 58 of 72 pairs. A paired bootstrap over
  test images gives +0.71 [95 % CI +0.41, +1.04] and a positive lower bound at every shot
  ([paired_bootstrap.md](experiments/visa6_userplan_2026-11-04/summary/paired_bootstrap.md)).
- **Cost**: 3.3× the latency and 2.6× the GPU memory of Part 2 (cache-disabled benchmark,
  disk decoding excluded). The 448 px timing comes from our re-implementation, which gives
  exactly the image AUROC of the official code on all 72 configurations.
- **Negative results are kept**: a reference-fitted PCA foreground mask (direction B) changes
  image AUROC by −0.06, and Part 3 still misclassifies all five fixed difficult examples.
- **Pre-registered**: the Part 3 direction, the ablations, the coreset budget, the held-out test
  and the perturbation strengths were written down before their runs; no setting was tuned on
  test labels.

Per-category tables: [image](experiments/visa6_userplan_2026-11-04/summary/main_image_auroc.md),
[pixel](experiments/visa6_userplan_2026-11-04/summary/main_pixel_auroc.md),
[all metrics](experiments/visa6_userplan_2026-11-04/summary/overall.md),
[paired comparisons](experiments/visa6_userplan_2026-11-04/summary/controlled_comparisons.csv),
[efficiency](experiments/visa6_userplan_2026-11-04/summary/efficiency.md).

![Few-shot curves of Part 2, Part 3 and the 672 px control](experiments/visa6_userplan_2026-11-04/summary/part3_focused.png)

Demo output of Part 3 on a defective chewing gum (4 references, seed 0): input with the
ground truth in green, heatmap, predicted region, score and OK/NG decision. More panels,
including errors, are in [`experiments/demo_and_reproduction_2026-12/outputs/`](experiments/demo_and_reproduction_2026-12/outputs);
the five hardest cases of every method are in
[`difficult_examples.png`](experiments/visa6_userplan_2026-11-04/figures/difficult_examples.png).

![Demo panel: defective chewing gum detected as NG](experiments/demo_and_reproduction_2026-12/outputs/chewinggum_defect_035_NG.jpg)

### Further experiments

Δ is the paired-bootstrap difference in image AUROC (percentage points, 95 % CI) over all
shots and seeds of the six course categories unless stated otherwise.

| Question | Result |
|---|---|
| Is it only the higher resolution? | 672 px alone vs. 448: +0.28 [−0.37, +0.93], not significant; fusion vs. 672 alone: +0.43 [+0.05, +0.80] |
| Multiple layers instead of scales? | blocks 8 + 11 at 448 px: +0.20, interval contains 0; significantly worse than fusion (−0.51) |
| Max instead of top-1 % mean? | −1.10 at 448 px; helps pipe_fryum, hurts candle and cashew |
| Cheaper fusion | half precision −0.01 and 30 % faster; k-centre coreset with 10 % of both banks +0.15 [+0.05, +0.26] at 273 instead of 1196 MiB |
| Does the coreset selection matter? | k-centre vs. a random subset of the same size: +0.57 [+0.30, +0.85] at 10 %; indistinguishable at 50 % |
| Held-out categories (macaroni1/2, pcb1–4, evaluated once with unchanged settings) | fusion vs. 448: **+2.18 [+1.61, +2.77]**, 67 of 72 configurations improve; all twelve categories +1.45 [+1.12, +1.78] |
| Why is the false-positive rate 14–16 % instead of 5 %? | 95th percentile of 20 values (≈ 8 % in theory) plus the fixed choice of the first 20 files; with 100 other normals the FPR is 6.3–6.4 % |
| Perturbed test images (darker, rotation 5°, noise, blur, JPEG 30) | the DINOv2 models lose 0–4 points of image AUROC (the template baseline loses 5.8 under darker lighting), but their FPR at the clean threshold rises to 30–79 % under noise, blur and JPEG; fusion is not more robust |
| Part 1 design choices (4-shot, seed 0) | thumbnail size 16/32/64 px makes no significant difference; RGB-only weights +1.94 [+0.28, +3.68] I-AUROC and 79.9 vs. 64.0 % pixel AUROC; the pre-specified baseline is kept |

Sources: [round 2 results](experiments/visa6_round2_2026-11-06/README.md),
[round 3 results](experiments/visa6_round3_2026-11-13/README.md),
[Part 1 sensitivity](experiments/visa6_template_sensitivity_2026-11-13/README.md). The report
discusses all of them; its tables are generated from these archives by
[`report/make_assets.py`](report/make_assets.py).

## Method summary

| Method | Settings |
|---|---|
| Template difference | shorter edge 448 px (as AnomalyDINO), closest reference by 32×32 thumbnail L2, ECC affine alignment, 0.5·\|ΔRGB\| + 0.5·(1−SSIM), grey opening 3 px, Gaussian σ = 4 px @1024; regions: threshold + opening/closing + small-component removal |
| AnomalyDINO (official) | official code pinned at `b9d1c26` + [patch](scripts/patches/anomalydino_visa_course.patch) (six categories, calibration exclusion, reference lists, peak memory); `dinov2_vits14`, 448 px, `agnostic` preprocessing |
| AnomalyDINO (ours) | same pipeline: 8 rotations of the references, PCA background mask of test patches, 1-NN cosine distance, image score = mean of the top 1 % patch distances, map = upsampling + Gaussian σ = 4 |
| **Part 3: multi-resolution fusion** | one memory bank per input resolution (448 and 672 px); each test image is scored at both; the upsampled patch-distance maps and the two image scores are averaged. Finer 672 px patches cover small defects with more patches, the 448 px branch keeps the context |

Other switches of `--method anomalydino` (`--opt key=value`, all off by default):
`layers=[8,11]` (multi-layer features), `ms_fuse=max`, `mask_source=reference`
(`mask_threshold=otsu`), `mask_ref_images=true`, `mask_min_fg=0.1`, `masking=false`.

## Evaluation protocol

* **Calibration**: per category, the first 20 files of `train/good` in sorted order. They only
  set the OK/NG threshold (95th percentile of their image scores) and never enter a memory bank.
* **References**: the official AnomalyDINO rule after removing the calibration files,
  `pool[seed*k:(seed+1)*k]`. The exact lists are in [`splits/visa/`](splits/visa) and every
  method reads them (`--refs-from splits/visa`).
* **Test**: all test images of the official 1cls split.
* **Metrics**: image AUROC (main) and pixel AUROC per category and as the unweighted six-category
  mean, mean ± std over seeds; AP, F1-max and AUPRO@0.3 as extras. Pixel metrics on 256×256
  maps for every method; the official outputs are re-evaluated with the same code
  (`scripts/import_official_anomalydino.py`).

## Setup and data

```bash
conda create -n fsad python=3.11 -y && conda activate fsad
# exact versions of the published runs (CUDA 13.0 build; use .../whl/cpu for a CPU-only machine)
pip install torch==2.12.1 torchvision==0.27.1 --index-url https://download.pytorch.org/whl/cu130
pip install -r requirements-lock.txt
```

`requirements-lock.txt` pins the versions behind the results; `requirements.txt` has loose
ranges for a quick install. A clean Python 3.11 install from the lock file was checked on
2026-12-02: unit tests, `scripts/verify_all_archives.py`, a CPU run of Part 1 and Part 3 on
synthetic data, the demo export and the demo app all work.

Download VisA (~1.9 GB) from [spot-diff](https://github.com/amazon-science/spot-diff), extract it
to `data/VisA` and convert it with the official 1cls split, either with our offline script

```bash
python scripts/prepare_visa.py --visa-root data/VisA --save-folder data/VisA_pytorch
```

or with the official script inside the spot-diff repository:

```bash
python utils/prepare_data.py --split-type 1cls --data-folder ./VisA --save-folder ./VisA_pytorch --split-file ./split_csv/1cls.csv
```

| category | train normal | test normal | test anomalous |
|---|---:|---:|---:|
| candle | 900 | 100 | 100 |
| capsules | 542 | 60 | 100 |
| cashew | 450 | 50 | 100 |
| chewinggum | 453 | 50 | 100 |
| fryum | 450 | 50 | 100 |
| pipe_fryum | 450 | 50 | 100 |

DINOv2 ViT-S/14 weights (~85 MB, `dinov2_vits14_pretrain.pth`, SHA-256 `b938bf1b…f29aef60cd9`) are fetched by `torch.hub`; to run offline set
`FSAD_DINOV2_HUB` to a local hub directory (or pass `--opt hub_repo=...` / `--hub-repo`). The official
AnomalyDINO code needs CUDA; neighbour search runs on the CPU (`--faiss_on_cpu`).

Machine-specific values (data folder, DINOv2 cache, device, CPU threads, Python) are never
hard-coded: copy `configs/local.env.example` to `configs/local.env` (git-ignored) or set the
`FSAD_*` environment variables; command-line options override both.

## Reproducing the experiments

```bash
bash scripts/run_all.sh data/VisA_pytorch/1cls        # everything, restartable
```

Main steps individually:

```bash
# Part 2: official AnomalyDINO, then evaluate its outputs with our metric code
bash scripts/run_official_anomalydino.sh data/VisA_pytorch/1cls
python scripts/import_official_anomalydino.py --data-root data/VisA_pytorch/1cls --save-maps

RUN="python scripts/run.py --data-root data/VisA_pytorch/1cls --refs-from splits/visa --save-maps"
$RUN --method template_diff                                                # Part 1
$RUN --method anomalydino                                                  # Part 2 re-implementation
$RUN --method anomalydino --tag A_res448_672 --opt "resolutions=[448,672]"  # Part 3
$RUN --method anomalydino --tag A_res672 --opt resolution=672              # control: 672 only

python scripts/aggregate.py --results results                              # tables and curves
python scripts/make_figures.py --methods template_diff anomalydino_official anomalydino_A_res448_672 --shots 4 --seed 0
```

The exact matrix behind the published numbers (sequential, 8 GB GPU) is
`scripts/run_supplement.sh`; `audit_supplement.py`, `analyze_supplement.py`,
`benchmark_supplement.py` (cache-disabled timing) and `package_supplement.py` produce the
audit, the paired analyses, the efficiency table and the archived evidence.

Later rounds, each pre-registered in a plan and restartable step by step:

| Round | Plan | Runner | Contents |
|---|---|---|---|
| 2 | [`docs/round2_plan.md`](docs/round2_plan.md) | `scripts/run_round2.sh` | aggregation, calibration gap, half precision, coreset, multi-layer features, ORB alignment |
| 3 | [`docs/round3_plan.md`](docs/round3_plan.md) | `scripts/run_round3.sh` | coreset random control and budget curve, six held-out categories, test-image perturbations |
| Part 1 | [archive README](experiments/visa6_template_sensitivity_2026-11-13/README.md) | `scripts/run_template_sensitivity.py` | thumbnail size and RGB/SSIM weights of the template baseline |

Examples of the switches they use:

```bash
$RUN --method anomalydino --tag A_coreset10 --opt "resolutions=[448,672]" coreset=0.1          # k-centre 10 %
$RUN --method anomalydino --tag A_random10  --opt "resolutions=[448,672]" coreset=0.1 coreset_method=random
$RUN --method anomalydino --tag A_rob_jpeg --opt "resolutions=[448,672]" --perturb jpeg       # perturbs test images only
python scripts/paired_bootstrap.py --help                                                     # paired CIs (--pair), difference of differences (--did)
```

## Demo

```bash
python demo/app.py --data-root data/VisA_pytorch/1cls [--hub-repo LOCAL_DINOV2_HUB]
```

Upload a product image (or press *Random test image of the category*); the demo shows the
image-level anomaly score, the OK/NG decision at the calibrated threshold, the heatmap and the
predicted defect region. Methods: Part 3 (default), Part 2, Part 1. References come from a
dataset category (same protocol as the experiments) or from uploaded normal images.
Representative outputs, the demo video and the submission archive (the full procedure,
including a reproduction check, is in [`docs/FINAL_4060_zh.md`](docs/FINAL_4060_zh.md)):

```bash
# 1. outputs need a finished run with saved maps
python scripts/run.py --method anomalydino --tag A_res448_672 --opt "resolutions=[448,672]" \
    --refs-from splits/visa --shots 4 --seeds 0 --save-maps --out results/repro
# 2. with demo/app.py running: scripted recording of four fixed cases (needs playwright, ffmpeg);
#    --check compares the scores on screen with the archived ones
python demo/record_demo.py --out results/demo_video/demo.mp4 --check
# 3. panels + video -> anomaly_demo.zip
python demo/export_examples.py --results results/repro/visa --shots 4 --seed 0 \
    --out results/anomaly_demo --video results/demo_video/demo.mp4 --zip results/anomaly_demo.zip
```

## Repository layout

```
fsad/                    data protocol, shared evaluation, metrics, visualisation, methods
  methods/anomalydino.py   AnomalyDINO re-implementation + Part 3 switches
  methods/template_diff.py Part 1 baseline
  methods/anomalyclip.py, autoencoder.py   optional extensions
scripts/                 experiment runners, official-code patch and import, aggregation, figures,
                         archive verification (verify_all_archives.py), reproduction check
docs/workflow/           23 task prompts, progress tracker, protocol and handoffs
splits/visa/             calibration and reference file lists used by every method
splits/visa_extra/       the same lists for the six held-out categories
report/                  CVPR report: LaTeX sources, generated tables and figures, main.pdf
demo/                    Gradio demo, demo-output export, scripted demo recording
experiments/
  visa6_userplan_2026-11-04/       round 1: main results (runs, predictions, summaries, figures, audit)
  visa6_round2_2026-11-06/         round 2: ablations, calibration analysis, timing
  visa6_round3_2026-11-13/         round 3: coreset control, twelve categories, robustness
  visa6_template_sensitivity_2026-11-13/  Part 1 design choices (Windows CPU run)
  history/main_ca0abb9_2026-11-04/ earlier implementation, kept for the record (incl. the
                                   optional autoencoder and AnomalyCLIP runs)
tests/                   AUPRO vs. brute force; calibration / reference protocol; round-3 switches; report assets rebuild exactly
TASKS_zh.md, NOTES_zh.md team task list and notes (Chinese)
```

## Project documentation

The team worked from a [23-step workflow](docs/workflow/README.md) with a
[progress tracker](docs/workflow/STATUS.md) and [evidence notes](docs/workflow/EVIDENCE.md)
(Chinese). Machine set-up and runs are described in the operations guide
[`docs/RUNBOOK_zh.md`](docs/RUNBOOK_zh.md); the final RTX 4060 reproduction and demo recording in
[`docs/FINAL_4060_zh.md`](docs/FINAL_4060_zh.md); literature notes in
[`docs/literature.md`](docs/literature.md).

## Citation

```bibtex
@misc{xu2026fsadvisa,
  title        = {Few-Shot Industrial Anomaly Detection on {VisA}: Template Differencing,
                  {AnomalyDINO}, and Multi-Resolution Fusion},
  author       = {Xu, Zhixuan and Zhou, Zichun},
  year         = {2026},
  howpublished = {AIAA 3201 course project, The Hong Kong University of Science and Technology (Guangzhou)},
  url          = {https://github.com/Mashiro-Rm202/fsad-visa-detection}
}
```

## References

Datasets and models: VisA / SPot-the-Difference (Zou et al., ECCV 2022) · DINOv2 (Oquab et al.,
TMLR 2024) · AnomalyDINO (Damm et al., WACV 2025) · AnomalyCLIP (Zhou et al., ICLR 2024).
Reading list: MVTec AD (Bergmann et al., CVPR 2019) · PaDiM (Defard et al., ICPRW 2021) ·
PatchCore (Roth et al., CVPR 2022) · DRAEM (Zavrtanik et al., ICCV 2021) · CutPaste (Li et al.,
CVPR 2021) · EfficientAD (Batzner et al., WACV 2024) · MVTec AD 2 (Heckler-Kram et al., IJCV 2026).
Code: [AnomalyDINO](https://github.com/dammsi/AnomalyDINO) (Apache-2.0; pinned and patched at
run time, not vendored), [spot-diff](https://github.com/amazon-science/spot-diff),
[AnomalyCLIP](https://github.com/zqhang/AnomalyCLIP), [DINOv2](https://github.com/facebookresearch/dinov2).

## License

Our code and documentation are released under the [MIT License](LICENSE). Third-party parts
keep their own licences: `scripts/patches/anomalydino_visa_course.patch` modifies the official
[AnomalyDINO](https://github.com/dammsi/AnomalyDINO) code (Apache-2.0), and `report/cvpr.sty`
and `report/ieeenat_fullname.bst` come unchanged from the
[CVPR author kit](https://github.com/cvpr-org/author-kit). The VisA images and the DINOv2
weights are not included in this repository; obtain them from their sources under their own terms.
