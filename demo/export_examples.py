"""Representative demo outputs for anomaly_demo.zip (brief, Section 2: Interactive Demo).

For each category, renders test images the way the demo shows them —
[input | heatmap overlay | predicted defect region] with the image-level anomaly
score, the calibrated threshold and the OK/NG decision — from a finished run
(scripts/run.py ... --save-maps), so the outputs match the reported numbers.
Picks normal and defective images, including errors if there are any.
Optionally zips the outputs together with the recorded demo video.

  python demo/export_examples.py --results results/visa --method anomalydino --shots 4 --seed 0 \
      --out anomaly_demo --video demo.mp4 --zip anomaly_demo.zip
"""
import argparse
import csv
import json
import shutil
import sys
import zipfile
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fsad import settings  # noqa: E402
from fsad.data import Sample, find_mask, load_image, load_mask, resolve_categories, relocate  # noqa: E402
from fsad.viz import binarize, draw_contours, overlay  # noqa: E402


def dataset_relative(path: str) -> str:
    """<category>/test/<kind>/<file> from an absolute path, so summary.csv holds no local paths."""
    parts = str(path).replace("\\", "/").split("/")
    if "test" in parts[:-1]:
        i = len(parts) - 2 - parts[:-1][::-1].index("test")  # last "test" folder, never the file name
        return "/".join(parts[max(i - 1, 0):])
    return parts[-1]


def label_bar(img, lines, color):
    bar = np.full((22 * len(lines) + 8, img.shape[1], 3), 255, np.uint8)
    for i, text in enumerate(lines):
        cv2.putText(bar, text, (6, 20 + 22 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    color if i == 0 else (0, 0, 0), 1, cv2.LINE_AA)
    return np.vstack([bar, img])


def pick(rows, thr, per_category, rng):
    """Half normal, half defective; errors (FP / FN) first so that limitations are visible."""
    out = []
    for label in ("0", "1"):
        rs = [r for r in rows if r["label"] == label]
        wrong = [r for r in rs if (float(r["score"]) > thr) != (label == "1")]
        right = [r for r in rs if r not in wrong]
        k = per_category // 2 if label == "0" else per_category - per_category // 2
        order = wrong[:1] + [right[i] for i in rng.permutation(len(right))] + wrong[1:]
        out += order[:k]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", default="results/visa")
    ap.add_argument("--method", default="anomalydino_A_res448_672", help="method directory (with tag); default: Part 3 model")
    ap.add_argument("--categories", nargs="+", default=["course_subset"])
    ap.add_argument("--shots", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--per-category", type=int, default=4)
    ap.add_argument("--size", type=int, default=320, help="tile height in pixels")
    ap.add_argument("--out", default="anomaly_demo")
    ap.add_argument("--data-root", default=settings.DATA_ROOT,
                    help="local VisA folder; maps image paths recorded on another machine (default: FSAD_DATA_ROOT)")
    ap.add_argument("--video", default=None, help="recorded demo video to include")
    ap.add_argument("--zip", default=None, help="write this zip with the outputs (+ video)")
    args = ap.parse_args()
    out = Path(args.out)
    # Start from an empty outputs/ folder: panels left over from an earlier export would
    # otherwise end up in the zip next to the new ones.
    shutil.rmtree(out / "outputs", ignore_errors=True)
    for old in out.glob("*.mp4"):
        old.unlink()
    (out / "outputs").mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(0)

    summary = []
    for cat in resolve_categories(args.categories):
        run = Path(args.results) / args.method / cat / f"shot{args.shots}_seed{args.seed}"
        if not (run / "maps.npz").exists():
            print(f"[skip] {run}: no maps.npz (re-run with --save-maps)")
            continue
        meta = json.loads((run / "metrics.json").read_text())
        thr, pix_thr = meta["image_threshold"], meta["pixel_threshold"]
        z = np.load(run / "maps.npz")
        maps = {p: m for p, m in zip(z["paths"], z["maps"])}
        with open(run / "scores.csv") as f:
            rows = list(csv.DictReader(f))
        for r in pick(rows, thr, args.per_category, rng):
            path, label, score = r["path"], int(r["label"]), float(r["score"])
            image = load_image(relocate(path, args.data_root))
            h, w = image.shape[:2]
            amap = cv2.resize(maps[path].astype(np.float32), (w, h))
            pred = binarize(amap, pix_thr, min_area=int((min(h, w) / 64) ** 2))
            gt = load_mask(Sample(path, label, r["defect_type"], find_mask(relocate(path, args.data_root)) if label else None), (h, w))
            ng = score > thr
            scale = args.size / h
            tiles = [draw_contours(image, gt, (0, 255, 0), max(2, w // 250)),
                     overlay(image, amap, meta["vmin"], meta["vmax"]),
                     draw_contours(image, pred, (255, 0, 0), max(3, w // 200))]
            tiles = [cv2.resize(t, (int(w * scale), args.size)) for t in tiles]
            panel = label_bar(np.hstack(tiles), [
                f"{'NG' if ng else 'OK'}   score {score:.4f}  (threshold {thr:.4f}, 95th pct of 20 calibration normals)",
                f"{cat} | ground truth: {'defect' if label else 'normal'} | {args.method}, {args.shots}-shot | "
                f"input (green = GT) / heatmap / predicted region"], (200, 0, 0) if ng else (0, 140, 0))
            name = f"{cat}_{'defect' if label else 'normal'}_{Path(path).stem}_{'NG' if ng else 'OK'}.jpg"
            cv2.imwrite(str(out / "outputs" / name), cv2.cvtColor(panel, cv2.COLOR_RGB2BGR))
            summary.append({"category": cat, "image": dataset_relative(path), "ground_truth": "defect" if label else "normal",
                            "score": f"{score:.4f}", "threshold": f"{thr:.4f}", "decision": "NG" if ng else "OK",
                            "correct": ng == bool(label), "output": f"outputs/{name}"})
    if not summary:
        sys.exit(f"No outputs: no {args.method}/<category>/shot{args.shots}_seed{args.seed}/maps.npz under "
                 f"{args.results}. Run scripts/run.py ... --save-maps first.")
    with open(out / "summary.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]) if summary else ["image"])
        writer.writeheader()
        writer.writerows(summary)
    if args.video:
        shutil.copy2(args.video, out / Path(args.video).name)
    print(f"{len(summary)} outputs written to {out}")
    if args.zip:
        with zipfile.ZipFile(args.zip, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in sorted(out.rglob("*")):
                if p.is_file():
                    zf.write(p, Path(out.name) / p.relative_to(out))
        print(f"Packed {args.zip}")


if __name__ == "__main__":
    main()
