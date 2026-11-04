"""One evaluation/export path shared by official and local inference engines."""
import csv
import json
import time
from pathlib import Path

import cv2
import numpy as np

from fsad.data import PROTOCOL, load_image, load_mask, resize_map
from fsad.metrics import image_metrics, operating_point, pixel_metrics, threshold_at_fpr
from fsad.viz import make_panel


def finish_run(method, args, category, refs, val, test, scores, maps,
               val_scores, val_pixels, efficiency, out_dir):
    maps = np.stack(maps).astype(np.float32)
    if not np.isfinite(maps).all() or not np.isfinite(scores).all():
        raise ValueError("Non-finite anomaly predictions")
    masks = np.stack([load_mask(s, maps.shape[1:]) for s in test])
    pixels = np.concatenate(val_pixels)
    img_thr = threshold_at_fpr(val_scores, args.target_fpr)
    pix_thr = threshold_at_fpr(pixels, args.pixel_fpr)
    vmin, vmax = float(np.median(pixels)), float(np.quantile(pixels, 0.999))
    labels = np.array([s.label for s in test])
    metrics = image_metrics(labels, scores)
    metrics.update(pixel_metrics(masks, maps, pro_limit=args.pro_limit, extra=args.extra_metrics))
    metrics.update(operating_point(labels, scores, img_thr))
    result = {"protocol": PROTOCOL, "dataset": args.dataset, "category": category,
              "method": method.name, "tag": args.tag, "shots": args.current_shots,
              "seed": args.current_seed, "n_refs": len(refs), "n_val": len(val),
              "n_test": len(test), "eval_size": args.eval_size, "target_fpr": args.target_fpr,
              "pixel_fpr": args.pixel_fpr, "pro_limit": args.pro_limit,
              "image_threshold": img_thr, "pixel_threshold": pix_thr,
              "vmin": vmin, "vmax": max(vmax, vmin + 1e-8), "metrics": metrics,
              "efficiency": {**efficiency, "peak_mem_mb": method.memory.peak_mb(),
                             "device": str(method.device)},
              "model_info": method.model_info(), "opts": args.opts_dict,
              "references": refs, "validation": val,
              "calibration_scores": list(map(float, val_scores)),
              "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "scores.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["path", "defect_type", "label", "score", "pred"])
        writer.writerows((s.path, s.defect_type, s.label, repr(float(sc)), int(sc > img_thr))
                         for s, sc in zip(test, scores))
    if args.save_maps:
        np.savez_compressed(out_dir / "maps.npz", maps=maps.astype(np.float16),
                            paths=np.array([s.path for s in test]))
    if args.save_panels:
        panel_dir = out_dir / "panels"
        panel_dir.mkdir(exist_ok=True)
        counts = {}
        for i, s in enumerate(test):
            if counts.get(s.defect_type, 0) >= args.save_panels:
                continue
            counts[s.defect_type] = counts.get(s.defect_type, 0) + 1
            panel = make_panel(load_image(s.path), masks[i], maps[i], pix_thr, vmin, result["vmax"])
            cv2.imwrite(str(panel_dir / f"{s.defect_type}_{Path(s.path).stem}.jpg"),
                        cv2.cvtColor(panel, cv2.COLOR_RGB2BGR))
    # A complete metrics file is the final commit marker for restartability.
    pending = out_dir / "metrics.pending.json"
    pending.write_text(json.dumps(result, indent=2), encoding="utf-8")
    pending.replace(out_dir / "metrics.json")
    return result
