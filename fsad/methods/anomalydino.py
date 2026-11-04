"""Part 2a: AnomalyDINO (Damm et al., WACV 2025) re-implemented in the shared pipeline.

Defaults follow the official code (github.com/dammsi/AnomalyDINO):
  * DINOv2 ViT-S/14, smaller image edge resized to 448 (bicubic), ImageNet norm,
    crop to a multiple of the patch size, last-layer normalised patch tokens;
  * memory bank of reference patches, optionally augmented with 8 rotations
    (0, 45, ..., 315 degrees);
  * zero-shot PCA background masking of test patches (first principal component
    > 10, polarity checked on the image centre, then 3x3 dilation + closing applied,
    like the official code, to the flattened patch column);
  * rotations use reflect-101 borders (cv2.BORDER_DEFAULT) like the official code;
  * nearest-neighbour cosine distance per test patch, image score = mean of the
    top-1% patch distances, anomaly map = bilinear upsampling to the input size
    followed by a Gaussian blur with sigma = 4.

The official repository should still be run for the required reproduction numbers
(see README); this module lets Part 1/2/3 share the same data split and metrics.
"""
import os
from typing import Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from scipy.ndimage import gaussian_filter
from sklearn.decomposition import PCA

from fsad.methods.base import AnomalyDetector, mean_top1p

IMAGENET_MEAN = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
IMAGENET_STD = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
ROTATION_ANGLES = (0, 45, 90, 135, 180, 225, 270, 315)

# Per-category defaults of the official code (get_dataset_info).
MVTEC_MASKING = {"capsule", "hazelnut", "pill", "screw", "toothbrush"}
MVTEC_ROTATION_INFORMED = {"hazelnut", "screw"}


def default_preprocess(preprocess: str, dataset: str, category: str) -> Tuple[bool, bool]:
    """Returns (masking, rotation) for a category, mirroring the official presets."""
    dataset = dataset.lower()
    if dataset == "mvtec":
        masking, rot_informed = category in MVTEC_MASKING, category in MVTEC_ROTATION_INFORMED
    elif dataset == "visa":
        masking, rot_informed = True, False
    else:  # custom data: the official code uses "agnostic_no_mask"
        masking, rot_informed = False, True
    presets = {
        "agnostic": (masking, True),
        "informed": (masking, rot_informed),
        "masking_only": (masking, False),
        "agnostic_no_mask": (False, True),
        "informed_no_mask": (False, rot_informed),
        "none": (False, False),
    }
    if preprocess not in presets:
        raise ValueError(f"Unknown preprocess '{preprocess}', choose from {list(presets)}")
    return presets[preprocess]


def rotate_image(image: np.ndarray, angle: float) -> np.ndarray:
    if angle == 0:
        return image
    h, w = image.shape[:2]
    rot = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    # Same border handling as the official code (cv2.BORDER_DEFAULT = reflect-101).
    return cv2.warpAffine(image, rot, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_DEFAULT)


