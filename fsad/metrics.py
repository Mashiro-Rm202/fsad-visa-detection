"""Image-level, pixel-level and operating-point metrics.

AUPRO follows the official MVTec AD evaluation code: connected components use
8-connectivity, the per-region overlap curve is integrated up to FPR = 0.3 and
normalised by 0.3.
"""
from typing import Dict, Sequence

import numpy as np
from scipy.ndimage import label as cc_label
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score

_trapz = getattr(np, "trapezoid", None) or np.trapz


def f1_max(labels: np.ndarray, scores: np.ndarray) -> float:
    precision, recall, _ = precision_recall_curve(labels, scores)
    f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-12)
    return float(np.max(f1[np.isfinite(f1)]))


def image_metrics(labels: Sequence[int], scores: Sequence[float]) -> Dict[str, float]:
    labels, scores = np.asarray(labels), np.asarray(scores, dtype=np.float64)
    if labels.min() == labels.max():
        return {"image_auroc": float("nan"), "image_ap": float("nan"), "image_f1max": float("nan")}
    return {
        "image_auroc": float(roc_auc_score(labels, scores)),
        "image_ap": float(average_precision_score(labels, scores)),
        "image_f1max": f1_max(labels, scores),
    }


def pixel_metrics(masks: np.ndarray, maps: np.ndarray, pro_limit: float = 0.3,
                  extra: bool = True) -> Dict[str, float]:
    """masks: (N, H, W) bool, maps: (N, H, W) float."""
    y, s = masks.ravel(), maps.ravel()
    if not y.any() or y.all():
        return {"pixel_auroc": float("nan"), "pixel_ap": float("nan"), "aupro": float("nan")}
    result = {"pixel_auroc": float(roc_auc_score(y, s))}
    if extra:
        result.update(pixel_ap=float(average_precision_score(y, s)),
                      aupro=compute_aupro(masks, maps, pro_limit))
    return result


def compute_pro_curve(masks: np.ndarray, maps: np.ndarray):
    """Returns (fprs, pros) for every distinct threshold, sorted by ascending FPR."""
    structure = np.ones((3, 3), dtype=int)
    num_ok = np.count_nonzero(~masks)
    fp_changes = np.zeros(maps.shape, dtype=np.float64)
    fp_changes[~masks] = 1.0 / num_ok
    pro_changes = np.zeros(maps.shape, dtype=np.float64)

    num_regions = 0
    for i in range(masks.shape[0]):
        labeled, n = cc_label(masks[i], structure)
        if n == 0:
            continue
        num_regions += n
        areas = np.bincount(labeled.ravel())
        inv_area = np.zeros_like(areas, dtype=np.float64)
        inv_area[1:] = 1.0 / areas[1:]
        pro_changes[i] = inv_area[labeled]
    pro_changes /= num_regions

    flat_scores = maps.ravel()
    order = np.argsort(flat_scores, kind="mergesort")[::-1]
    sorted_scores = flat_scores[order]
    fprs = np.cumsum(fp_changes.ravel()[order])
    pros = np.cumsum(pro_changes.ravel()[order])

    # Keep only the last point of each run of equal scores (one point per threshold).
    keep = np.append(np.diff(sorted_scores) != 0, True)
    fprs = np.clip(np.concatenate(([0.0], fprs[keep], [1.0])), 0, 1)
    pros = np.clip(np.concatenate(([0.0], pros[keep], [1.0])), 0, 1)
    return fprs, pros


def _integrate_until(x: np.ndarray, y: np.ndarray, x_max: float) -> float:
    """Trapezoidal area under y(x) for x in [0, x_max], interpolating at x_max."""
    ins = int(np.searchsorted(x, x_max, side="left"))
    if ins < len(x) and x[ins] == x_max:
        return float(_trapz(y[: ins + 1], x[: ins + 1]))
    x0, x1, y0, y1 = x[ins - 1], x[ins], y[ins - 1], y[ins]
    y_max = y0 + (y1 - y0) * (x_max - x0) / (x1 - x0) if x1 > x0 else y0
    area = _trapz(y[:ins], x[:ins]) + 0.5 * (y0 + y_max) * (x_max - x0)
    return float(area)


def compute_aupro(masks: np.ndarray, maps: np.ndarray, limit: float = 0.3) -> float:
    fprs, pros = compute_pro_curve(masks, maps)
    return _integrate_until(fprs, pros, limit) / limit


def threshold_at_fpr(normal_scores: Sequence[float], target_fpr: float) -> float:
    """Normal-score quantile for a nominal FPR target; no test-FPR guarantee."""
    return float(np.quantile(np.asarray(normal_scores, dtype=np.float64), 1.0 - target_fpr))


def operating_point(labels: Sequence[int], scores: Sequence[float], threshold: float) -> Dict[str, float]:
    labels = np.asarray(labels).astype(bool)
    pred = np.asarray(scores) > threshold
    tp, fp = np.sum(pred & labels), np.sum(pred & ~labels)
    fn, tn = np.sum(~pred & labels), np.sum(~pred & ~labels)
    return {
        "threshold": float(threshold),
        "test_fpr": float(fp / max(fp + tn, 1)),
        "test_tpr": float(tp / max(tp + fn, 1)),
        "test_fnr": float(fn / max(tp + fn, 1)),
        "test_precision": float(tp / max(tp + fp, 1)),
        "test_accuracy": float((tp + tn) / max(len(labels), 1)),
    }
