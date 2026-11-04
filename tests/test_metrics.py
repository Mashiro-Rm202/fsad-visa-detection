"""Checks the fast AUPRO against a brute-force per-threshold implementation."""
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import label

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fsad.metrics import _integrate_until, compute_aupro, compute_pro_curve  # noqa: E402


def brute_force_pro(masks, maps, limit=0.3, n_thr=4000):
    thresholds = np.unique(maps)[::-1]
    if len(thresholds) > n_thr:
        thresholds = thresholds[np.linspace(0, len(thresholds) - 1, n_thr).astype(int)]
    regions = []
    for i in range(len(masks)):
        lab, n = label(masks[i], np.ones((3, 3)))
        regions += [(i, lab == r) for r in range(1, n + 1)]
    fprs, pros = [0.0], [0.0]
    for t in thresholds:
        pred = maps >= t
        fprs.append(np.sum(pred & ~masks) / np.sum(~masks))
        pros.append(np.mean([pred[i][r].mean() for i, r in regions]))
    fprs, pros = np.array(fprs + [1.0]), np.array(pros + [1.0])
    return _integrate_until(fprs, pros, limit) / limit


def make_case(seed):
    rng = np.random.default_rng(seed)
    masks = np.zeros((6, 40, 40), bool)
    masks[1, 5:12, 5:15] = True
    masks[2, 20:30, 20:24] = True
    masks[2, 2:5, 30:38] = True
    masks[4, 10:35, 10:13] = True
    maps = rng.normal(0, 1, masks.shape) + 1.5 * masks
    return masks, maps.round(2)  # rounding creates ties


def test_aupro_matches_brute_force():
    for seed in range(3):
        masks, maps = make_case(seed)
        fast, slow = compute_aupro(masks, maps), brute_force_pro(masks, maps)
        assert abs(fast - slow) < 1e-6, (fast, slow)


def test_perfect_and_random():
    masks, _ = make_case(0)
    assert abs(compute_aupro(masks, masks.astype(float)) - 1.0) < 1e-9
    fprs, pros = compute_pro_curve(masks, np.random.default_rng(0).random(masks.shape))
    assert np.all(np.diff(fprs) >= 0)


if __name__ == "__main__":
    test_aupro_matches_brute_force()
    test_perfect_and_random()
    print("metrics tests passed")
