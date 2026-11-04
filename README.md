# Few-Shot Industrial Visual Anomaly Detection

AIAA 3201 (Introduction to Computer Vision, Spring 2027) — Term Project 2
(brief: [`docs/project_brief.pdf`](docs/project_brief.pdf)).

Given 1/2/4/8 defect-free reference images, decide whether a test image is anomalous
(image level) and localise the defect (pixel level) on six VisA categories. The
required comparison is **template difference** (Part 1) vs. **official AnomalyDINO**
(Part 2) vs. **our improved AnomalyDINO** (Part 3), all with the same references,
calibration images, resolution and evaluation code. AnomalyCLIP and the autoencoder
are optional extensions.

> GPU 补跑与结果说明：[504 个配置、配对消融、失败分析及独立测速](experiments/visa6_userplan_2026-11-04/README.md)。
> 本次直接使用用户分支 `aa9b546`；正式课程报告和交互录屏仍单独准备。
> 早期独立实现（`ca0abb9`）的结果和 23 步工作流程文档已移到 [历史目录](experiments/history/main_ca0abb9_2026-11-04/README.md)，仅作存档。

## Repository layout

```
fsad/
  data.py               VisA (1cls) loader; calibration split + official reference rule; split files
  protocol.py           shared evaluation: thresholds, metrics, metrics.json / scores / maps / panels
  metrics.py            image AUROC/AP/F1, pixel AUROC/AP, AUPRO (FPR <= 0.3), operating point
  viz.py                heatmap overlays, morphological region masks, 4-panel figures
  utils.py              device selection, timing, peak-memory tracking
  methods/
    template_diff.py    Part 1   closest-template difference (ECC / ORB alignment, |dRGB| + SSIM, morphology)
    anomalydino.py      Part 2/3 AnomalyDINO re-implementation (matches the official code) + Part 3 switches
    anomalyclip.py      optional zero-shot AnomalyCLIP wrapper (official code + MVTec-trained prompts)
    autoencoder.py      optional convolutional autoencoder
scripts/
  run_all.sh            every experiment in order (official, baseline, ours, Part 3 candidates, tables, figures)
  prepare_visa.py       offline equivalent of spot-diff's prepare_data.py --split-type 1cls
  run_official_anomalydino.sh   required reproduction with the official code (pinned + patched)
  patches/anomalydino_visa_course.patch  six categories, calibration exclusion, reference lists
  import_official_anomalydino.py  evaluate the official outputs with our metric code
  make_splits.py        write calibration / reference lists from the rule (to check the official ones)
  run.py                run one of our methods over categories x shots x seeds
  aggregate.py          per-category + six-category-mean tables (mean ± std over seeds), curves, efficiency,
                        reproduction table, paired differences of every variant to official AnomalyDINO
  failure_cases.py      FP / FN panels and a CSV for picking and explaining difficult examples
  make_figures.py       difficult examples: input / mask / every method's heatmap, full image + zoom
  make_synthetic.py     tiny synthetic dataset for smoke tests (no download)
  setup_anomalyclip.sh, run_official_anomalyclip.py   optional AnomalyCLIP
splits/visa/            calibration + reference file names written by the official run (commit them)
demo/app.py             Gradio demo: image -> score, OK/NG, heatmap
demo/export_examples.py representative demo outputs (+ video) -> anomaly_demo.zip
configs/categories.yaml course_subset = the six VisA categories
tests/                  AUPRO vs. brute force; calibration / reference protocol
```

## Setup

```bash
conda create -n fsad python=3.11 -y && conda activate fsad
# install the CUDA build of torch + torchvision from https://pytorch.org first (RTX 4060)
pip install -r requirements.txt          # includes faiss-cpu / tifffile / tqdm for the official AnomalyDINO code
```

DINOv2 ViT-S/14 is fetched by `torch.hub` on first use (~85 MB). The official
AnomalyDINO code needs a CUDA GPU; `--faiss_on_cpu` only moves the neighbour search to the CPU.

## Data: VisA, six categories

