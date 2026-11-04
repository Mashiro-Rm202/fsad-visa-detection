# Few-Shot Industrial Visual Anomaly Detection

This repository follows the **Spring 2027 revised brief** in `docs/project_brief.pdf`.
The required dataset is VisA, restricted to **candle, capsules, cashew, chewinggum,
fryum and pipe_fryum**. Autoencoders and AnomalyCLIP are separate optional
comparisons. This project does not include arXiv submission.

## Contributor workflow

The [23-step Chinese workflow](docs/workflow/README.md) preserves completed tasks
and describes remaining implementation and experiments. Check the
[progress tracker](docs/workflow/STATUS.md), [evidence review](docs/workflow/EVIDENCE.md)
and [shared protocol](docs/workflow/PROTOCOL.md) before starting a task.

## Completed experiments

The [2026-11-04 six-category results](experiments/visa6_2026-11-04/README.md)
include all **306 completed configurations**, 48,960 image predictions,
per-category tables, seed statistics, independent uncached timings and five
reviewed difficult examples. See the [change notes](docs/changes_2026-11-04_zh.md)
for the protocol and implementation changes.

Official AnomalyDINO reaches **96.62 +/- 0.69% image AUROC** and
**98.22 +/- 0.03% pixel AUROC** at 8-shot. Reference-bank foreground filtering
reduces the bank by 62.22% on average and lowers measured 4-shot latency from
164.27 to 103.09 ms/image, while mean image AUROC drops by 0.6554 percentage
points. The negative accuracy result and actual demo false negative are retained.

```bash
# Verify all exported file hashes and recompute 306 image AUROCs; no GPU/data required.
python scripts/verify_published_results.py
```

## Required comparison

1. Template difference: closest reference by thumbnail distance, RGB/SSIM map.
2. Official AnomalyDINO: frozen DINOv2 ViT-S/14, shorter edge 448, agnostic
   preprocessing, eight reference rotations, PCA test foreground mask, exact
   normalized-L2 FAISS nearest neighbor search on CPU.
3. Improvement: apply the same PCA foreground mask to reference features as well
   as test features. This tests whether background patches contaminate the
   normal memory bank. Keep negative results and explain failure modes.

The foreground-bank study uses the upstream-supported `mask_ref_images` option;
it is a controlled background-suppression experiment, not a claim of a new PCA
masking algorithm. Its setting was fixed before the revised test runs.

The official experiment calls the actual upstream
`src.detection.run_anomaly_detection` from the pinned official source, unchanged.
The adapter only handles offline model loading, repeatable PCA RNG, frozen
feature caching, calibration and the shared evaluation protocol. The upstream
source hashes are checked by `scripts/audit_revised.py`.

