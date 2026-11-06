"""MVTec-AD style datasets (VisA after the official 1cls preparation, synthetic data).

Expected layout per category (what spot-diff's ``prepare_data.py --split-type 1cls``
writes to ``VisA_pytorch/1cls``)::

    <root>/<category>/train/good/*.JPG
    <root>/<category>/test/good/*.JPG
    <root>/<category>/test/bad/*.JPG
    <root>/<category>/ground_truth/bad/<stem>.png     (MVTec naming <stem>_mask.png also works)

Data protocol of the project brief:
  * calibration: the first ``n_calib`` (= 20) files of ``train/good`` in sorted order.
    They only set the OK/NG threshold and never enter a memory bank or fit a model;
  * references: chosen with the rule of the official AnomalyDINO code, applied to the
    remaining files: ``pool[seed * k:(seed + 1) * k]`` (k = -1: the whole pool).
    The patched official code saves its choice under ``splits/`` and
    ``scripts/run.py --refs-from`` can reuse those files verbatim.
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
import yaml
from PIL import Image

IMG_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}

MVTEC_OBJECTS = ["bottle", "cable", "capsule", "hazelnut", "metal_nut",
                 "pill", "screw", "toothbrush", "transistor", "zipper"]
MVTEC_TEXTURES = ["carpet", "grid", "leather", "tile", "wood"]
VISA_CATEGORIES = ["candle", "capsules", "cashew", "chewinggum", "fryum", "macaroni1",
                   "macaroni2", "pcb1", "pcb2", "pcb3", "pcb4", "pipe_fryum"]
# The six categories required by the project brief (Section 6.1).
VISA_COURSE = ["candle", "capsules", "cashew", "chewinggum", "fryum", "pipe_fryum"]
N_CALIB = 20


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
    """<cat>/test/<defect>/<stem>.<ext> -> <cat>/ground_truth/<defect>/<stem>[_mask].png (if it exists)."""
    p = Path(image_path)
    gt_dir = p.parents[2] / "ground_truth" / p.parent.name
    for suffix in ("_mask.png", ".png", "_mask.jpg", ".jpg"):
        if (gt_dir / f"{p.stem}{suffix}").exists():
            return str(gt_dir / f"{p.stem}{suffix}")
    return None


def list_categories(root: str) -> List[str]:
    return sorted(p.name for p in Path(root).iterdir() if (p / "train" / "good").is_dir())


def resolve_categories(spec: List[str], data_root: Optional[str] = None) -> List[str]:
    """Category names, a preset from configs/categories.yaml, or ['all'] (every category in data_root)."""
    if spec == ["all"]:
        return list_categories(data_root)
    presets = yaml.safe_load(open(Path(__file__).resolve().parents[1] / "configs" / "categories.yaml"))
    if len(spec) == 1 and spec[0] in presets:
        return presets[spec[0]]
    return list(spec)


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
            test.append(Sample(path, 1, defect_dir.name, find_mask(path)))
    return train_good, test


def split_calibration(train_good: List[str], n_calib: int = N_CALIB) -> Tuple[List[str], List[str]]:
    """(calibration, reference pool): the first `n_calib` files by name, and the rest."""
    files = sorted(train_good, key=lambda p: Path(p).name)
    if len(files) <= n_calib:
        raise ValueError(f"Only {len(files)} training images, need more than n_calib={n_calib}")
    return files[:n_calib], files[n_calib:]


def sample_references(train_good: List[str], shots: int, seed: int,
                      n_calib: int = N_CALIB) -> Tuple[List[str], List[str]]:
    """Returns (references, calibration images).

    References follow the official AnomalyDINO rule on the pool left after removing
    the calibration images: ``pool[seed * shots:(seed + 1) * shots]``, so references
    of different seeds never overlap. shots = -1 uses the whole pool.
    """
    calib, pool = split_calibration(train_good, n_calib)
    if shots < 0:
        return pool, calib
    refs = pool[seed * shots:(seed + 1) * shots]
    if len(refs) < shots:
        raise ValueError(f"Not enough images for {shots}-shot seed {seed}: pool has {len(pool)}")
    return refs, calib


def reference_file(splits_dir: str, category: str, shots: int, seed: int) -> Path:
    """Where the patched official AnomalyDINO writes one reference list."""
    return Path(splits_dir) / f"shot{shots}_seed{seed}" / f"{category}.txt"


def read_name_list(path: Path) -> List[str]:
    return [line.strip() for line in Path(path).read_text().splitlines() if line.strip()]


def load_references(splits_dir: str, data_root: str, category: str, shots: int, seed: int,
                    n_calib: int = N_CALIB) -> Tuple[List[str], List[str]]:
    """References saved by the official AnomalyDINO run (file names, one per line),
    resolved to paths under <data_root>/<category>/train/good. Checks that they are
    disjoint from the calibration images."""
    good_dir = Path(data_root) / category / "train" / "good"
    names = read_name_list(reference_file(splits_dir, category, shots, seed))
    calib, _ = split_calibration(_list_images(good_dir), n_calib)
    calib_names = {Path(p).name for p in calib}
    leaked = calib_names.intersection(names)
    if leaked:
        raise ValueError(f"{category} shot{shots} seed{seed}: references overlap calibration: {sorted(leaked)}")
    refs = [str(good_dir / n) for n in names]
    missing = [r for r in refs if not Path(r).exists()]
    if missing:
        raise FileNotFoundError(f"Reference images not found: {missing[:3]}")
    return refs, calib


def write_split_files(splits_dir: str, data_root: str, categories: List[str], shots_list: List[int],
                      seeds: List[int], n_calib: int = N_CALIB) -> Dict[str, int]:
    """Writes the calibration and reference lists in the same format as the patched
    official code, so that the two can be compared with `diff -r`."""
    out = Path(splits_dir)
    counts = {}
    for category in categories:
        train_good, _ = load_category(data_root, category)
        refs_by_run = {}
        for shots in shots_list:
            for seed in seeds:
                refs, calib = sample_references(train_good, shots, seed, n_calib)
                refs_by_run[(shots, seed)] = refs
        (out / "calibration").mkdir(parents=True, exist_ok=True)
        (out / "calibration" / f"{category}.txt").write_text("".join(Path(p).name + "\n" for p in calib))
        for (shots, seed), refs in refs_by_run.items():
            f = reference_file(splits_dir, category, shots, seed)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("".join(Path(p).name + "\n" for p in refs))
        counts[category] = len(train_good)
    return counts


def relocate(path: str, data_root: Optional[str]) -> str:
    """Maps an image path recorded on another machine onto the local data root.

    Result files store absolute paths (e.g. /home/<user>/data/visa/candle/test/bad/001.JPG).
    If the path does not exist and a data root is given, the trailing
    <category>/<split>/<type>/<file> part is joined with data_root instead. The defect
    folder may be named `anomaly` (official AnomalyDINO preparation, used for the
    published runs) or `bad` (scripts/prepare_visa.py); both spellings are tried.
    """
    if data_root is None or Path(path).exists():
        return path
    parts = Path(str(path).replace("\\", "/")).parts
    for i in range(len(parts) - 1, 0, -1):
        if parts[i] in ("test", "train", "ground_truth") and i >= 1:
            tail = list(parts[i - 1:])
            kinds = [tail[2]] if len(tail) < 4 or tail[2] not in ("bad", "anomaly") \
                else [tail[2], "anomaly" if tail[2] == "bad" else "bad"]
            for kind in kinds:
                candidate = Path(data_root, *tail[:2], kind, *tail[3:]) if len(tail) >= 4 \
                    else Path(data_root, *tail)
                if candidate.exists():
                    return str(candidate)
    return path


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
