"""AnomalyDINO (Damm et al., WACV 2025) re-implemented in the shared pipeline.

Part 2 (defaults) follows the official code (github.com/dammsi/AnomalyDINO):
  * DINOv2 ViT-S/14, smaller image edge resized to 448 (bicubic), ImageNet norm,
    crop to a multiple of the patch size, last-layer normalised patch tokens;
  * memory bank of reference patches, optionally augmented with 8 rotations
    (0, 45, ..., 315 degrees, reflect-101 borders like cv2.BORDER_DEFAULT);
  * zero-shot PCA background masking of test patches (first principal component
    > 10, polarity checked on the image centre, then 3x3 dilation + closing applied,
    like the official code, to the flattened patch column);
  * nearest-neighbour cosine distance per test patch, image score = mean of the
    top-1% patch distances, anomaly map = bilinear upsampling to the input size
    followed by a Gaussian blur with sigma = 4.
With the defaults it reproduces the official scores exactly (checked on synthetic
data with an identical backbone), so Part 3 variants differ from Part 2 only by
the switches below.

Part 3 switches (all off by default; pass with --opt, give each run a --tag):
  Direction A, multi-scale features
    layers=[8,11]          concatenate L2-normalised tokens of these blocks (0-based;
                           ViT-S has 12). The mask always uses the last block.
    resolutions=[448,672]  one memory bank per input resolution; patch-distance maps
                           are upsampled to the image size and fused (ms_fuse=mean|max),
                           image score = fusion of the per-resolution top-1% scores.
  Direction B, background suppression
    mask_source=reference  fit the PCA once on the reference patches (instead of on
                           every image), fix its polarity on the references and apply
                           it to every test image: one stable foreground model per
                           product instead of a per-image decomposition that a defect
                           or a background change can flip.
    mask_threshold=otsu    with mask_source=reference: Otsu threshold on the
                           reference projections instead of the fixed 10.
    mask_ref_images=true   also drop background patches from the memory bank.
    mask_min_fg=0.1        if a mask keeps less than this fraction of patches, treat
                           it as a masking failure and do not mask that image.
  Follow-ups of direction A (round 2)
    score_agg=max|topk     image score from the patch distances: max, or mean of the
                           `score_topk` largest (default top1p = mean of the top 1%, official).
                           Targets defects that are localised but covered by too few patches.
    extra_res_rotation=false  build the memory banks of the 2nd+ resolution without the 8
                           rotations (8x smaller bank, cheaper kNN); the 448 bank keeps them.
    coreset=0.1            keep this fraction of every memory bank, chosen by greedy k-centre
                           selection on randomly projected features (PatchCore-style coreset;
                           direction E). Cuts kNN time and bank memory.
    coreset_method=random  control for the coreset (round 3): keep the same number of
                           patches drawn uniformly at random (fixed seed 0) instead of
                           greedy k-centre, to separate "which patches" from "fewer patches".
"""
import os
from typing import Dict, List, Optional, Sequence, Tuple, Union

import cv2
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from scipy.ndimage import gaussian_filter
from sklearn.decomposition import PCA

from fsad import settings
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


def otsu_threshold(values: np.ndarray, bins: int = 256) -> float:
    """Threshold maximising the between-class variance of a 1-D sample."""
    hist, edges = np.histogram(values, bins=bins)
    centres = (edges[:-1] + edges[1:]) / 2
    w0 = np.cumsum(hist)
    w1 = w0[-1] - w0
    m0 = np.cumsum(hist * centres) / np.maximum(w0, 1)
    m1 = (np.sum(hist * centres) - np.cumsum(hist * centres)) / np.maximum(w1, 1)
    return float(centres[np.argmax(w0 * w1 * (m0 - m1) ** 2)])


def centre_fraction(mask: np.ndarray, grid: Tuple[int, int], border: float = 0.2) -> Tuple[int, int]:
    """(kept, total) patches of the central crop, as in the official polarity test."""
    gh, gw = grid
    centre = mask.reshape(grid)[int(gh * border):int(gh * (1 - border)), int(gw * border):int(gw * (1 - border))]
    return int(centre.sum()), int(centre.size)


