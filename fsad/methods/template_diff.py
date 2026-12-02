"""Part 1 (required baseline): closest-template difference.

Brief, Part 1: use the same normal references as AnomalyDINO at the same input
resolution, compare each test image with the closest template, compute colour /
SSIM / gradient differences, and use smoothing and morphology to get regions.

  * every image is resized like AnomalyDINO's input: shorter edge = `resolution`
    (448), aspect ratio kept; test images take the size of the first reference;
  * the `n_templates` (default 1) closest references by grayscale-thumbnail L2 are
    aligned to the test image with ECC (default affine) or ORB + RANSAC homography;
  * difference = w_abs * |dRGB| + w_ssim * (1 - SSIM) [+ w_grad * |d gradient|];
    with several templates, the pixel-wise minimum is kept (a pixel is anomalous
    only if no template explains it);
  * morphology: grey-level opening (`open_size`) removes thin residual edges left
    by small misalignments, then a Gaussian (sigma given at 1024 px) smooths the
    map. Binary regions for figures / the demo are cleaned again with opening,
    closing and small-component removal (fsad.viz.binarize).
"""
from typing import List, Optional, Tuple

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter

from fsad.data import resize_map
from fsad.methods.base import AnomalyDetector, mean_top1p


def ssim_map(a: np.ndarray, b: np.ndarray, sigma: float = 1.5) -> np.ndarray:
    """Per-pixel SSIM of two float images in [0, 1] (Wang et al. 2004)."""
    c1, c2 = 0.01 ** 2, 0.03 ** 2
    blur = lambda x: cv2.GaussianBlur(x, (0, 0), sigma)
    mu_a, mu_b = blur(a), blur(b)
    var_a = blur(a * a) - mu_a ** 2
    var_b = blur(b * b) - mu_b ** 2
    cov = blur(a * b) - mu_a * mu_b
    return ((2 * mu_a * mu_b + c1) * (2 * cov + c2)) / ((mu_a ** 2 + mu_b ** 2 + c1) * (var_a + var_b + c2))


def gradient_magnitude(gray: np.ndarray) -> np.ndarray:
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    return np.sqrt(gx ** 2 + gy ** 2)


def ncc(a: np.ndarray, b: np.ndarray) -> float:
    """Zero-mean normalised cross-correlation (the quantity ECC maximises)."""
    a, b = a.ravel() - a.mean(), b.ravel() - b.mean()
    return float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-12))