Download the VisA archive (~1.9 GB, no form) from
[spot-diff](https://github.com/amazon-science/spot-diff) and extract it to `data/VisA`.
Keep the official **1cls** split. Either run the official preparation inside the spot-diff repo

```bash
python utils/prepare_data.py --split-type 1cls --data-folder ./VisA --save-folder ./VisA_pytorch --split-file ./split_csv/1cls.csv
```

or the equivalent offline script here:

```bash
python scripts/prepare_visa.py --visa-root data/VisA --save-folder data/VisA_pytorch
```

Both give `data/VisA_pytorch/1cls/<category>/{train/good, test/good, test/bad, ground_truth/bad}`.

| category | train normal | test normal | test anomalous |
|---|---|---|---|
| candle | 900 | 100 | 100 |
| capsules | 542 | 60 | 100 |
| cashew | 450 | 50 | 100 |
| chewinggum | 453 | 50 | 100 |
| fryum | 450 | 50 | 100 |
| pipe_fryum | 450 | 50 | 100 |

## Evaluation protocol (brief, Sections 5–6)

* **Calibration**: per category, the first 20 files of `train/good` in sorted order.
  They set the OK/NG threshold (95th percentile of their image scores) and never enter
  a memory bank or fit a model.
* **References**: the rule of the official AnomalyDINO code applied after removing the
  calibration files, `pool[seed*k:(seed+1)*k]` for k ∈ {1, 2, 4, 8} and seeds {0, 1, 2}.
  The patched official run writes the exact file names to `splits/visa/`;
  `scripts/run.py --refs-from splits/visa` reuses them for the baseline and the improvement.
* **Test**: every test image of the 1cls split (normal and defective).
* **Metrics**: image AUROC (main) and pixel AUROC over all test images (normal images
  have all-zero masks), per category and as the unweighted mean of the six categories,
  mean ± std over the three seeds. AP, F1-max and AUPRO@0.3 are reported as extras.
  Image scores are never rescaled per image. Maps and masks are resized to 256×256 for
  our metric code (`--eval-size 0` = original size).
* **Efficiency**: per-image inference time including feature extraction, fit time,
  peak CUDA memory, memory-bank size, input resolution.

The official AnomalyDINO numbers are produced twice: by the official evaluation (for
the reproduction table) and, from the same saved maps, by our metric code (for the
fair comparison table). On a test run the two agree exactly when `--eval-size 0` is used.

## Usage

Everything below in one command (restartable; existing runs are skipped):

```bash
bash scripts/run_all.sh data/VisA_pytorch/1cls
```

Step by step:

```bash
# 0. Smoke test without any download
python scripts/make_synthetic.py --out data/synthetic
python scripts/run.py --data-root data/synthetic --dataset custom --categories all \
    --method template_diff --shots 1 4 --seeds 0 --out results_smoke
python tests/test_metrics.py && python tests/test_data.py

# 1. Part 2 (required reproduction): official AnomalyDINO, six categories, 1/2/4/8 shots x 3 seeds
bash scripts/run_official_anomalydino.sh data/VisA_pytorch/1cls
python scripts/import_official_anomalydino.py --data-root data/VisA_pytorch/1cls --save-maps
python scripts/make_splits.py --data-root data/VisA_pytorch/1cls --out splits/visa_rule
diff -r splits/visa splits/visa_rule          # must print nothing

# 2. Part 1 (required baseline) on the same references
python scripts/run.py --data-root data/VisA_pytorch/1cls --method template_diff \
    --refs-from splits/visa --save-maps --save-panels 2

# 3. Our AnomalyDINO (unchanged = official) and Part 3 variants, same references
python scripts/run.py --data-root data/VisA_pytorch/1cls --method anomalydino \
    --refs-from splits/visa --save-maps --save-panels 2
python scripts/run.py ... --method anomalydino --tag A_res448_672 --opt "resolutions=[448,672]"
python scripts/run.py ... --method anomalydino --tag B_refpca --opt mask_source=reference

# Optional: AnomalyCLIP (zero-shot, MVTec-trained prompts), autoencoder
bash scripts/setup_anomalyclip.sh
python scripts/run.py --data-root data/VisA_pytorch/1cls --method anomalyclip --save-maps
python scripts/run.py --data-root data/VisA_pytorch/1cls --method autoencoder --shots 8 --seeds 0

# Tables, curves, difficult examples, demo
python scripts/aggregate.py --results results
python scripts/failure_cases.py --runs results/visa/anomalydino/*/shot4_seed0 --top 3
python scripts/make_figures.py --methods template_diff anomalydino_official anomalydino_B_refpca --shots 4 --seed 0
python demo/app.py --data-root data/VisA_pytorch/1cls
python demo/export_examples.py --method anomalydino --shots 4 --video demo.mp4 --zip anomaly_demo.zip
```

Main outputs in `results/summary/`: `main_image_auroc.md`, `main_pixel_auroc.md` (per category +
six-category mean, mean ± std over seeds), `reproduction.md`, `delta_vs_anomalydino_official.md`
(paired differences on identical references), `efficiency.md`, `fewshot_*.png`.

`--categories` accepts names, a preset from `configs/categories.yaml` (default
`course_subset`) or `all`. Method options are passed as `--opt key=value`
(YAML-parsed). Existing runs are skipped unless `--overwrite` is given. Each run
directory holds `metrics.json` (metrics, thresholds, references, calibration files,
timings), `references.txt`, `scores.csv` and optionally `maps.npz` / `panels/`.

## Methods and default settings

| Method | Key settings |
|---|---|
| Template difference | shorter edge 448 (as AnomalyDINO), ECC affine alignment to the closest reference (32×32 thumbnail L2), 0.5·\|ΔRGB\| + 0.5·(1−SSIM), grey opening 3 px, Gaussian σ = 4 px @1024; regions: threshold + opening/closing + small-component removal |
| AnomalyDINO (official) | official code at `b9d1c26` + patch: `dinov2_vits14`, resolution 448, `agnostic` preprocessing, `--eval_segm --faiss_on_cpu` |
| AnomalyDINO (ours) | same settings: 8 rotations of the references (reflect border), PCA background masking of test patches (VisA: all categories), 1-NN cosine distance, score = mean of the top 1% patches, σ = 4 |
| AnomalyCLIP (optional) | official ViT-L/14@336px, 518 px, layers 6/12/18/24, DPAM 20, prompts trained on MVTec AD (`9_12_4_multiscale_visa`) |

Our AnomalyDINO re-implementation was checked against the patched official code on a
synthetic VisA-layout dataset with an identical (random-weight) backbone: image and
pixel AUROC agree exactly for every shot / seed, with masking and rotation on or off.

### Part 3 candidates (switches of `--method anomalydino`, all off by default)

Only one direction goes into the report; the other is kept as a negative/ablation result.
Settings are fixed in advance (no tuning on test labels); every variant uses the official references.

| Direction | Switch (`--opt`) | Idea |
|---|---|---|
| A multi-scale | `layers=[8,11]` | concatenate normalised tokens of an intermediate and the last block (finer, less semantic features) |
| A multi-scale | `resolutions=[448,672]` (`ms_fuse=mean\|max`) | one memory bank per resolution, fuse the upsampled distance maps: smaller defects cover more patches at 672 |
| B background | `mask_source=reference` (`mask_threshold=otsu`) | fit the foreground PCA once on the references instead of on every image, so a defect or background change cannot flip the mask of one test image |
| B background | `mask_ref_images=true` | drop background patches from the memory bank too |
| B background | `mask_min_fg=0.1` | treat a mask that keeps < 10% of the patches as a masking failure and do not mask |
| (ablation) | `masking=false` | how much the PCA masking contributes on VisA |

## Status

- [x] VisA protocol: calibration split, official reference rule, split files, shared evaluation
- [x] Official AnomalyDINO pinned + patched; import into our metric code (smoke-tested on CPU)
- [x] Template difference, AnomalyDINO, demo — smoke-tested on synthetic data
- [x] Part 3 candidates A and B, reproduction / paired-difference tables, figure and demo export scripts
- [x] Real VisA corrective core matrix on the RTX 4060: 432 new configurations + 72 official-output re-evaluations; audited, with the user's A/B and ECC implementation
- [x] Part 3 direction: A (448+672 fusion), pre-registered; +0.71 image / +0.37 pixel AUROC vs. 448 (58/72 pairs better), 3.3x latency
- [ ] Demo video, report (see `TASKS_zh.md` for the remaining steps and next directions)

## References

MVTec AD (Bergmann et al., CVPR 2019) · PaDiM (Defard et al., ICPRW 2021) ·
PatchCore (Roth et al., CVPR 2022) · DRAEM (Zavrtanik et al., ICCV 2021) ·
CutPaste (Li et al., CVPR 2021) · DINOv2 (Oquab et al., TMLR 2024) ·
AnomalyCLIP (Zhou et al., ICLR 2024) · AnomalyDINO (Damm et al., WACV 2025) ·
EfficientAD (Batzner et al., WACV 2024) · MVTec AD 2 (Heckler-Kram et al., IJCV 2026) ·
VisA / SPot-the-Difference (Zou et al., ECCV 2022) · Segment Anything (Kirillov et al., ICCV 2023).
Code: [AnomalyDINO](https://github.com/dammsi/AnomalyDINO) (Apache-2.0, patched copy under
`third_party/`), [spot-diff](https://github.com/amazon-science/spot-diff),
[AnomalyCLIP](https://github.com/zqhang/AnomalyCLIP), [DINOv2](https://github.com/facebookresearch/dinov2).
