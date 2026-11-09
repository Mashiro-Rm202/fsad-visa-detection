# Few-Shot Industrial Visual Anomaly Detection on VisA

AIAA 3201 (Introduction to Computer Vision, Spring 2027) — Term Project 2
(brief: [`docs/project_brief.pdf`](docs/project_brief.pdf)).

Given 1, 2, 4 or 8 defect-free reference images, decide whether a test image is anomalous
(image level) and localise the defect (pixel level) on six VisA categories
(candle, capsules, cashew, chewinggum, fryum, pipe_fryum). We compare

* **Part 1** — a classical baseline: closest-template difference with ECC alignment;
* **Part 2** — the official [AnomalyDINO](https://github.com/dammsi/AnomalyDINO) (DINOv2 ViT-S/14, 448 px);
* **Part 3** — our improvement: AnomalyDINO with **448 + 672 px multi-resolution fusion**,

with identical references, calibration images and evaluation code. Parts 1 and 2
use 448 px; Part 3 adds a 672 px branch and is compared with a 672-only control.

> Report: *TBD* · Demo video: *TBD* · Full experiment record:
> [`experiments/visa6_userplan_2026-11-04/`](experiments/visa6_userplan_2026-11-04/README.md)

For contributors, start with the [23-step workflow](docs/workflow/README.md), then check
the [current progress](docs/workflow/STATUS.md) and [evidence boundaries](docs/workflow/EVIDENCE.md).
The workflow keeps completed work visible and labels extensions that still need experiments.

## Results

504 audited configurations (6 categories × k ∈ {1, 2, 4, 8} × seeds {0, 1, 2} per method).
Image AUROC (%), unweighted mean over the six categories, mean ± std over seeds:

| Method | 1-shot | 2-shot | 4-shot | 8-shot | ms / image | CUDA peak |
|---|---:|---:|---:|---:|---:|---:|
| Part 1: template difference (ECC) | 58.9 ± 2.6 | 63.7 ± 4.6 | 66.2 ± 3.9 | 65.0 ± 3.1 | 156 (CPU) | – |
| Part 2: official AnomalyDINO (448) | 94.6 ± 1.0 | 95.3 ± 0.6 | 96.1 ± 0.5 | 96.6 ± 0.7 | 64 | 456 MB |
| **Part 3: 448 + 672 fusion** | **95.5 ± 0.6** | **96.1 ± 0.4** | **96.7 ± 0.3** | **97.2 ± 0.6** | 212 | 1196 MB |

Pixel AUROC (normal test images included with all-zero masks), same layout:

| Method | 1-shot | 2-shot | 4-shot | 8-shot |
|---|---:|---:|---:|---:|
| Part 1: template difference (ECC) | 64.4 ± 0.6 | 64.1 ± 0.3 | 63.8 ± 0.3 | 63.5 ± 0.3 |
| Part 2: official AnomalyDINO (448) | 97.8 ± 0.1 | 97.9 ± 0.1 | 98.1 ± 0.0 | 98.2 ± 0.0 |
| **Part 3: 448 + 672 fusion** | **98.2 ± 0.1** | **98.3 ± 0.1** | **98.5 ± 0.1** | **98.6 ± 0.0** |

* **Part 3 vs. official** (72 pairs with identical references): image AUROC +0.71, pixel AUROC
  +0.37, AUPRO +1.23 points; image AUROC improves in 58 of 72 pairs and in every category on
  average. A paired bootstrap over test images gives +0.71 [95 % CI +0.41, +1.04] overall and a
  positive lower bound at every shot ([paired_bootstrap.md](experiments/visa6_userplan_2026-11-04/summary/paired_bootstrap.md)). Against a single-scale 672 px control it still gains +0.43, so the fusion matters,
  not only the higher resolution. The direction was fixed before these runs; no setting was
  tuned on test labels.
* **Cost**: 3.3× the latency and 2.6× the GPU memory of the official model
  (cache-disabled benchmark, RTX 4060 Laptop, 4-shot, feature extraction included,
  disk decoding excluded).
* **Negative results kept**: a reference-fitted PCA foreground mask (direction B) changes image
  AUROC by −0.06; Part 3 still misclassifies all five fixed difficult examples.
  The 672-only control corrects one of their false positives.
* **Reproduction**: our re-implementation gives exactly the image AUROC of the official code on
  all 72 configurations.
* **Calibration**: the OK/NG threshold (95th percentile of 20 calibration normals) gives a mean
  test false-positive rate of 13–16 % instead of 5 % (pipe_fryum ≈ 31 %).

Per-category tables: [image](experiments/visa6_userplan_2026-11-04/summary/main_image_auroc.md),
[pixel](experiments/visa6_userplan_2026-11-04/summary/main_pixel_auroc.md),
[all metrics](experiments/visa6_userplan_2026-11-04/summary/overall.md),
[paired comparisons](experiments/visa6_userplan_2026-11-04/summary/controlled_comparisons.csv),
[efficiency](experiments/visa6_userplan_2026-11-04/summary/efficiency.md).

The 448 timing above comes from the matching local re-implementation. The 72 upstream
outputs were reused and re-evaluated with the shared metrics; upstream inference was
not repeated for this supplement.

Verify the published hashes, scores and reference lists without a GPU:

```bash
python scripts/verify_published_results.py
```

![Few-shot curves of Part 2, Part 3 and the 672 px control](experiments/visa6_userplan_2026-11-04/summary/part3_focused.png)

Five difficult examples (input, ground truth, heatmaps of every method, full image + zoom):
[`difficult_examples.png`](experiments/visa6_userplan_2026-11-04/figures/difficult_examples.png),
explanations in [`difficult_examples.csv`](experiments/visa6_userplan_2026-11-04/figures/difficult_examples.csv).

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

## Evaluation protocol (brief, Sections 5–6)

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
# install the CUDA build of torch + torchvision from https://pytorch.org first
pip install -r requirements.txt
```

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

DINOv2 ViT-S/14 weights (~85 MB) are fetched by `torch.hub`; to run offline set
`FSAD_DINOV2_HUB` to a local hub directory (or pass `--opt hub_repo=...` / `--hub-repo`). The official
AnomalyDINO code needs CUDA; neighbour search runs on the CPU (`--faiss_on_cpu`).

Follow-up experiments on the weak points (score aggregation, calibration gap, cheaper Part 3,
coreset, multi-layer features, template alignment) are planned in
[`docs/round2_plan.md`](docs/round2_plan.md) and run by `scripts/run_round2.sh`.
**Before running anything on a machine, read the operations guide
[`docs/RUNBOOK_zh.md`](docs/RUNBOOK_zh.md)** (Chinese; machine settings, the original vs. a new
machine, smoke test, checks, what to commit).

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

## Demo

```bash
python demo/app.py --data-root data/VisA_pytorch/1cls [--hub-repo LOCAL_DINOV2_HUB]
```

Upload a product image (or press *Random test image of the category*); the demo shows the
image-level anomaly score, the OK/NG decision at the calibrated threshold, the heatmap and the
predicted defect region. Methods: Part 3 (default), Part 2, Part 1. References come from a
dataset category (same protocol as the experiments) or from uploaded normal images.
Representative outputs and the submission archive:

```bash
python demo/export_examples.py --shots 4 --video demo.mp4 --zip anomaly_demo.zip
```

## Repository layout

```
fsad/                    data protocol, shared evaluation, metrics, visualisation, methods
  methods/anomalydino.py   AnomalyDINO re-implementation + Part 3 switches
  methods/template_diff.py Part 1 baseline
  methods/anomalyclip.py, autoencoder.py   optional extensions
scripts/                 experiment runners, official-code patch and import, aggregation, figures
docs/workflow/           23 task prompts, progress tracker, protocol and handoffs
splits/visa/             calibration and reference file lists used by every method
demo/                    Gradio demo and demo-output export
experiments/
  visa6_userplan_2026-11-04/       current results (runs, predictions, summaries, figures, audit)
  history/main_ca0abb9_2026-11-04/ earlier implementation, kept for the record (incl. the
                                   optional autoencoder and AnomalyCLIP runs)
tests/                   AUPRO vs. brute force; calibration / reference protocol
TASKS_zh.md, NOTES_zh.md team task list and notes (Chinese)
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
