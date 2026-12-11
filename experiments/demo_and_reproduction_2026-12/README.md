# RTX 4060 clean-environment reproduction and demo

- Run date: 2026-12-02
- Source commit: `43c606573758d94d1820c7d793c1c09beffd16c1`
- Hardware: NVIDIA GeForce RTX 4060 Laptop GPU, 610.74 (GPU name, driver version)
- Environment: Debian WSL2, new `fsad-clean` Conda environment, Python 3.11.15,
  PyTorch 2.12.1+cu130, torchvision 0.27.1+cu130, `requirements-lock.txt`.
- WSL system dependencies added for OpenCV and headless Chromium: `libgl1`,
  `libnss3`, `libgbm1`, and `libasound2t64`. OpenMP, MKL and OpenBLAS were limited
  to two threads, matching the prior run setup.
- Four unpinned packages were aligned with the prior WSL environment: joblib
  1.5.3, narwhals 2.24.0, threadpoolctl 3.6.0, and pytest 8.4.2.
- Checks: 9 unit tests, the Chromium smoke test, and 4 offline result archives passed.
  The archive checks used an LF checkout of the same commit to avoid Windows newline
  conversion. A local wrapper cached repeated path and split lookups after the stock
  audit process crashed. It used the same checks and metrics. See the [audit output](archive_verification.json)
  and [run guide](../../docs/FINAL_4060_zh.md).

## Reproduction

The runs use the same VisA course categories, reference and calibration splits,
4 shots and seed 0. The [comparison log](reproduction_check.txt) lists every run.
AUROC differences are in percentage points. The image AUROC tolerance is 0.1 points.
The comparison used the original script with repeated filename parsing cached.

| Method | Runs | Max abs. image AUROC difference | Max abs. pixel AUROC difference | Max abs. threshold difference | Max abs. score difference | Changed OK/NG |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `anomalydino` | 6 | 0.000 | 0.000 | 0.00e+00 | 0.00e+00 | 0/960 |
| `anomalydino_A_res448_672` | 6 | 0.000 | 0.000 | 0.00e+00 | 0.00e+00 | 0/960 |
| `template_diff` | 6 | 0.000 | 0.000 | 0.00e+00 | 0.00e+00 | 0/960 |

The [18 run records](evidence/runs.jsonl) include the full metric values, model
settings, timings, reference and calibration image IDs, and 360 calibration scores.
The [2,880 image predictions](evidence/predictions.csv) use dataset-relative IDs.
Each test label, score and OK/NG decision was matched exactly to the round‑1
archive. The [execution log](evidence/reproduction_execution.log) records the
method start times and per-category results.

## Demo

Playwright recorded the live Gradio app. All four shown scores and thresholds
match the archived values within 0.001. The recording includes a missed defect
and a false alarm. [Panel index](demo_outputs_summary.csv) and [video scores](demo_video_scores.json).
The fixed caption was made click-through to keep it from blocking the Detect button.

| Image | Score | Threshold | Decision |
| --- | ---: | ---: | --- |
| `chewinggum/test/anomaly/035.JPG` | 0.3069 | 0.1480 | NG |
| `candle/test/good/0869.JPG` | 0.1325 | 0.1617 | OK |
| `pipe_fryum/test/anomaly/027.JPG` | 0.1450 | 0.1833 | OK |
| `candle/test/good/0400.JPG` | 0.2469 | 0.1617 | NG |

The updated H.264 video (re-recorded on 2026-12-11 on a Colab T4 GPU with the
top-of-page viewport fix in `demo/record_demo.py`, passing `--check` on all four
cases) is 131.2 seconds at 1440 × 900. The ZIP was verified and contains the same
video, a usage guide, a manifest and 24 representative panels.
The original 4060 [recording log](evidence/demo_execution.log) and [video metadata](evidence/video_metadata.json)
document the initial recording, and stills for all four cases are archived here:
[defect detected](evidence/01-chewinggum-detected.jpg),
[normal product accepted](evidence/02-candle-normal.jpg),
[missed defect](evidence/03-pipe-fryum-missed.jpg), and
[false alarm](evidence/04-candle-false-alarm.jpg).

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| demo.mp4 | 2,461,845 | `6c736c39afe211e06a3e98705f02bd041b483699454bb128b103dca656fdef3d` |
| anomaly_demo.zip | 6,765,886 | `6f3c0d3d798a8fd7e6677a181d72cb55ac2ef0e64377083861696573463cca16` |

The video and the ZIP are submitted with the report on Canvas and are not stored
on `main`. The hashes above identify the submitted files.
