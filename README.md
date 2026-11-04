# Few-Shot Industrial Visual Anomaly Detection

AIAA 3201 (Introduction to Computer Vision, Fall 2026) — Term Project 2.

Given only a handful of defect-free reference images, decide whether a test image
is anomalous (image level) and localise the defect (pixel level). Every method runs
through one shared protocol so that classical baselines, AnomalyDINO and AnomalyCLIP
are compared with identical data splits, resolution, thresholds and metric code.

> Report: *arXiv link TBD* · Demo video: *TBD*

## Repository layout

```
fsad/
  data.py               MVTec-layout loader, k-shot reference / validation sampling
  metrics.py            image AUROC/AP/F1, pixel AUROC/AP, AUPRO (FPR <= 0.3), operating point
  viz.py                heatmap overlays, thresholded masks, 4-panel figures
  utils.py              device selection, timing, peak-memory tracking
  methods/
    template_diff.py    Part 1a  registration (ECC / ORB+RANSAC) + colour/SSIM difference
    autoencoder.py      Part 1b  convolutional autoencoder (L1 + SSIM reconstruction error)
    anomalydino.py      Part 2a  AnomalyDINO re-implementation (DINOv2 patch kNN)
    anomalyclip.py      Part 2b  wrapper around the official AnomalyCLIP code (zero-shot)
scripts/
  run.py                run a method over categories x shots x seeds
  aggregate.py          tables (mean ± std over seeds) + few-shot curves + efficiency
  failure_cases.py      export FP / FN panels and a CSV for cause labelling
  make_synthetic.py     tiny synthetic dataset for smoke tests (no download)
  prepare_visa.py       convert VisA to the MVTec layout (official 1cls split)
  setup_anomalyclip.sh  clone official AnomalyCLIP
  run_official_anomalydino.sh  run the official AnomalyDINO code for the reproduction table
  run_official_anomalyclip.py  run the official AnomalyCLIP test.py (CPU/MPS-compatible patches)
demo/app.py             Gradio demo: image -> score, OK/NG, heatmap
configs/categories.yaml category presets (course subset, MVTec, VisA)
tests/test_metrics.py   AUPRO checked against a brute-force implementation
```

## Setup

```bash
conda create -n fsad python=3.11 -y && conda activate fsad
# RTX 4060 laptop: install the CUDA build of torch from https://pytorch.org first
pip install -r requirements.txt
```

Apple Silicon works through MPS (`--device mps`, picked automatically). DINOv2 weights
are fetched by `torch.hub` on first use (~85 MB for ViT-S/14).

## Data

