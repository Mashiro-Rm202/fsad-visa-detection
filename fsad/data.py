"""MVTec-AD style datasets (MVTec AD, converted VisA, the wild inspection set).

Expected layout per category::

    <root>/<category>/train/good/*.png
    <root>/<category>/test/good/*.png
    <root>/<category>/test/<defect_type>/*.png
    <root>/<category>/ground_truth/<defect_type>/<stem>_mask.png
"""
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image

IMG_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}

MVTEC_OBJECTS = ["bottle", "cable", "capsule", "hazelnut", "metal_nut",
                 "pill", "screw", "toothbrush", "transistor", "zipper"]
MVTEC_TEXTURES = ["carpet", "grid", "leather", "tile", "wood"]
VISA_CATEGORIES = ["candle", "capsules", "cashew", "chewinggum", "fryum", "macaroni1",
                   "macaroni2", "pcb1", "pcb2", "pcb3", "pcb4", "pipe_fryum"]
COURSE_CATEGORIES = ["candle", "capsules", "cashew", "chewinggum", "fryum", "pipe_fryum"]
PROTOCOL = "visa6-sorted20-official-reference-selection-v1"


@dataclass
class Sample:
    path: str
    label: int                 # 0 = normal, 1 = anomalous
    defect_type: str
    mask_path: Optional[str]   # None for normal images


def _list_images(folder: Path) -> List[str]:
    if not folder.is_dir():
        return []
    return sorted(str(p) for p in folder.iterdir() if p.suffix.lower() in IMG_EXTS)


def find_mask(image_path: str) -> Optional[str]:
    """<cat>/test/<defect>/<stem>.png -> <cat>/ground_truth/<defect>/<stem>_mask.png (if it exists)."""
    p = Path(image_path)
    gt_dir = p.parents[2] / "ground_truth" / p.parent.name
    for suffix in ("_mask.png", ".png", "_mask.jpg", ".jpg"):
        if (gt_dir / f"{p.stem}{suffix}").exists():
            return str(gt_dir / f"{p.stem}{suffix}")
    return None


def list_categories(root: str) -> List[str]:
    return sorted(p.name for p in Path(root).iterdir() if (p / "train" / "good").is_dir())


def load_category(root: str, category: str) -> Tuple[List[str], List[Sample]]:
    """Returns (train_good_paths, test_samples) for one category."""
    cat_dir = Path(root) / category
    train_good = _list_images(cat_dir / "train" / "good")
    if not train_good:
        raise FileNotFoundError(f"No training images in {cat_dir / 'train' / 'good'}")

    test = []
    for defect_dir in sorted(p for p in (cat_dir / "test").iterdir() if p.is_dir()):
        for path in _list_images(defect_dir):
            if defect_dir.name == "good":
                test.append(Sample(path, 0, "good", None))
                continue
            mask = find_mask(path)
            if mask is None:
                raise FileNotFoundError(f"Missing ground-truth mask for {path}")
            test.append(Sample(path, 1, defect_dir.name, mask))
    return train_good, test


def sample_references(train_good: List[str], shots: int, seed: int,
                      n_val: int) -> Tuple[List[str], List[str]]:
    """Reserve sorted calibration files, then use official seed*k:(seed+1)*k.

    Calibration is fixed across shots/seeds and never enters the memory bank.
    shots=-1 is an explicitly labelled full-normal optional extension.
    """
    if seed < 0 or n_val < 0:
        raise ValueError("seed and n_val must be nonnegative")
    pool = sorted(train_good)
    if len(pool) <= n_val:
        raise ValueError(f"Need more than {n_val} normal training images, got {len(pool)}")
    val, rest = pool[:n_val], pool[n_val:]
    if shots > 0 and len(rest) < (seed + 1) * shots:
        raise ValueError("Not enough reference images for the official seed/shot selection")
    refs = rest if shots < 0 else rest[seed * shots:(seed + 1) * shots]
    return refs, val


def load_image(path: str) -> np.ndarray:
    """RGB uint8 array (grayscale MVTec categories are expanded to 3 channels)."""
    return np.array(Image.open(path).convert("RGB"))


def load_mask(sample: Sample, shape_hw: Tuple[int, int]) -> np.ndarray:
    """Boolean ground-truth mask; all-False for normal images or missing masks."""
    if sample.mask_path is None:
        return np.zeros(shape_hw, dtype=bool)
    mask = np.asarray(Image.open(sample.mask_path).convert("L"))
    if mask.shape != tuple(shape_hw):
        mask = cv2.resize(mask, (shape_hw[1], shape_hw[0]), interpolation=cv2.INTER_NEAREST)
    return mask > 0


def resize_map(amap: np.ndarray, shape_hw: Tuple[int, int]) -> np.ndarray:
    if amap.shape == tuple(shape_hw):
        return amap.astype(np.float32)
    return cv2.resize(amap.astype(np.float32), (shape_hw[1], shape_hw[0]),
                      interpolation=cv2.INTER_LINEAR)
