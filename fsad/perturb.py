"""Fixed test-image perturbations for the robustness experiment (round 3, workflow step 17).

Only TEST images are perturbed; references and the 20 calibration images stay clean,
so the OK/NG threshold is exactly the clean one (it is never re-calibrated on
perturbed data). Each perturbation has ONE severity, fixed before any result was seen
(docs/round3_plan.md); nothing here is tuned.

Perturbations act on the original image, like a change of the camera or the scene.
Strengths that depend on the image scale are given at the 448 px model input and
converted with s = shorter_side / 448, so they mean the same on every category:

  brightness  global intensity x 0.7 (30 % darker lighting)
  blur        Gaussian blur, sigma = 2 px at 448 (sigma = 2 s on the original)
  noise       additive Gaussian noise, sigma = 0.08 (x255) per original pixel;
              per-image seed from category + file name (machine-independent).
              Downscaling to 448 attenuates it, as it would for real sensor noise.
  jpeg        JPEG re-encoding at quality 30
  rotate      rotation by 5 degrees about the centre (part/camera misplacement),
              reflect-101 border. The ground-truth mask is warped with the same
              matrix and border (nearest neighbour), so mask and image stay aligned.

`apply(image, name, key)` returns the perturbed RGB uint8 image;
`apply_mask(mask, name)` the matching boolean mask (identity unless geometric).
"""
import zlib
from pathlib import Path
from typing import Dict

import cv2
import numpy as np

MODEL_SIZE = 448

PERTURBATIONS: Dict[str, Dict] = {
    "brightness": {"factor": 0.7},
    "blur": {"sigma_at_448": 2.0},
    "noise": {"sigma": 0.08},
    "jpeg": {"quality": 30},
    "rotate": {"degrees": 5.0},
}
GEOMETRIC = {"rotate"}


def _check(name: str) -> Dict:
    if name not in PERTURBATIONS:
        raise ValueError(f"Unknown perturbation '{name}', choose from {sorted(PERTURBATIONS)}")
    return PERTURBATIONS[name]


def image_seed(key: str) -> int:
    """Seed from <category>/<file name>, independent of the machine and of the defect
    folder name (test/bad or test/anomaly)."""
    parts = Path(str(key).replace("\\", "/")).parts
    category = parts[-4] if len(parts) >= 4 else ""
    return zlib.crc32(f"{category}/{parts[-1]}".encode())


def _rotation_matrix(h: int, w: int, degrees: float) -> np.ndarray:
    return cv2.getRotationMatrix2D((w / 2, h / 2), degrees, 1.0)


def apply(image: np.ndarray, name: str, key: str = "") -> np.ndarray:
    p = _check(name)
    h, w = image.shape[:2]
    if name == "brightness":
        return np.clip(image.astype(np.float32) * p["factor"] + 0.5, 0, 255).astype(np.uint8)
    if name == "blur":
        sigma = p["sigma_at_448"] * min(h, w) / MODEL_SIZE
        return cv2.GaussianBlur(image, (0, 0), sigmaX=sigma, sigmaY=sigma, borderType=cv2.BORDER_REFLECT_101)
    if name == "noise":
        rng = np.random.default_rng(image_seed(key))
        noisy = image.astype(np.float32) + rng.normal(0.0, p["sigma"] * 255.0, image.shape).astype(np.float32)
        return np.clip(np.rint(noisy), 0, 255).astype(np.uint8)
    if name == "jpeg":
        ok, buf = cv2.imencode(".jpg", cv2.cvtColor(image, cv2.COLOR_RGB2BGR),
                               [cv2.IMWRITE_JPEG_QUALITY, int(p["quality"])])
        assert ok
        return cv2.cvtColor(cv2.imdecode(buf, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    if name == "rotate":
        return cv2.warpAffine(image, _rotation_matrix(h, w, p["degrees"]), (w, h),
                              flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    raise AssertionError(name)


def apply_mask(mask: np.ndarray, name: str) -> np.ndarray:
    """Ground-truth mask matching apply(): unchanged for photometric perturbations."""
    p = _check(name)
    if name not in GEOMETRIC:
        return mask
    h, w = mask.shape[:2]
    warped = cv2.warpAffine(mask.astype(np.uint8), _rotation_matrix(h, w, p["degrees"]), (w, h),
                            flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REFLECT_101)
    return warped > 0


def describe(name: str) -> Dict:
    return {"name": name, **_check(name), "geometric": name in GEOMETRIC}
