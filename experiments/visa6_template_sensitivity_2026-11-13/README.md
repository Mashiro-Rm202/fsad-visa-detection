# Part 1 template-baseline sensitivity experiment

Status: complete. This is an exploratory sensitivity analysis, not a replacement
for the pre-existing Part 1 baseline.

## Question

Do the template choice and difference-map results change materially when we vary
(1) the grayscale thumbnail size used for fast nearest-reference selection and
(2) the relative weight of RGB absolute difference and SSIM difference?

## Fixed protocol

- Six required VisA categories; 4-shot, seed 0; identical official-rule reference
  filenames across every variant within a category.
- First 20 sorted normal training images are calibration only and excluded from
  reference selection. Each variant obtains its own 95th-percentile image-score
  threshold from those same calibration images.
- ECC affine alignment, 448-pixel short-edge input, 256x256 evaluation maps,
  grayscale opening size 3, Gaussian smoothing, and all test images/masks remain
  fixed. Gradient weight is zero.
- Thumbnail comparison: 16, 32, and 64 pixels, with RGB/SSIM weights fixed at
  0.5/0.5.
- Difference-weight comparison: (1/0), (0.75/0.25), (0.5/0.5), (0.25/0.75),
  and (0/1), with thumbnail size fixed at 32. The duplicated 32 and 0.5/0.5
  condition is run once, for seven unique variants total.
- Report image AUROC/AP, pixel AUROC/AP, AUPRO@0.30, calibrated test FPR/FNR,
  and inference time. Keep all variants; do not select a new baseline from test
  labels. This single-seed study is descriptive and does not establish a
  generally optimal setting.

## Reproduction

Run from the repository root with the project interpreter and local prepared
VisA path. Raw outputs must be outside the repository because the shared runner
stores absolute image paths in its raw score files. Run the analysis after the
experiment driver to regenerate the paired bootstrap table:

```powershell
.\.venv\Scripts\python.exe scripts/run_template_sensitivity.py `
  --data-root D:\path\to\VisA_pytorch\1cls `
  --raw-out D:\path\outside\repo\visa-template-sensitivity-raw
.\.venv\Scripts\python.exe experiments/visa6_template_sensitivity_2026-11-13/analyze.py
```

The sanitized records in this directory retain image basenames, reference and
calibration filenames, metrics, and configuration. No dataset images or local
absolute paths are committed.

## Results

All 42 category/variant runs completed: 7 unique settings × 6 categories,
4-shot/seed 0, 6,720 test predictions. Means below are unweighted across the
six categories. AUROC differences use a paired bootstrap over test images,
stratified by label (2,000 rounds; the same sampled images for both settings).

| Setting | Image AUROC | Δ vs 32px/equal (pp) | Pixel AUROC | AUPRO@0.30 |
| --- | ---: | ---: | ---: | ---: |
| Thumbnail 16px, RGB/SSIM 0.5/0.5 | 61.55% | -0.38 [-1.44, +0.67] | 63.98% | 46.21% |
| **Thumbnail 32px, RGB/SSIM 0.5/0.5 (baseline)** | **61.93%** | — | **64.02%** | **45.95%** |
| Thumbnail 64px, RGB/SSIM 0.5/0.5 | 61.63% | -0.30 [-0.74, +0.16] | 63.98% | 46.04% |
| RGB/SSIM 1.0/0.0 | 63.87% | +1.94 [+0.29, +3.69] | 79.89% | 52.26% |
| RGB/SSIM 0.75/0.25 | 61.95% | +0.02 [-0.91, +0.94] | 67.39% | 47.82% |
| RGB/SSIM 0.25/0.75 | 63.01% | +1.09 [-0.05, +2.31] | 62.13% | 44.24% |
| RGB/SSIM 0.0/1.0 | 61.76% | -0.17 [-3.31, +2.94] | 60.46% | 42.54% |

![Paired image-AUROC sensitivity comparisons](sensitivity_image_auroc.png)

The thumbnail-size comparisons are close on this split; both paired 95% CIs
include zero. The equal RGB/SSIM setting is not a demonstrated optimum. RGB-only
has a higher point estimate here, but its interval and p-value are unadjusted
across six exploratory comparisons, only seed 0 was tested, and category-level
effects vary. Treat this as a hypothesis for a later multi-seed check, not a
reason to replace the established baseline. The experiment does not establish
that either choice is generally optimal.

The runner executed on CPU under Windows 11, Python 3.11.18, NumPy 1.26.4 and
OpenCV 4.11.0. Timing is noisy and machine-specific; do not compare it directly
with the Linux RTX 4060 efficiency table. Full per-category scores, paired
bootstrap intervals, calibration scores, references and per-image predictions
are in the adjacent CSV/JSONL files. No local absolute paths or image pixels are
included in the committed archive.