class TemplateDiff(AnomalyDetector):
    name = "template_diff"

    def __init__(self, device: str = "auto", resolution: int = 448, align: str = "ecc",
                 motion: str = "affine", n_templates: int = 1, w_abs: float = 0.5,
                 w_ssim: float = 0.5, w_grad: float = 0.0, open_size: int = 3, sigma: float = 4.0,
                 ecc_iters: int = 100, align_check: bool = False, thumbnail_size: int = 32):
        super().__init__(device)
        assert align in ("ecc", "orb", "none")
        self.resolution, self.align, self.n_templates = resolution, align, n_templates
        # align_check: keep a warp only if it raises the zero-mean normalised correlation
        # with the test image; otherwise fall back to the unaligned template.
        self.align_check, self.align_stats = align_check, {"warped": 0, "rejected": 0, "failed": 0}
        self.motion = {"translation": cv2.MOTION_TRANSLATION, "euclidean": cv2.MOTION_EUCLIDEAN,
                       "affine": cv2.MOTION_AFFINE, "homography": cv2.MOTION_HOMOGRAPHY}[motion]
        self.w_abs, self.w_ssim, self.w_grad = w_abs, w_ssim, w_grad
        self.open_size = open_size
        self.sigma = sigma * resolution / 1024  # sigma is given at ~1024 px, like the other methods
        self.ecc_iters = ecc_iters
        if thumbnail_size < 1:
            raise ValueError("thumbnail_size must be positive")
        self.thumbnail_size = int(thumbnail_size)
        self.refs = []
        self.size_wh = None

    def _target_size(self, h: int, w: int) -> Tuple[int, int]:
        """(width, height) with the shorter edge = resolution, like AnomalyDINO's Resize(int)."""
        if h <= w:
            return int(self.resolution * w / h), self.resolution
        return self.resolution, int(self.resolution * h / w)

    def _prep(self, image: np.ndarray):
        rgb = cv2.resize(image, self.size_wh, interpolation=cv2.INTER_AREA)
        rgb = rgb.astype(np.float32) / 255.0
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        thumb = cv2.resize(gray, (self.thumbnail_size, self.thumbnail_size), interpolation=cv2.INTER_AREA).ravel()
        return rgb, gray, thumb

    def fit(self, ref_images, category="", dataset="", ref_keys=None):
        with self.timer("fit"):
            self.size_wh = self._target_size(*ref_images[0].shape[:2])
            self.align_stats = {"warped": 0, "rejected": 0, "failed": 0}
            self.refs = [self._prep(img) for img in ref_images]
            if self.align == "orb":
                self.orb = cv2.ORB_create(1000)

    def _align_ecc(self, ref_gray, test_gray) -> Tuple[Optional[np.ndarray], bool]:
        warp = np.eye(3, 3, dtype=np.float32) if self.motion == cv2.MOTION_HOMOGRAPHY \
            else np.eye(2, 3, dtype=np.float32)
        criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, self.ecc_iters, 1e-5)
        try:
            _, warp = cv2.findTransformECC(test_gray, ref_gray, warp, self.motion, criteria, None, 5)
            return warp, True
        except cv2.error:
            return None, False

    def _align_orb(self, ref_gray, test_gray):
        to_u8 = lambda g: (g * 255).astype(np.uint8)
        kp_r, des_r = self.orb.detectAndCompute(to_u8(ref_gray), None)
        kp_t, des_t = self.orb.detectAndCompute(to_u8(test_gray), None)
        if des_r is None or des_t is None or len(kp_r) < 10 or len(kp_t) < 10:
            return None, False
        matches = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(des_r, des_t, k=2)
        good = [m for m, n in (p for p in matches if len(p) == 2) if m.distance < 0.75 * n.distance]
        if len(good) < 10:
            return None, False
        src = np.float32([kp_r[m.queryIdx].pt for m in good])
        dst = np.float32([kp_t[m.trainIdx].pt for m in good])
        H, _ = cv2.findHomography(src, dst, cv2.RANSAC, 3.0)
        return (H, True) if H is not None else (None, False)

    def _warp(self, ref_rgb, ref_gray, test_gray):
        """Returns (warped rgb, warped gray, valid mask) of the reference in the test frame."""
        h, w = test_gray.shape
        ones = np.ones((h, w), np.float32)
        if self.align == "none":
            return ref_rgb, ref_gray, ones > 0
        if self.align == "ecc":
            warp, ok = self._align_ecc(ref_gray, test_gray)
            if not ok:
                self.align_stats["failed"] += 1
                return ref_rgb, ref_gray, ones > 0
            flags = cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP
            fn = cv2.warpPerspective if warp.shape[0] == 3 else cv2.warpAffine
            warped = [fn(x, warp, (w, h), flags=flags) for x in (ref_rgb, ref_gray, ones)]
        else:
            H, ok = self._align_orb(ref_gray, test_gray)
            if not ok:
                self.align_stats["failed"] += 1
                return ref_rgb, ref_gray, ones > 0
            warped = [cv2.warpPerspective(x, H, (w, h), flags=cv2.INTER_LINEAR)
                      for x in (ref_rgb, ref_gray, ones)]
        valid = cv2.erode(warped[2], np.ones((5, 5), np.uint8)) > 0.99
        if self.align_check and ncc(test_gray[valid], warped[1][valid]) <= ncc(test_gray, ref_gray):
            self.align_stats["rejected"] += 1
            return ref_rgb, ref_gray, ones > 0
        self.align_stats["warped"] += 1
        return warped[0], warped[1], valid

    def predict(self, image, key=None):
        rgb, gray, thumb = self._prep(image)
        with self.timer("align"):
            dists = [np.sum((thumb - r[2]) ** 2) for r in self.refs]
            nearest = np.argsort(dists)[: self.n_templates]
            aligned = [self._warp(self.refs[i][0], self.refs[i][1], gray) for i in nearest]
        with self.timer("score"):
            diffs = []
            for ref_rgb, ref_gray, valid in aligned:
                d = self.w_abs * np.abs(rgb - ref_rgb).mean(axis=2)
                d += self.w_ssim * np.clip(1 - ssim_map(gray, ref_gray), 0, 1)
                if self.w_grad > 0:
                    d += self.w_grad * np.abs(gradient_magnitude(gray) - gradient_magnitude(ref_gray))
                d[~valid] = 0.0
                diffs.append(d)
            amap = np.min(diffs, axis=0).astype(np.float32)
            if self.open_size > 1:
                kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (self.open_size, self.open_size))
                amap = cv2.morphologyEx(amap, cv2.MORPH_OPEN, kernel)
            amap = gaussian_filter(amap, sigma=self.sigma)
            score = mean_top1p(amap)
        return score, resize_map(amap, image.shape[:2])

    def model_info(self):
        return {"n_templates_stored": len(self.refs), "align": self.align,
                "n_templates": self.n_templates, "work_size_wh": list(self.size_wh or ()),
                "open_size": self.open_size, "align_check": self.align_check,
                "align_stats": dict(self.align_stats), "thumbnail_size": self.thumbnail_size,
                "w_abs": self.w_abs, "w_ssim": self.w_ssim, "w_grad": self.w_grad}
