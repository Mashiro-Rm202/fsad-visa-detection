"""Evaluation shared by every method (scripts/run.py) and by the import of the
official AnomalyDINO outputs (scripts/import_official_anomalydino.py).

Both feed image scores and full-resolution anomaly maps into `evaluate_and_save`,
so every number in the report comes from the same resizing and metric code.
"""
import csv
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np

from fsad.data import Sample, load_image, load_mask, resize_map
from fsad.metrics import image_metrics, operating_point, pixel_metrics, threshold_at_fpr
from fsad.viz import make_panel


def eval_shape(image_hw: Tuple[int, int], eval_size: int) -> Tuple[int, int]:
    """Metric resolution: eval_size x eval_size, or the original size if eval_size <= 0."""
    return tuple(image_hw) if eval_size <= 0 else (eval_size, eval_size)


def calibration_thresholds(calib_scores: Sequence[float], calib_pixels: Optional[np.ndarray],
                           percentile: float, pixel_fpr: float) -> Tuple[float, float, Optional[float]]:
    """Image threshold = `percentile`-th percentile of the calibration image scores
    (the OK/NG rule of the brief); pixel threshold (only for the binary masks in
    figures) = (1 - pixel_fpr) quantile of calibration pixels."""
    if len(calib_scores) == 0:
        return float("nan"), float("nan"), None
    img_thr = float(np.percentile(np.asarray(calib_scores, np.float64), percentile))
    pix_thr = threshold_at_fpr(calib_pixels, pixel_fpr)
    return img_thr, pix_thr, float(np.median(calib_pixels))


def evaluate_and_save(cfg: Dict, test: List[Sample], scores: Sequence[float], maps: np.ndarray,
                      calib_scores: Sequence[float], calib_pixels: Optional[np.ndarray],
                      out_dir: Path, save_maps: bool = False, save_panels: int = 0,
                      masks: Optional[np.ndarray] = None) -> Dict:
    """cfg must hold dataset, category, method, tag, shots, seed, eval_size,
    calib_percentile, pixel_fpr, pro_limit, references, calibration, efficiency,
    model_info, opts (optional: perturbation). `maps` are already at the metric
    resolution; `masks` (same shape) replaces the ground truth read from disk, e.g.
    after a geometric test perturbation."""
    labels = np.array([s.label for s in test])
    if masks is None:
        masks = np.stack([load_mask(s, maps.shape[1:]) for s in test])
    assert masks.shape == maps.shape, (masks.shape, maps.shape)
    img_thr, pix_thr, vmin = calibration_thresholds(calib_scores, calib_pixels,
                                                    cfg["calib_percentile"], cfg["pixel_fpr"])

    metrics = image_metrics(labels, scores)
    metrics.update(pixel_metrics(masks, maps, pro_limit=cfg["pro_limit"]))
    if np.isfinite(img_thr):
        metrics.update(operating_point(labels, scores, img_thr))
    if vmin is None:
        vmin = float(np.min(maps))
    vmax = float(max(np.quantile(maps, 0.999), pix_thr * 1.5 if np.isfinite(pix_thr) else 0))

    result = {
        **{k: cfg[k] for k in ("dataset", "category", "method", "tag", "shots", "seed")},
        "n_refs": len(cfg["references"]), "n_calib": len(cfg["calibration"]), "n_test": len(test),
        "eval_size": cfg["eval_size"], "calib_percentile": cfg["calib_percentile"],
        "pixel_fpr": cfg["pixel_fpr"], "pro_limit": cfg["pro_limit"],
        "image_threshold": img_thr, "pixel_threshold": pix_thr, "vmin": vmin, "vmax": vmax,
        "metrics": metrics, "efficiency": cfg["efficiency"], "model_info": cfg["model_info"],
        "opts": cfg["opts"], "ref_source": cfg.get("ref_source", ""),
        "references": cfg["references"], "calibration": cfg["calibration"],
        "calibration_scores": [float(x) for x in calib_scores],
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    if cfg.get("perturbation"):
        result["perturbation"] = cfg["perturbation"]
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "references.txt").write_text("".join(Path(p).name + "\n" for p in cfg["references"]))
    with open(out_dir / "scores.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["path", "defect_type", "label", "score", "pred"])
        for s, sc in zip(test, scores):
            pred = int(sc > img_thr) if np.isfinite(img_thr) else ""
            writer.writerow([s.path, s.defect_type, s.label, repr(float(sc)), pred])
    if save_maps:
        np.savez_compressed(out_dir / "maps.npz", maps=maps.astype(np.float16),
                            paths=np.array([s.path for s in test]))
    if save_panels > 0:
        panel_dir = out_dir / "panels"
        panel_dir.mkdir(exist_ok=True)
        per_type = {}
        for i, s in enumerate(test):
            if per_type.get(s.defect_type, 0) >= save_panels:
                continue
            per_type[s.defect_type] = per_type.get(s.defect_type, 0) + 1
            thr = pix_thr if np.isfinite(pix_thr) else float(np.quantile(maps, 0.99))
            panel = make_panel(load_image(s.path), masks[i], maps[i], thr, vmin, vmax)
            name = f"{s.defect_type}_{Path(s.path).stem}_score{scores[i]:.3f}.jpg"
            cv2.imwrite(str(panel_dir / name), cv2.cvtColor(panel, cv2.COLOR_RGB2BGR))
    # Commit the completion marker only after all outputs were saved. This does
    # not change predictions or metrics, and makes interruption-safe resuming.
    pending = out_dir / "metrics.pending.json"
    pending.write_text(json.dumps(result, indent=2))
    pending.replace(out_dir / "metrics.json")
    return result


def to_eval_resolution(amap: np.ndarray, image_hw: Tuple[int, int], eval_size: int) -> np.ndarray:
    return resize_map(amap, eval_shape(image_hw, eval_size))
