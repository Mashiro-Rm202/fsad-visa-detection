"""Check reproduction-sensitive PCA morphology and rotations against upstream."""
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "third_party/AnomalyDINO"))
from fsad.methods.anomalydino import AnomalyDINO, rotate_image
from src.backbones import DINOv2Wrapper
from src.utils import rotate_image as official_rotate


def main():
    wrapper = DINOv2Wrapper.__new__(DINOv2Wrapper)
    rng = np.random.default_rng(7)
    image = rng.integers(0, 256, (80, 96, 3), dtype=np.uint8)
    for angle in (0, 45, 90, 135, 180, 225, 270, 315):
        assert np.array_equal(rotate_image(image, angle), official_rotate(image, angle))
    for grid in ((16, 20), (32, 48)):
        feats = rng.normal(0, 20, (grid[0] * grid[1], 48)).astype(np.float32)
        np.random.seed(0)
        expected = wrapper.compute_background_mask(feats, grid, masking_type=True)
        actual = AnomalyDINO.background_mask(torch.from_numpy(feats), grid)
        assert np.array_equal(actual, expected), grid
    print("upstream rotation/PCA reproduction tests passed")


if __name__ == "__main__":
    main()
