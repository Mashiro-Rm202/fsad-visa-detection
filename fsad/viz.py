"""Visualisation helpers: heatmap overlays, binary predictions and 4-panel figures."""
from typing import Optional, Sequence

import cv2
import numpy as np


def normalize_map(amap: np.ndarray, vmin: float, vmax: float) -> np.ndarray:
    return np.clip((amap - vmin) / max(vmax - vmin, 1e-12), 0, 1)


def colorize(amap: np.ndarray, vmin: float, vmax: float) -> np.ndarray:
    u8 = (normalize_map(amap, vmin, vmax) * 255).astype(np.uint8)
    return cv2.cvtColor(cv2.applyColorMap(u8, cv2.COLORMAP_JET), cv2.COLOR_BGR2RGB)


def overlay(image: np.ndarray, amap: np.ndarray, vmin: float, vmax: float, alpha: float = 0.5) -> np.ndarray:
    heat = colorize(cv2.resize(amap, (image.shape[1], image.shape[0])), vmin, vmax)
    return cv2.addWeighted(image, 1 - alpha, heat, alpha, 0)


def binarize(amap: np.ndarray, threshold: float, open_k: int = 3, close_k: int = 5,
             min_area: int = 0) -> np.ndarray:
    """Thresholded prediction cleaned with morphology and small-component removal."""
    pred = (amap > threshold).astype(np.uint8)
    if open_k > 1:
        pred = cv2.morphologyEx(pred, cv2.MORPH_OPEN, np.ones((open_k, open_k), np.uint8))
    if close_k > 1:
        pred = cv2.morphologyEx(pred, cv2.MORPH_CLOSE, np.ones((close_k, close_k), np.uint8))
    if min_area > 0:
        n, labels, stats, _ = cv2.connectedComponentsWithStats(pred, connectivity=8)
        for i in range(1, n):
            if stats[i, cv2.CC_STAT_AREA] < min_area:
                pred[labels == i] = 0
    return pred.astype(bool)


def draw_contours(image: np.ndarray, mask: np.ndarray, color=(0, 255, 0), thickness: int = 2) -> np.ndarray:
    out = image.copy()
    contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(out, contours, -1, color, thickness)
    return out


def _label(img: np.ndarray, text: str) -> np.ndarray:
    bar = np.full((24, img.shape[1], 3), 255, np.uint8)
    cv2.putText(bar, text, (4, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
    return np.vstack([bar, img])


def make_panel(image: np.ndarray, gt: Optional[np.ndarray], amap: np.ndarray, pixel_thr: float,
               vmin: float, vmax: float, size: int = 256,
               titles: Sequence[str] = ("input", "ground truth", "anomaly map", "prediction")) -> np.ndarray:
    """[input | GT contour | heatmap overlay | thresholded prediction] at size x size each."""
    img = cv2.resize(image, (size, size), interpolation=cv2.INTER_AREA)
    amap = cv2.resize(amap.astype(np.float32), (size, size))
    gt = np.zeros((size, size), bool) if gt is None else \
        cv2.resize(gt.astype(np.uint8), (size, size), interpolation=cv2.INTER_NEAREST) > 0
    pred = binarize(amap, pixel_thr, min_area=(size // 64) ** 2)
    filled = img.copy()
    filled[pred] = (0.55 * filled[pred] + 0.45 * np.array([255, 0, 0])).astype(np.uint8)
    tiles = [img, draw_contours(img, gt), overlay(img, amap, vmin, vmax), draw_contours(filled, gt)]
    return np.hstack([_label(t, s) for t, s in zip(tiles, titles)])