Official source: [AnomalyDINO](https://github.com/dammsi/AnomalyDINO),
commit `b9d1c2648e3a5247437d4d953d907a8f3d994457`.
[DINOv2](https://github.com/facebookresearch/dinov2) supplies the pretrained backbone.
The optional [AnomalyCLIP](https://github.com/zqhang/AnomalyCLIP) uses released
MVTec-trained prompts for evaluation on VisA, without prompt training on VisA.

## Exact protocol

- Preserve VisA's official `split_csv/1cls.csv` train/test split and use every
  test image and its mask, including normal test images with zero masks.
- In each category reserve the **first 20 sorted normal training files** for
  calibration. They never enter any memory bank or fit a model.
- Remove these 20 files, then follow official reference sampling:
  `sorted_remaining[seed * k : (seed + 1) * k]`, for k = 1/2/4/8 and seeds 0/1/2.
  Baseline, official, local reproduction and improvement use identical references.
  Reference names and calibration names are saved in every `metrics.json`.
- OK/NG threshold is the 95th percentile of the 20 normal calibration scores.
  The pixel visualization threshold uses their 99th percentile. These are nominal
  calibration targets, not guarantees on future false-positive rates.
- Main methods use the same bicubic 448 px shorter-edge resize and crop to a
  multiple of 14. Template difference uses RGB values; DINO uses ImageNet
  normalization. Shared pixel evaluation maps/masks are 256 x 256, with bilinear
  anomaly-map and nearest-neighbor mask interpolation.
- Required metrics: image AUROC and pixel AUROC, per category and unweighted
  category mean. For every shot report mean and sample standard deviation across
  seeds 0/1/2. Raw scores are not normalized separately per test image.
- Optional pixel AP/AUPRO can be enabled with `--extra-metrics`; AUPRO uses FPR 0.30.
- Feature caches accelerate the experiment matrix. **Use the separate uncached
  benchmark for inference time and peak GPU memory**, not cached run timing.
  The uncached benchmark uses 8 CPU threads for exact FAISS search, 2 warmups
  and 10 predecoded images per category. GPU memory is the PyTorch allocator peak.

## Environment

Python >= 3.10 is required. Install a CUDA build of torch/torchvision appropriate
for the machine, then install the remaining dependencies:

```bash
conda create -n fsad python=3.11 -y
conda activate fsad
pip install -r requirements.txt
python -c "import torch; print(torch.__version__, torch.cuda.is_available())"
```

The published run used **WSL2 Debian 13.5 / Python 3.11.15 / RTX 4060 Laptop
8GB**, torch 2.12.1+cu130 and torchvision 0.27.1+cu130. The complete version
snapshot is in the experiment evidence directory. Use your own activated environment:

```bash
conda activate fsad
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
```

## Data and model setup

Expected raw and converted VisA layout (the commands below use `data/visa`):

```text
data/VisA_20220922/
data/visa/<category>/train/good/
data/visa/<category>/test/{good,anomaly}/
data/visa/<category>/ground_truth/anomaly/*_mask.png
```

For another machine, obtain [VisA](https://github.com/amazon-science/spot-diff),
extract the official archive and convert using its 1cls split:

```bash
python scripts/prepare_visa.py --visa-root data/VisA_20220922 --out data/visa
git clone https://github.com/dammsi/AnomalyDINO.git third_party/AnomalyDINO
git -C third_party/AnomalyDINO checkout b9d1c2648e3a5247437d4d953d907a8f3d994457
printf '%s\n' b9d1c2648e3a5247437d4d953d907a8f3d994457 > third_party/AnomalyDINO/SOURCE_COMMIT
```

DINOv2 uses `~/.cache/torch/hub/facebookresearch_dinov2_main` and
`~/.cache/torch/hub/checkpoints/dinov2_vits14_pretrain.pth`. The local cache is used
without querying GitHub when present. Optional AnomalyCLIP needs its repository,
`~/.cache/clip/ViT-L-14-336px.pt`, and
`checkpoints/9_12_4_multiscale_visa/epoch_15.pth` for VisA.

## Run everything

```bash
python tests/test_metrics.py
python tests/test_protocol.py
python tests/test_official_details.py
python scripts/audit_revised.py --resources . --data-only

# 216 required configurations; --required-only omits optional extensions.
# Default also runs 72 local DINO reproductions, 12 AE fits, 6 CLIP evaluations:
# 306 configurations total, all re-evaluated under the new data protocol.
python scripts/run_revised.py --data-root data/visa

python scripts/aggregate.py --results results_revised
python scripts/benchmark_revised.py --data-root data/visa
python scripts/audit_revised.py --resources .
python scripts/analyze_revised.py

# After a full audit, export portable evidence for Git and verify the export.
python scripts/export_results.py
python scripts/verify_published_results.py
```

When running only the required matrix, also pass `--required-only` to
`benchmark_revised.py` and `audit_revised.py`.

Completed compatible runs are skipped. Use `scripts/run.py --overwrite` only for
intentional re-evaluation. Logs and per-stage status are in `results_revised/`.
Each completed run contains metrics, precise scores, maps and qualitative panels.
The full-shot autoencoder's training count is explicitly saved separately from
few-shot comparisons; AE uses 256px and CLIP uses 518px as optional extensions.

One category/shot can be run independently:

```bash
python scripts/run.py --data-root data/visa \
  --method official_anomalydino --categories candle --shots 1 --seeds 0 \
  --device cuda --save-maps --save-panels 1
python scripts/run.py --data-root data/visa \
  --method official_anomalydino --tag foreground_bank \
  --opt mask_ref_images=true --device cuda --save-maps --save-panels 1
```

## Demo and outputs

```bash
python demo/app.py --data-root data/visa --device cuda
```

Open the printed local URL (default port 7860), select a category and method, and
upload a product image. The demo shows anomaly score, OK/NG, heatmap and predicted
mask. Dataset calibration follows the same fixed 20-file protocol. Custom upload
calibration is a separate leave-one-out demo mode, not the reported benchmark.

`results_revised/summary/` contains per-category tables, macro mean/std tables,
few-shot curves, paired improvement deltas and uncached efficiency results.
`results_revised/difficult_examples/` contains five measured FP/FN examples with
template/official/improved comparisons; causes must be inspected visually.
`results_revised/anomaly_demo.zip` packages runnable demo code and representative
outputs; pretrained weights and datasets are external dependencies.

Datasets, model weights and full anomaly maps are generated or downloaded locally;
the versioned experiment evidence contains their metrics and representative outputs.