class AnomalyDINO(AnomalyDetector):
    name = "anomalydino"

    def __init__(self, device: str = "auto", backbone: str = "dinov2_vits14",
                 resolution: int = 448, preprocess: str = "agnostic",
                 masking: Optional[bool] = None, rotation: Optional[bool] = None,
                 mask_ref_images: bool = False, layers: Optional[Sequence[int]] = None,
                 knn_k: int = 1, half: bool = False, hub_repo: str = "facebookresearch/dinov2",
                 bank_chunk: int = 32768, sigma: float = 4.0, cache: bool = True,
                 mask_morph: str = "official"):
        super().__init__(device)
        self.backbone_name, self.resolution, self.preprocess = backbone, resolution, preprocess
        self.masking_override, self.rotation_override = masking, rotation
        self.mask_ref_images, self.layers, self.knn_k = mask_ref_images, layers, knn_k
        self.half = half and self.device.type == "cuda"
        self.bank_chunk, self.sigma, self.use_cache = bank_chunk, sigma, cache
        assert mask_morph in ("official", "2d")
        self.mask_morph = mask_morph
        self.cache: Dict = {}

        source = "local" if os.path.isdir(hub_repo) else "github"
        self.model = torch.hub.load(hub_repo, backbone, source=source).eval().to(self.device)
        if self.half:
            self.model = self.model.half()
        self.patch_size = self.model.patch_size

    # ------------------------------------------------------------------ features
    def _prepare(self, image: np.ndarray) -> Tuple[torch.Tensor, Tuple[int, int]]:
        h, w = image.shape[:2]
        if h <= w:  # same rounding as torchvision.transforms.Resize(int)
            new_h, new_w = self.resolution, int(self.resolution * w / h)
        else:
            new_h, new_w = int(self.resolution * h / w), self.resolution
        img = np.asarray(Image.fromarray(image).resize((new_w, new_h), Image.BICUBIC))
        x = torch.from_numpy(img.copy()).permute(2, 0, 1).float() / 255.0
        x = (x - IMAGENET_MEAN) / IMAGENET_STD
        ch, cw = new_h - new_h % self.patch_size, new_w - new_w % self.patch_size
        return x[:, :ch, :cw], (ch // self.patch_size, cw // self.patch_size)

    @torch.no_grad()
    def _extract(self, image: np.ndarray):
        """Returns (kNN features (N, C) float32 on CPU, raw last-layer features, grid)."""
        x, grid = self._prepare(image)
        x = x[None].to(self.device)
        if self.half:
            x = x.half()
        n = 1 if not self.layers else list(self.layers)
        outs = self.model.get_intermediate_layers(x, n=n, norm=True)
        outs = [o[0].float().cpu() for o in outs]
        last = outs[-1]
        if len(outs) == 1:
            feats = last
        else:  # multi-layer fusion (Part 3, direction A): concat per-layer normalised tokens
            feats = torch.cat([F.normalize(o, dim=-1) for o in outs], dim=-1)
        return feats, last, grid

    def _features(self, image: np.ndarray, key: Optional[str], angle: float = 0):
        """Cached per (image, angle). On a cache hit the extraction time measured the
        first time is replayed, so per-image inference time always includes it."""
        cache_key = (key, angle)
        if self.use_cache and key is not None and cache_key in self.cache:
            out, seconds = self.cache[cache_key]
            self.timer.add("extract", seconds)
            return out
        with self.timer("extract"):
            out = self._extract(rotate_image(image, angle))
        if self.use_cache and key is not None:
            self.cache[cache_key] = (out, self.timer.last("extract"))
        return out

    def background_mask(self, raw_feats: torch.Tensor, grid: Tuple[int, int], threshold: float = 10.0) -> np.ndarray:
        """Zero-shot foreground mask from the first PCA component of patch tokens.

        mask_morph="official" reproduces the official code exactly: dilation and closing
        run on the flattened (N, 1) patch column, i.e. only along the raster order
        (horizontal neighbours, wrapping at row ends). "2d" applies them on the patch grid.
        """
        pc = PCA(n_components=1, svd_solver="randomized", random_state=0).fit_transform(raw_feats.numpy())
        mask = pc > threshold
        gh, gw = grid
        centre = mask.reshape(grid)[int(gh * 0.2):int(gh * 0.8), int(gw * 0.2):int(gw * 0.8)]
        if centre.sum() <= centre.size * 0.35:  # PCA sign is arbitrary: flip if centre is "background"
            mask = -pc > threshold
        if self.mask_morph == "2d":
            mask = mask.reshape(grid)
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.dilate(mask.astype(np.uint8), kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        return mask.astype(bool).ravel()

    # --------------------------------------------------------------- fit / predict
    def fit(self, ref_images, category="", dataset="", ref_keys=None):
        masking, rotation = default_preprocess(self.preprocess, dataset, category)
        self.masking = masking if self.masking_override is None else self.masking_override
        self.rotation = rotation if self.rotation_override is None else self.rotation_override
        angles = ROTATION_ANGLES if self.rotation else (0,)
        ref_keys = ref_keys or [None] * len(ref_images)

        bank = []
        with self.timer("fit"):
            for img, key in zip(ref_images, ref_keys):
                for angle in angles:
                    feats, raw, grid = self._features(img, key, angle)
                    if self.masking and self.mask_ref_images:
                        feats = feats[torch.from_numpy(self.background_mask(raw, grid))]
                    bank.append(feats)
            self.bank = F.normalize(torch.cat(bank), dim=-1).to(self.device)

    @torch.no_grad()
    def _knn_distance(self, query: torch.Tensor) -> torch.Tensor:
        """Cosine distance (1 - cos) of each query patch to its k nearest bank patches."""
        q = F.normalize(query.to(self.device), dim=-1)
        best = None
        for start in range(0, self.bank.shape[0], self.bank_chunk):
            sims = q @ self.bank[start:start + self.bank_chunk].T
            top = sims.topk(min(self.knn_k, sims.shape[1]), dim=1).values
            best = top if best is None else torch.cat([best, top], 1).topk(self.knn_k, dim=1).values
        return (1 - best.mean(dim=1)).float().cpu()

    def predict(self, image, key=None):
        feats, raw, grid = self._features(image, key)
        with self.timer("score"):
            dist = self._knn_distance(feats).numpy()
            if self.masking:
                dist[~self.background_mask(raw, grid)] = 0.0
            score = mean_top1p(dist)
            h, w = image.shape[:2]
            amap = cv2.resize(dist.reshape(grid).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
            amap = gaussian_filter(amap, sigma=self.sigma)
        return score, amap

    def clear_cache(self):
        self.cache.clear()

    def model_info(self):
        n, c = self.bank.shape if hasattr(self, "bank") else (0, 0)
        return {"backbone": self.backbone_name, "resolution": self.resolution,
                "masking": bool(getattr(self, "masking", False)), "mask_morph": self.mask_morph,
                "rotation": bool(getattr(self, "rotation", False)),
                "bank_patches": int(n), "feature_dim": int(c),
                "bank_mb": float(n * c * 4 / 2**20)}