| Dataset | Use | Layout |
|---|---|---|
| [MVTec AD](https://www.mvtec.com/company/research/datasets/mvtec-ad) | mandatory, course subset (≥5 objects + ≥5 textures) | already MVTec layout → `data/mvtec_anomaly_detection` |
| [VisA](https://github.com/amazon-science/spot-diff) | cross-dataset test | `python scripts/prepare_visa.py --visa-root data/VisA_20220922 --out data/visa` |
| Wild inspection set | mandatory, self-captured | see below → `data/wild` |

Wild set (one everyday object, controlled + shifted conditions, ≥3 artificial defect
types). Use the same layout, one category per capture condition, e.g.

```
data/wild/mug_controlled/train/good/*.jpg
data/wild/mug_controlled/test/good/*.jpg
data/wild/mug_controlled/test/{scratch,sticker,chip}/*.jpg
data/wild/mug_controlled/ground_truth/{scratch,sticker,chip}/<stem>_mask.png
data/wild/mug_shifted/...        (different lighting / viewpoint / background)
```

Run with `--dataset custom`. Masks can be drawn with any labelling tool (e.g. CVAT, LabelMe → PNG).

## Evaluation protocol

* **References**: `k ∈ {1, 2, 4, 8}` images drawn from `train/good` with seeds `{0, 1, 2}`.
* **Thresholds**: chosen only on `n_val = 10` *other* normal training images
  (image threshold at 5% FPR, pixel threshold at 1% FPR). Test labels are never used.
* **Metrics**: image AUROC / AP / F1-max; pixel AUROC / AP; AUPRO integrated to FPR 0.3
  with 8-connected regions; test FPR / FNR at the selected operating point.
  Maps and masks are resized to 256×256 by default (`--eval-size 0` = original size).
* **Efficiency**: feature-extraction and scoring time per image, fit time, peak
  accelerator memory (CUDA allocator peak; sampled on MPS), memory-bank size.
  Features of an image are cached across shots/seeds within a category, so
  `extract_ms` is measured on cache misses only.

## Usage

```bash
# 0. Smoke test without any download
python scripts/make_synthetic.py --out data/synthetic
python scripts/run.py --data-root data/synthetic --dataset custom --categories all \
    --method anomalydino --shots 1 4 --seeds 0 --n-val 5 --out results_smoke

# Part 1: classical baselines
python scripts/run.py --data-root data/mvtec_anomaly_detection --method template_diff \
    --shots 1 2 4 8 --opt align=ecc motion=affine
python scripts/run.py --data-root data/mvtec_anomaly_detection --method autoencoder \
    --shots -1 8 --seeds 0 --opt steps=2000     # -1 = all normal training images

# Part 2: AnomalyDINO (few-shot) and AnomalyCLIP (zero-shot)
python scripts/run.py --data-root data/mvtec_anomaly_detection --method anomalydino \
    --shots 1 2 4 8 --seeds 0 1 2 --save-maps --save-panels 2
bash scripts/setup_anomalyclip.sh      # + pip install torchvision ftfy regex thop tabulate scikit-image
python scripts/run.py --data-root data/mvtec_anomaly_detection --method anomalyclip   # VisA-trained prompts
bash scripts/run_official_anomalydino.sh data/mvtec_anomaly_detection   # official numbers
python scripts/run_official_anomalyclip.py --data-root data/mvtec_anomaly_detection --categories bottle screw

# Part 3 hooks (examples): ablate one factor at a time, give each run a --tag
python scripts/run.py ... --method anomalydino --opt masking=false --tag nomask
python scripts/run.py ... --method anomalydino --opt "layers=[8,11]" --tag layers_8_11
python scripts/run.py ... --method anomalydino --opt resolution=672 --tag res672

# Cross-dataset
python scripts/run.py --data-root data/visa --dataset visa --categories visa_all --method anomalydino

# Tables, curves, failure cases, demo
python scripts/aggregate.py --results results
python scripts/failure_cases.py --runs results/mvtec/anomalydino/*/shot4_seed0 --top 3
python demo/app.py --data-root data/mvtec_anomaly_detection --dataset mvtec
```

`--categories` accepts names, a preset from `configs/categories.yaml`
(default `course_subset`) or `all`. Method options are passed as `--opt key=value`
(YAML-parsed). Existing runs are skipped unless `--overwrite` is given.

## Methods and default settings

| Method | Key settings |
|---|---|
| Template difference | 256 px, ECC affine alignment to the 3 nearest templates (thumbnail L2), 0.5·\|ΔRGB\| + 0.5·(1−SSIM), pixel-wise min over templates, Gaussian σ = 4 px @1024 |
| Autoencoder | 256 px, 5-level conv AE (latent 128×8×8), L1 + SSIM loss, 2000 steps, shift/brightness augmentation |
| AnomalyDINO | DINOv2 ViT-S/14, shorter edge 448, `agnostic` preprocessing (8 rotations of references; PCA background masking for capsule, hazelnut, pill, screw, toothbrush), 1-NN cosine distance, score = mean of top 1% patches, σ = 4 |
| AnomalyCLIP | official ViT-L/14@336px, 518 px, layers 6/12/18/24, DPAM 20, VisA-trained prompts for MVTec |

## Status

- [x] Shared protocol, metrics (AUPRO verified by `tests/test_metrics.py`), visualisation
- [x] Template difference, autoencoder, AnomalyDINO — smoke-tested on synthetic data (Apple M4 / MPS)
- [x] AnomalyCLIP wrapper — matches the official `test.py` on MVTec bottle / screw
      (image AUROC identical; AUPRO differs by < 1.5 pts because of 256 vs 518 px evaluation)
- [ ] MVTec AD course subset, official AnomalyDINO reproduction, VisA, wild set
- [ ] Part 3 direction(s), ablations, failure-case taxonomy, demo video, report

## References

MVTec AD (Bergmann et al., CVPR 2019) · PaDiM (Defard et al., ICPRW 2021) ·
PatchCore (Roth et al., CVPR 2022) · DRAEM (Zavrtanik et al., ICCV 2021) ·
CutPaste (Li et al., CVPR 2021) · DINOv2 (Oquab et al., TMLR 2024) ·
AnomalyCLIP (Zhou et al., ICLR 2024) · AnomalyDINO (Damm et al., WACV 2025) ·
EfficientAD (Batzner et al., WACV 2024) · MVTec AD 2 (Heckler-Kram et al., IJCV 2026) ·
VisA (Zou et al., ECCV 2022) · Segment Anything (Kirillov et al., ICCV 2023).
Official code: [AnomalyDINO](https://github.com/dammsi/AnomalyDINO),
[AnomalyCLIP](https://github.com/zqhang/AnomalyCLIP), [DINOv2](https://github.com/facebookresearch/dinov2).
