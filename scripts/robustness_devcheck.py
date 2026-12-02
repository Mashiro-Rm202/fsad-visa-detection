"""Document how strong each fixed test perturbation is, on normal development images only.

The severities in fsad/perturb.py were fixed before any robustness result. This script
does not tune them: it measures, on normal training images that are neither references
(k <= 8, seeds 0-2 use pool[0:24]) nor calibration images -- the last `--n` files of the
sorted reference pool -- how much each perturbation changes the image at the 448 px model
input (PSNR, SSIM on grey levels), and how many anomalous test masks would leave the view
under the geometric perturbation. No anomaly score and no test label is used.

  python scripts/robustness_devcheck.py --out results/round3/summary/robustness_devcheck
"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fsad import perturb, settings  # noqa: E402
from fsad.data import N_CALIB, load_category, load_image, load_mask, resolve_categories, split_calibration  # noqa: E402
from fsad.methods.template_diff import ssim_map  # noqa: E402

MAX_REFERENCE_INDEX = 8 * 3  # largest k times number of seeds: pool[0:24] can be a reference


def to_model_grey(image):
    h, w = image.shape[:2]
    s = 448 / min(h, w)
    img = np.asarray(Image.fromarray(image).resize((int(round(w * s)), int(round(h * s))), Image.BICUBIC))
    return cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0


def psnr(a, b):
    mse = float(np.mean((a - b) ** 2))
    return float("inf") if mse == 0 else 10 * np.log10(1.0 / mse)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-root", default=settings.DATA_ROOT)
    ap.add_argument("--categories", nargs="+", default=["course_subset"])
    ap.add_argument("--n", type=int, default=10, help="development normals per category")
    ap.add_argument("--out", default="robustness_devcheck")
    args = ap.parse_args()
    args.data_root = settings.require_data_root(args.data_root)
    rows, masks = [], []
    for cat in resolve_categories(args.categories, args.data_root):
        train_good, test = load_category(args.data_root, cat)
        _, pool = split_calibration(train_good, N_CALIB)
        if len(pool) < MAX_REFERENCE_INDEX + args.n:
            raise SystemExit(f"{cat}: pool too small for {args.n} development normals")
        dev = pool[-args.n:]
        for name in perturb.PERTURBATIONS:
            for path in dev:
                clean = load_image(path)
                a, b = to_model_grey(clean), to_model_grey(perturb.apply(clean, name, key=path))
                rows.append({"category": cat, "perturbation": name, "image": Path(path).name,
                             "psnr_db": psnr(a, b), "ssim": float(np.mean(ssim_map(a, b)))})
        for name in perturb.GEOMETRIC:
            lost = 0
            anomalous = [s for s in test if s.label == 1 and s.mask_path]
            for s in anomalous:
                m = load_mask(s, Image.open(s.mask_path).size[::-1])
                lost += int(m.any() and not perturb.apply_mask(m, name).any())
            masks.append({"category": cat, "perturbation": name, "anomalous_with_mask": len(anomalous),
                          "mask_leaves_view": lost})
    df = pd.DataFrame(rows)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out.with_suffix(".csv"), index=False)
    summary = df.groupby("perturbation")[["psnr_db", "ssim"]].mean().round(3)
    per_cat = df.pivot_table(index="category", columns="perturbation", values="ssim").round(3)
    lines = ["Strength of the fixed test perturbations (fsad/perturb.py) on normal development images "
             f"({args.n} per category, never references or calibration), measured at the 448 px model input "
             "(grey levels). Descriptive only: the severities were fixed before this check and are not changed.", "",
             "Mean over categories:", "", summary.to_string(), "", "SSIM per category:", "", per_cat.to_string()]
    if masks:
        lines += ["", "Geometric perturbation, anomalous test masks that leave the view (mask geometry only):", "",
                  pd.DataFrame(masks).to_string(index=False)]
    out.with_suffix(".md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
