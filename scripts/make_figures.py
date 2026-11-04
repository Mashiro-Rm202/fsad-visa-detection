"""Qualitative comparison figure: difficult examples, every method side by side, with zooms.

Brief, Section 6.2: "Show input, mask, and anomaly heatmap for five representative
difficult examples" (plus zoomed comparisons, Important Tips). Each example takes
two rows: the full image and a zoom on the defect (ground-truth box) or, for a
normal image, on the strongest response of the reference method. Columns:
input (green = ground truth), mask, then one heatmap per method with its score and
OK/NG decision at the calibrated threshold. Heatmap colours use one fixed range per
method (from its calibration images), so rows are comparable.

Examples are picked automatically from the reference method (default: official
AnomalyDINO) unless --images is given: defective images that rank lowest among the
normal test images (missed defects) and normal images that rank highest (false
alarms), at most one per category first. Requires runs made with --save-maps.

  python scripts/make_figures.py --results results/visa \
      --methods template_diff anomalydino_official anomalydino_B_refpca --shots 4 --seed 0
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fsad import settings  # noqa: E402
from fsad.data import Sample, find_mask, load_image, load_mask, resolve_categories, relocate  # noqa: E402
from fsad.viz import draw_contours, overlay  # noqa: E402


def run_dir(results: Path, method: str, category: str, shots: int, seed: int) -> Path:
    d = results / method / category / f"shot{shots}_seed{seed}"
    return d if d.exists() else results / method / category / "shot0_seed0"  # zero-shot methods


class Run:
    def __init__(self, path: Path):
        self.meta = json.loads((path / "metrics.json").read_text())
        with open(path / "scores.csv") as f:
            self.rows = {r["path"]: r for r in csv.DictReader(f)}
        z = np.load(path / "maps.npz") if (path / "maps.npz").exists() else None
        self.maps = {p: m for p, m in zip(z["paths"], z["maps"])} if z is not None else {}

    def score(self, path):
        return float(self.rows[path]["score"])


def difficulty(run: Run):
    """Per test image: fraction of the other class that it is ranked against.
    Defective: share of normal images scoring higher; normal: share of defective images scoring lower."""
    normals = np.array([float(r["score"]) for r in run.rows.values() if r["label"] == "0"])
    defects = np.array([float(r["score"]) for r in run.rows.values() if r["label"] == "1"])
    out = {}
    for path, r in run.rows.items():
        s = float(r["score"])
        out[path] = float((normals >= s).mean()) if r["label"] == "1" else float((defects <= s).mean())
    return out


def pick_examples(runs_by_cat, n_defect, n_normal):
    cands = []
    for category, run in runs_by_cat.items():
        for path, d in difficulty(run).items():
            cands.append((d, run.rows[path]["label"], category, path))
    chosen = []
    for label, n in (("1", n_defect), ("0", n_normal)):
        pool = sorted((c for c in cands if c[1] == label), reverse=True)
        used = set()
        for c in pool:  # one per category first, then fill up
            if len([x for x in chosen if x[1] == label]) >= n:
                break
            if c[2] not in used:
                chosen.append(c)
                used.add(c[2])
        for c in pool:
            if len([x for x in chosen if x[1] == label]) >= n:
                break
            if c not in chosen:
                chosen.append(c)
    return chosen


def zoom_box(mask, amap, shape, min_frac=0.25):
    """Square crop around the ground truth (or the map maximum), at least min_frac of the image."""
    h, w = shape
    if mask.any():
        ys, xs = np.nonzero(mask)
        cy, cx, half = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2, max(np.ptp(ys), np.ptp(xs)) * 0.8
    else:
        cy, cx = np.unravel_index(np.argmax(amap), amap.shape)
        half = 0
    half = max(half, min(h, w) * min_frac / 2)
    y0, x0 = int(np.clip(cy - half, 0, max(h - 2 * half, 0))), int(np.clip(cx - half, 0, max(w - 2 * half, 0)))
    return y0, min(int(y0 + 2 * half), h), x0, min(int(x0 + 2 * half), w)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", default="results/visa", help="<out>/<dataset> of scripts/run.py")
    ap.add_argument("--methods", nargs="+", required=True, help="method directories (with tag), left to right")
    ap.add_argument("--reference", default=None, help="method used to pick examples (default: --methods[1] or [0])")
    ap.add_argument("--categories", nargs="+", default=["course_subset"])
    ap.add_argument("--shots", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n-defect", type=int, default=3)
    ap.add_argument("--n-normal", type=int, default=2)
    ap.add_argument("--images", nargs="*", default=None, help="explicit test image paths (as in scores.csv)")
    ap.add_argument("--out", default="figures/difficult_examples.png")
    ap.add_argument("--data-root", default=settings.DATA_ROOT,
                    help="local VisA folder; maps image paths recorded on another machine (default: FSAD_DATA_ROOT)")
    args = ap.parse_args()
    results = Path(args.results)
    categories = resolve_categories(args.categories)
    reference = args.reference or args.methods[min(1, len(args.methods) - 1)]

    runs = {(m, c): Run(run_dir(results, m, c, args.shots, args.seed))
            for m in args.methods for c in categories if run_dir(results, m, c, args.shots, args.seed).exists()}
    for m in args.methods:
        if not any(k[0] == m and runs[k].maps for k in runs):
            sys.exit(f"No maps for {m}: run scripts/run.py (or the import script) with --save-maps")
    if args.images:
        examples = []
        for p in args.images:
            cat = next(c for c in categories if (reference, c) in runs and p in runs[(reference, c)].rows)
            examples.append((None, runs[(reference, cat)].rows[p]["label"], cat, p))
    else:
        examples = pick_examples({c: runs[(reference, c)] for c in categories if (reference, c) in runs},
                                 args.n_defect, args.n_normal)

    ncol = 2 + len(args.methods)
    fig, axes = plt.subplots(2 * len(examples), ncol, figsize=(2.3 * ncol, 2.3 * 2 * len(examples)))
    axes = np.atleast_2d(axes)
    table = []
    for i, (diff, label, cat, path) in enumerate(examples):
        image = load_image(relocate(path, args.data_root))
        h, w = image.shape[:2]
        sample = Sample(path, int(label), runs[(reference, cat)].rows[path]["defect_type"],
                        find_mask(relocate(path, args.data_root)) if label == "1" else None)
        gt = load_mask(sample, (h, w))
        ref_map = cv2.resize(runs[(reference, cat)].maps[path].astype(np.float32), (w, h))
        y0, y1, x0, x1 = zoom_box(gt, ref_map, (h, w))
        tiles = [("input", draw_contours(image, gt, thickness=max(2, w // 250))),
                 ("mask", np.repeat((gt * 255).astype(np.uint8)[..., None], 3, axis=2))]
        row = {"category": cat, "path": path, "label": label,
               "difficulty_ref": "" if diff is None else f"{diff:.3f}"}
        for m in args.methods:
            run = runs.get((m, cat))
            if run is None or path not in run.maps:
                tiles.append((f"{m}\n(missing)", np.zeros_like(image)))
                continue
            amap = cv2.resize(run.maps[path].astype(np.float32), (w, h))
            score, thr = run.score(path), run.meta["image_threshold"]
            decision = "" if not np.isfinite(thr) else (" NG" if score > thr else " OK")
            vis = draw_contours(overlay(image, amap, run.meta["vmin"], run.meta["vmax"]), gt,
                                thickness=max(2, w // 250))
            tiles.append((f"{m}\n{score:.3f}{decision}", vis))
            row[f"{m}_score"] = f"{score:.4f}"
            row[f"{m}_decision"] = decision.strip()
        table.append(row)
        for j, (title, tile) in enumerate(tiles):
            for r, img in ((2 * i, tile), (2 * i + 1, tile[y0:y1, x0:x1])):
                ax = axes[r, j]
                ax.imshow(img)
                ax.set_xticks([])
                ax.set_yticks([])
                if r == 2 * i:
                    ax.set_title(title, fontsize=7)
            if j == 0:
                kind = "defect" if label == "1" else "normal"
                axes[2 * i, 0].set_ylabel(f"{cat}\n{kind}", fontsize=7)
                axes[2 * i + 1, 0].set_ylabel("zoom", fontsize=7)
    fig.tight_layout()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=200)
    plt.close(fig)
    with open(out.with_suffix(".csv"), "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in table for k in r)) + ["explanation"])
        writer.writeheader()
        writer.writerows(table)
    print(f"Figure: {out}\nExamples (add explanations): {out.with_suffix('.csv')}")


if __name__ == "__main__":
    main()
