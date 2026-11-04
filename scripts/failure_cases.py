"""Export false positives / false negatives at the calibrated OK/NG threshold.

Requires runs produced with --save-maps. For each run directory the worst FP
(normal images scored above the threshold) and FN (defective images scored
below it) are rendered as [input | GT | heatmap | prediction] panels and listed in
failure_cases.csv with an empty `cause` column to fill in by hand. Pick the five
representative difficult examples for the report from these (brief, Section 6.2:
explain actual errors; do not manufacture a fixed number of failures).
Suggested causes:

  tiny_defect, low_contrast, coarse_patch_resolution, pose_misalignment,
  lighting_change, background_clutter, natural_variation, mask_failure, label_noise

Example:
  python scripts/failure_cases.py --runs results/visa/anomalydino/*/shot4_seed0 --top 3
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fsad import settings  # noqa: E402
from fsad.data import Sample, find_mask, load_image, load_mask, relocate  # noqa: E402
from fsad.viz import make_panel  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", nargs="+", required=True, help="run directories (shotK_seedS)")
    ap.add_argument("--top", type=int, default=5, help="max FP and max FN per run")
    ap.add_argument("--out", default="failure_analysis")
    ap.add_argument("--data-root", default=settings.DATA_ROOT,
                    help="local VisA folder; maps image paths recorded on another machine (default: FSAD_DATA_ROOT)")
    args = ap.parse_args()
    out = Path(args.out)
    (out / "panels").mkdir(parents=True, exist_ok=True)

    rows = []
    for run in map(Path, args.runs):
        if not (run / "maps.npz").exists():
            print(f"[skip] {run}: no maps.npz (re-run with --save-maps)")
            continue
        meta = json.loads((run / "metrics.json").read_text())
        thr, pix_thr = meta["image_threshold"], meta["pixel_threshold"]
        z = np.load(run / "maps.npz")
        maps = {p: m.astype(np.float32) for p, m in zip(z["paths"], z["maps"])}
        with open(run / "scores.csv") as f:
            records = list(csv.DictReader(f))

        def pick(kind):
            if kind == "FP":
                cand = [r for r in records if r["label"] == "0" and float(r["score"]) > thr]
            else:
                cand = [r for r in records if r["label"] == "1" and float(r["score"]) <= thr]
            return sorted(cand, key=lambda r: abs(float(r["score"]) - thr), reverse=True)[: args.top]

        for kind in ("FP", "FN"):
            for r in pick(kind):
                path, label = r["path"], int(r["label"])
                img = load_image(relocate(path, args.data_root))
                amap = maps[path]
                gt = load_mask(Sample(path, label, r["defect_type"], find_mask(relocate(path, args.data_root)) if label else None),
                               amap.shape)
                panel = make_panel(img, gt, amap, pix_thr, meta["vmin"], meta["vmax"])
                name = f"{meta['method']}_{meta['category']}_{kind}_{r['defect_type']}_{Path(path).stem}.jpg"
                cv2.imwrite(str(out / "panels" / name), cv2.cvtColor(panel, cv2.COLOR_RGB2BGR))
                rows.append({"method": meta["method"], "category": meta["category"], "shots": meta["shots"],
                             "seed": meta["seed"], "type": kind, "defect_type": r["defect_type"],
                             "score": float(r["score"]), "threshold": thr,
                             "margin": abs(float(r["score"]) - thr), "path": path,
                             "panel": f"panels/{name}", "cause": "", "notes": ""})

    with open(out / "failure_cases.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["path"])
        writer.writeheader()
        writer.writerows(rows)
    n_fp = sum(r["type"] == "FP" for r in rows)
    print(f"Exported {n_fp} FP and {len(rows) - n_fp} FN cases to {out}/failure_cases.csv")


if __name__ == "__main__":
    main()