class AnomalyDINO(AnomalyDetector):
    name = "anomalydino"

    def __init__(self, device: str = "auto", backbone: str = "dinov2_vits14",
                 resolution: int = 448, preprocess: str = "agnostic",
                 masking: Optional[bool] = None, rotation: Optional[bool] = None,
                 mask_ref_images: bool = False, layers: Optional[Sequence[int]] = None,
                 knn_k: int = 1, half: bool = False, hub_repo: Optional[str] = None,
                 bank_chunk: int = 32768, sigma: float = 4.0, cache: bool = True,
                 mask_morph: str = "official", resolutions: Optional[Sequence[int]] = None,
                 ms_fuse: str = "mean", mask_source: str = "image",
                 mask_threshold: Union[float, str] = 10.0, mask_min_fg: float = 0.0,
                 score_agg: str = "top1p", score_topk: int = 3, extra_res_rotation: bool = True,
                 coreset: float = 1.0, coreset_dim: int = 128, coreset_method: str = "kcenter"):
        super().__init__(device)
        self.backbone_name, self.preprocess = backbone, preprocess
        self.resolutions = [int(r) for r in resolutions] if resolutions else [int(resolution)]
        self.masking_override, self.rotation_override = masking, rotation
        self.mask_ref_images, self.layers, self.knn_k = mask_ref_images, layers, knn_k
        self.half = half and self.device.type == "cuda"
        self.bank_chunk, self.sigma, self.use_cache = bank_chunk, sigma, cache
        assert mask_morph in ("official", "2d")
        assert ms_fuse in ("mean", "max")
        assert mask_source in ("image", "reference")
        assert mask_threshold == "otsu" or isinstance(mask_threshold, (int, float))
        assert not (mask_threshold == "otsu" and mask_source == "image"), "otsu needs mask_source=reference"
        self.mask_morph, self.ms_fuse = mask_morph, ms_fuse
        self.mask_source, self.mask_threshold, self.mask_min_fg = mask_source, mask_threshold, mask_min_fg
        assert score_agg in ("top1p", "max", "topk")
        self.score_agg, self.score_topk, self.extra_res_rotation = score_agg, int(score_topk), extra_res_rotation
        assert 0 < coreset <= 1
        self.coreset, self.coreset_dim = float(coreset), int(coreset_dim)
        assert coreset_method in ("kcenter", "random")
        self.coreset_method = coreset_method
        self.cache: Dict = {}

        hub_repo = os.path.expanduser(hub_repo or settings.DINOV2_HUB)  # FSAD_DINOV2_HUB or GitHub
        source = "local" if os.path.isdir(hub_repo) else "github"
        self.model = torch.hub.load(hub_repo, backbone, source=source).eval().to(self.device)
        if self.half:
            self.model = self.model.half()
        self.patch_size = self.model.patch_size
        self.n_blocks = getattr(self.model, "n_blocks", None) or len(self.model.blocks)

    # ------------------------------------------------------------------ features
    def _prepare(self, image: np.ndarray, resolution: int) -> Tuple[torch.Tensor, Tuple[int, int]]:
        h, w = image.shape[:2]
        if h <= w:  # same rounding as torchvision.transforms.Resize(int)
            new_h, new_w = resolution, int(resolution * w / h)
        else:
            new_h, new_w = int(resolution * h / w), resolution
        img = np.asarray(Image.fromarray(image).resize((new_w, new_h), Image.BICUBIC))
        x = torch.from_numpy(img.copy()).permute(2, 0, 1).float() / 255.0
        x = (x - IMAGENET_MEAN) / IMAGENET_STD
        ch, cw = new_h - new_h % self.patch_size, new_w - new_w % self.patch_size
        return x[:, :ch, :cw], (ch // self.patch_size, cw // self.patch_size)

    @torch.no_grad()
    def _extract(self, image: np.ndarray, resolution: int):
        """Returns (kNN features (N, C) float32 on CPU, raw last-block features, grid)."""
        x, grid = self._prepare(image, resolution)
        x = x[None].to(self.device)
        if self.half:
            x = x.half()
        if not self.layers:
            last = self.model.get_intermediate_layers(x, n=1, norm=True)[0][0].float().cpu()
            return last, last, grid
        # Multi-layer fusion (Part 3, direction A). The last block is always extracted
        # because the background mask is defined on it.
        blocks = sorted(set(int(b) for b in self.layers) | {self.n_blocks - 1})
        outs = self.model.get_intermediate_layers(x, n=blocks, norm=True)
        outs = {b: o[0].float().cpu() for b, o in zip(blocks, outs)}
        feats = torch.cat([F.normalize(outs[int(b)], dim=-1) for b in self.layers], dim=-1)
        return feats, outs[self.n_blocks - 1], grid

    def _features(self, image: np.ndarray, key: Optional[str], angle: float = 0, resolution: int = 448):
        """Cached per (image, angle, resolution). On a cache hit the extraction time measured
        the first time is replayed, so per-image inference time always includes it."""
        cache_key = (key, angle, resolution)
        if self.use_cache and key is not None and cache_key in self.cache:
            out, seconds = self.cache[cache_key]
            self.timer.add("extract", seconds)
            return out
        with self.timer("extract"):
            out = self._extract(rotate_image(image, angle), resolution)
        if self.use_cache and key is not None:
            self.cache[cache_key] = (out, self.timer.last("extract"))
        return out

    def _morph(self, mask: np.ndarray, grid: Tuple[int, int]) -> np.ndarray:
        """3x3 dilation + closing. mask_morph="official" reproduces the official code exactly:
        it runs on the flattened (N, 1) patch column, i.e. only along the raster order
        (horizontal neighbours, wrapping at row ends); "2d" uses the patch grid."""
        mask = mask.reshape(-1, 1) if self.mask_morph == "official" else mask.reshape(grid)
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.dilate(mask.astype(np.uint8), kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        return mask.astype(bool).ravel()

    def _check_fg(self, mask: np.ndarray) -> np.ndarray:
        """mask_min_fg: a mask that keeps almost nothing is a masking failure -> no mask."""
        if self.mask_min_fg > 0 and mask.mean() < self.mask_min_fg:
            self.mask_fallbacks += 1
            return np.ones_like(mask)
        return mask

    def background_mask(self, raw_feats: torch.Tensor, grid: Tuple[int, int], resolution: int = 448) -> np.ndarray:
        """Zero-shot foreground mask (True = keep) from the first PCA component of patch tokens."""
        if self.mask_source == "reference":
            pca, sign, thr = self.ref_pca[resolution]
            proj = sign * pca.transform(raw_feats.numpy())[:, 0]
            return self._check_fg(self._morph(proj > thr, grid))
        pc = PCA(n_components=1, svd_solver="randomized", random_state=0).fit_transform(raw_feats.numpy())
        mask = pc > self.mask_threshold
        kept, total = centre_fraction(mask, grid)
        if kept <= total * 0.35:  # PCA sign is arbitrary: flip if centre is "background"
            mask = -pc > self.mask_threshold
        return self._check_fg(self._morph(mask, grid))

    def _fit_reference_pca(self, raws: List[torch.Tensor], grids: List[Tuple[int, int]]):
        """Direction B: one PCA per product, fitted on the (unrotated) reference patches.
        Polarity: the side that covers the image centre in most references; threshold:
        the official 10 or Otsu on the reference projections."""
        pca = PCA(n_components=1, svd_solver="randomized", random_state=0).fit(torch.cat(raws).numpy())
        projs = [pca.transform(r.numpy())[:, 0] for r in raws]
        allp = np.concatenate(projs)
        thr = otsu_threshold(allp) if self.mask_threshold == "otsu" else float(self.mask_threshold)
        kept = sum(centre_fraction(p > thr, g)[0] for p, g in zip(projs, grids))
        total = sum(centre_fraction(p > thr, g)[1] for p, g in zip(projs, grids))
        sign = 1.0
        if kept <= total * 0.35:
            sign, thr = -1.0, (-thr if self.mask_threshold == "otsu" else thr)
        return pca, sign, thr

    # --------------------------------------------------------------- fit / predict
    def fit(self, ref_images, category="", dataset="", ref_keys=None):
        masking, rotation = default_preprocess(self.preprocess, dataset, category)
        self.masking = masking if self.masking_override is None else self.masking_override
        self.rotation = rotation if self.rotation_override is None else self.rotation_override
        angles = ROTATION_ANGLES if self.rotation else (0,)
        ref_keys = ref_keys or [None] * len(ref_images)
        self.mask_fallbacks = 0

        self.banks, self.ref_pca = {}, {}
        with self.timer("fit"):
            for res in self.resolutions:
                if self.masking and self.mask_source == "reference":
                    first = [self._features(img, key, 0, res) for img, key in zip(ref_images, ref_keys)]
                    self.ref_pca[res] = self._fit_reference_pca([f[1] for f in first], [f[2] for f in first])
                bank = []
                res_angles = angles if (res == self.resolutions[0] or self.extra_res_rotation) else (0,)
                for img, key in zip(ref_images, ref_keys):
                    for angle in res_angles:
                        feats, raw, grid = self._features(img, key, angle, res)
                        if self.masking and self.mask_ref_images:
                            feats = feats[torch.from_numpy(self.background_mask(raw, grid, res))]
                        bank.append(feats)
                self.banks[res] = F.normalize(torch.cat(bank), dim=-1).to(self.device)
                if self.coreset < 1:
                    self.banks[res] = self.banks[res][self._coreset_indices(self.banks[res])]
        self.bank = self.banks[self.resolutions[0]]

    @torch.no_grad()
    def _coreset_indices(self, bank: torch.Tensor) -> torch.Tensor:
        """Greedy k-centre (farthest-point) selection of round(coreset * N) patches.
        Distances are computed on a fixed Gaussian random projection to coreset_dim
        dimensions (Johnson-Lindenstrauss), as in PatchCore; deterministic (seed 0).
        coreset_method="random": the same number of patches, uniformly at random (seed 0)."""
        n = bank.shape[0]
        m = max(1, int(round(self.coreset * n)))
        g = torch.Generator(device="cpu").manual_seed(0)
        if self.coreset_method == "random":
            return torch.randperm(n, generator=g)[:m].sort().values.to(bank.device)
        proj = torch.randn(bank.shape[1], self.coreset_dim, generator=g).to(bank) / self.coreset_dim ** 0.5
        z = bank.float() @ proj.float()
        chosen = torch.empty(m, dtype=torch.long, device=bank.device)
        chosen[0] = 0
        dist = torch.linalg.norm(z - z[0], dim=1)
        for i in range(1, m):
            chosen[i] = torch.argmax(dist)
            dist = torch.minimum(dist, torch.linalg.norm(z - z[chosen[i]], dim=1))
        return chosen

    @torch.no_grad()
    def _knn_distance(self, query: torch.Tensor, bank: Optional[torch.Tensor] = None) -> torch.Tensor:
        """Cosine distance (1 - cos) of each query patch to its k nearest bank patches."""
        bank = self.bank if bank is None else bank
        q = F.normalize(query.to(self.device), dim=-1)
        best = None
        for start in range(0, bank.shape[0], self.bank_chunk):
            sims = q @ bank[start:start + self.bank_chunk].T
            top = sims.topk(min(self.knn_k, sims.shape[1]), dim=1).values
            best = top if best is None else torch.cat([best, top], 1).topk(self.knn_k, dim=1).values
        return (1 - best.mean(dim=1)).float().cpu()

    def predict(self, image, key=None):
        h, w = image.shape[:2]
        n_before = len(self.timer.records["extract"])
        feats = {res: self._features(image, key, 0, res) for res in self.resolutions}
        self.timer.merge_last("extract", len(self.timer.records["extract"]) - n_before)  # one record per image
        scores, maps = [], []
        with self.timer("score"):
            for res in self.resolutions:
                f, raw, grid = feats[res]
                dist = self._knn_distance(f, self.banks[res]).numpy()
                if self.masking:
                    dist[~self.background_mask(raw, grid, res)] = 0.0
                scores.append(self._aggregate(dist))
                maps.append(cv2.resize(dist.reshape(grid).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR))
            fuse = np.mean if self.ms_fuse == "mean" else np.max
            score = float(fuse(scores))
            amap = maps[0] if len(maps) == 1 else fuse(np.stack(maps), axis=0)
            amap = gaussian_filter(amap, sigma=self.sigma)
        return score, amap

    def _aggregate(self, dist: np.ndarray) -> float:
        """Image score from patch distances (masked patches are 0 and never selected)."""
        if self.score_agg == "max":
            return float(dist.max())
        if self.score_agg == "topk":
            return float(np.sort(dist.ravel())[-self.score_topk:].mean())
        return mean_top1p(dist)

    def clear_cache(self):
        self.cache.clear()

    def model_info(self):
        banks = getattr(self, "banks", {})
        n = int(sum(b.shape[0] for b in banks.values()))
        c = int(next(iter(banks.values())).shape[1]) if banks else 0
        res = self.resolutions[0] if len(self.resolutions) == 1 else self.resolutions
        return {"backbone": self.backbone_name, "resolution": res, "layers": self.layers,
                "masking": bool(getattr(self, "masking", False)), "mask_morph": self.mask_morph,
                "mask_source": self.mask_source, "mask_threshold": self.mask_threshold,
                "mask_ref_images": self.mask_ref_images, "mask_min_fg": self.mask_min_fg,
                "mask_fallbacks": int(getattr(self, "mask_fallbacks", 0)),
                "rotation": bool(getattr(self, "rotation", False)), "ms_fuse": self.ms_fuse,
                "score_agg": self.score_agg, "score_topk": self.score_topk,
                "extra_res_rotation": self.extra_res_rotation, "coreset": self.coreset,
                "coreset_method": self.coreset_method,
                "bank_patches": n, "feature_dim": c, "bank_mb": float(n * c * 4 / 2**20)}
