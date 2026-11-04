"""Run one method over categories x shots x seeds with a shared protocol.

Protocol (identical for every method):
  * references: `shots` normal images drawn from train/good with the run seed;
  * validation: `n_val` other train/good images (disjoint from the references),
    used ONLY to set the image / pixel thresholds at a target false-positive rate;
  * test: the official test split; maps are resized to eval_size x eval_size
    (bilinear) and masks with nearest neighbour before computing metrics.

Example:
  python scripts/run.py --data-root data/mvtec_anomaly_detection --dataset mvtec \
      --categories course_subset --method anomalydino --shots 1 2 4 8 --seeds 0 1 2
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fsad.data import list_categories, load_category, load_image, load_mask, resize_map, sample_references  # noqa: E402
from fsad.methods import METHODS, build_method  # noqa: E402
from fsad.metrics import image_metrics, operating_point, pixel_metrics, threshold_at_fpr  # noqa: E402
from fsad.utils import seed_everything  # noqa: E402
from fsad.viz import make_panel  # noqa: E402


def parse_opts(pairs):
    """--opt key=value pairs; values are parsed as YAML (numbers, bools, lists, null)."""
    opts = {}
    for pair in pairs or []:
        key, _, value = pair.partition("=")
        opts[key.strip()] = yaml.safe_load(value)
    return opts


def resolve_categories(spec, data_root):
    presets = yaml.safe_load(open(ROOT / "configs" / "categories.yaml"))
    if spec == ["all"]:
        return list_categories(data_root)
    if len(spec) == 1 and spec[0] in presets:
        return presets[spec[0]]
    return spec


def eval_shape(image, eval_size):
    return image.shape[:2] if eval_size <= 0 else (eval_size, eval_size)


def run_once(method, args, category, train_good, test, shots, seed, out_dir):
    refs, val = sample_references(train_good, shots, seed, args.n_val)
    seed_everything(seed)
    method.reset_stats()

    t0 = time.perf_counter()
    method.fit([load_image(p) for p in refs], category=category, dataset=args.dataset, ref_keys=refs)
    fit_s = time.perf_counter() - t0

    # Thresholds from normal validation images only.
    val_scores, val_pixels = [], []
    for path in val:
        img = load_image(path)
        score, amap = method.predict(img, key=path)
        val_scores.append(score)
        val_pixels.append(resize_map(amap, eval_shape(img, args.eval_size)).ravel())
    if val:
        val_pixels = np.concatenate(val_pixels)
        img_thr = threshold_at_fpr(val_scores, args.target_fpr)
        pix_thr = threshold_at_fpr(val_pixels, args.pixel_fpr)
        vmin = float(np.median(val_pixels))
    else:
        img_thr = pix_thr = float("nan")
        vmin = None

    scores, maps, masks, images_for_panels = [], [], [], {}
    for s in test:
        img = load_image(s.path)
        score, amap = method.predict(img, key=s.path)
        shape = eval_shape(img, args.eval_size)
        scores.append(score)
        maps.append(resize_map(amap, shape))
        masks.append(load_mask(s, shape))
    maps, masks = np.stack(maps), np.stack(masks)
    labels = np.array([s.label for s in test])

    metrics = image_metrics(labels, scores)
    metrics.update(pixel_metrics(masks, maps, pro_limit=args.pro_limit))
    if val:
        metrics.update(operating_point(labels, scores, img_thr))
    vmin = float(np.min(maps)) if vmin is None else vmin
    vmax = float(max(np.quantile(maps, 0.999), pix_thr * 1.5 if np.isfinite(pix_thr) else 0))

    timings = method.timer.summary_ms()
    result = {
        "dataset": args.dataset, "category": category, "method": method.name, "tag": args.tag,
        "shots": shots, "seed": seed, "n_refs": len(refs), "n_val": len(val), "n_test": len(test),
        "eval_size": args.eval_size, "target_fpr": args.target_fpr, "pixel_fpr": args.pixel_fpr,
        "pro_limit": args.pro_limit, "image_threshold": img_thr, "pixel_threshold": pix_thr,
        "vmin": vmin, "vmax": vmax, "metrics": metrics,
        "efficiency": {"fit_s": fit_s, **timings, "peak_mem_mb": method.memory.peak_mb(),
                       "device": str(method.device)},
        "model_info": method.model_info(), "opts": args.opts_dict,
        "references": refs, "validation": val,
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "metrics.json").write_text(json.dumps(result, indent=2))
    with open(out_dir / "scores.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["path", "defect_type", "label", "score", "pred"])
        for s, sc in zip(test, scores):
            writer.writerow([s.path, s.defect_type, s.label, f"{sc:.6f}", int(sc > img_thr)])
    if args.save_maps:
        np.savez_compressed(out_dir / "maps.npz", maps=maps.astype(np.float16),
                            paths=np.array([s.path for s in test]))
    if args.save_panels > 0:
        panel_dir = out_dir / "panels"
        panel_dir.mkdir(exist_ok=True)
        per_type = {}
        for i, s in enumerate(test):
            if per_type.get(s.defect_type, 0) >= args.save_panels:
                continue
            per_type[s.defect_type] = per_type.get(s.defect_type, 0) + 1
            panel = make_panel(load_image(s.path), masks[i], maps[i], pix_thr, vmin, vmax)
            name = f"{s.defect_type}_{Path(s.path).stem}_score{scores[i]:.3f}.jpg"
            cv2.imwrite(str(panel_dir / name), cv2.cvtColor(panel, cv2.COLOR_RGB2BGR))
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--dataset", default="mvtec", help="mvtec | visa | custom (selects method defaults)")
    ap.add_argument("--categories", nargs="+", default=["course_subset"],
                    help="names, a preset from configs/categories.yaml, or 'all'")
    ap.add_argument("--method", required=True, choices=METHODS)
    ap.add_argument("--shots", nargs="+", type=int, default=[1, 2, 4, 8], help="-1 = all training images")
    ap.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    ap.add_argument("--n-val", type=int, default=10, help="normal images for threshold selection")
    ap.add_argument("--target-fpr", type=float, default=0.05, help="image-level FPR of the operating point")
    ap.add_argument("--pixel-fpr", type=float, default=0.01, help="pixel-level FPR for binary masks")
    ap.add_argument("--eval-size", type=int, default=256, help="metric resolution; 0 = original size")
    ap.add_argument("--pro-limit", type=float, default=0.3)
    ap.add_argument("--out", default="results")
    ap.add_argument("--tag", default="", help="suffix to distinguish ablations, e.g. 'layers_8_11'")
    ap.add_argument("--device", default="auto")
    ap.add_argument("--opt", nargs="*", help="method options, e.g. --opt resolution=672 masking=false")
    ap.add_argument("--save-maps", action="store_true", help="store anomaly maps (needed for failure analysis)")
    ap.add_argument("--save-panels", type=int, default=0, help="qualitative panels per defect type")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    args.opts_dict = parse_opts(args.opt)

    method = build_method(args.method, device=args.device, **args.opts_dict)
    method_dir = method.name + (f"_{args.tag}" if args.tag else "")
    shots_list = [0] if method.zero_shot else args.shots
    seeds = args.seeds[:1] if method.zero_shot else args.seeds
    print(f"[run] method={method_dir} device={method.device} shots={shots_list} seeds={seeds}")

    for category in resolve_categories(args.categories, args.data_root):
        train_good, test = load_category(args.data_root, category)
        for shots in shots_list:
            for seed in seeds:
                out_dir = Path(args.out) / args.dataset / method_dir / category / f"shot{shots}_seed{seed}"
                if (out_dir / "metrics.json").exists() and not args.overwrite:
                    print(f"[skip] {out_dir} exists")
                    continue
                r = run_once(method, args, category, train_good, test, shots, seed, out_dir)
                m, e = r["metrics"], r["efficiency"]
                print(f"[{category:>12s}] shot={shots:<3d} seed={seed}  "
                      f"I-AUROC={m['image_auroc']*100:5.1f}  P-AUROC={m['pixel_auroc']*100:5.1f}  "
                      f"AUPRO={m['aupro']*100:5.1f}  FPR@thr={m.get('test_fpr', float('nan'))*100:5.1f}  "
                      f"fit={e['fit_s']:.1f}s  score={e.get('score_ms', 0):.1f}ms")
        method.clear_cache()


if __name__ == "__main__":
    main()
