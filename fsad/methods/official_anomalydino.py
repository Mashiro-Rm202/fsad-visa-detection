"""Adapter for the pinned, unmodified upstream AnomalyDINO implementation.

The experiment runner calls upstream run_anomaly_detection, not the local
reimplementation. This adapter also exposes fit/predict for normal-only
calibration, the demo and uncached efficiency measurements.
"""
import hashlib
import os
import sys
import time
from pathlib import Path

import faiss
import numpy as np
import torch

from fsad.methods.base import AnomalyDetector, mean_top1p

DEFAULT_REPO = Path(__file__).resolve().parents[2] / "third_party" / "AnomalyDINO"


class CachedOfficialBackbone:
    """Cache frozen features; fix PCA RNG without changing upstream source files."""

    def __init__(self, model, cache=True):
        self.wrapped = model
        self.cache_enabled = cache
        self.features = {}
        self.masks = {}
        self.hits = self.misses = 0

    def __getattr__(self, name):
        return getattr(self.wrapped, name)

    def extract_features(self, tensor):
        key = hashlib.sha256(tensor.numpy().tobytes()).digest() if self.cache_enabled else None
        if key is not None and key in self.features:
            self.hits += 1
            return self.features[key].copy()
        self.misses += 1
        out = self.wrapped.extract_features(tensor)
        if key is not None:
            self.features[key] = out.copy()
        return out

    def compute_background_mask(self, features, grid_size, threshold=10,
                                masking_type=False, **kwargs):
        if not masking_type:
            return np.ones(features.shape[0], dtype=bool)
        key = (hashlib.sha256(features.tobytes()).digest(), tuple(grid_size), threshold)
        if self.cache_enabled and key in self.masks:
            return self.masks[key].copy()
        state = np.random.get_state()
        try:
            np.random.seed(0)
            out = self.wrapped.compute_background_mask(
                features, grid_size, threshold=threshold, masking_type=True, **kwargs)
        finally:
            np.random.set_state(state)
        if self.cache_enabled:
            self.masks[key] = out.copy()
        return out

    def clear(self):
        self.features.clear()
        self.masks.clear()


class OfficialAnomalyDINO(AnomalyDetector):
    name = "official_anomalydino"

    def __init__(self, device="auto", repo=str(DEFAULT_REPO), resolution=448,
                 mask_ref_images=False, cache=True, faiss_threads=None):
        super().__init__(device)
        if self.device.type != "cuda":
            raise ValueError("The upstream reproduction requires CUDA feature extraction")
        self.repo = Path(repo).resolve()
        if not (self.repo / "src/detection.py").is_file():
            raise FileNotFoundError(f"Missing upstream AnomalyDINO at {self.repo}")
        sys.path.insert(0, str(self.repo))
        from src.backbones import get_model
        from src.detection import run_anomaly_detection
        from src.utils import augment_image, dists2map
        self.upstream_run = run_anomaly_detection
        self.augment_image, self.dists2map = augment_image, dists2map
        # Keep the upstream loader intact; redirect only the model-cache location.
        original_load = torch.hub.load
        cached = Path(torch.hub.get_dir()) / "facebookresearch_dinov2_main"

        def local_load(repo_or_dir, *args, **kwargs):
            if repo_or_dir == "facebookresearch/dinov2" and cached.is_dir():
                repo_or_dir = str(cached)
                kwargs["source"] = "local"
            return original_load(repo_or_dir, *args, **kwargs)

        try:
            torch.hub.load = local_load
            raw = get_model("dinov2_vits14", str(self.device), smaller_edge_size=resolution)
        finally:
            torch.hub.load = original_load
        self.backbone = CachedOfficialBackbone(raw, cache=cache)
        self.resolution, self.mask_ref_images = resolution, mask_ref_images
        from threadpoolctl import threadpool_limits
        self.faiss_threads = faiss_threads or int(os.environ.get("FSAD_FAISS_THREADS", "8"))
        faiss.omp_set_num_threads(self.faiss_threads)
        self._blas_limit = threadpool_limits(limits=self.faiss_threads, user_api="blas")
        self.index = None
        self.bank_patches = self.original_patches = 0

    def fit(self, ref_images, category="", dataset="visa", ref_keys=None):
        self.masking = dataset.lower() == "visa"
        banks = []
        self.original_patches = 0
        with self.timer("fit"):
            for image in ref_images:
                for rotated in self.augment_image(image):
                    tensor, grid = self.backbone.prepare_image(rotated)
                    feats = self.backbone.extract_features(tensor)
                    self.original_patches += len(feats)
                    mask = self.backbone.compute_background_mask(
                        feats, grid, masking_type=self.mask_ref_images and self.masking)
                    banks.append(feats[mask])
            bank = np.concatenate(banks).astype(np.float32)
            if not len(bank):
                raise ValueError("Foreground masking removed every reference patch")
            faiss.normalize_L2(bank)
            self.index = faiss.IndexFlatL2(bank.shape[1])
            self.index.add(bank)
            self.bank_patches, self.feature_dim = bank.shape

    def predict(self, image, key=None):
        with self.timer("extract"):
            tensor, grid = self.backbone.prepare_image(image)
            feats = self.backbone.extract_features(tensor)
        with self.timer("score"):
            mask = self.backbone.compute_background_mask(feats, grid, masking_type=self.masking)
            query = feats[mask].copy()
            faiss.normalize_L2(query)
            distances, _ = self.index.search(query, k=1)
            output = np.zeros(mask.shape, dtype=float)
            output[mask] = distances.reshape(-1) / 2
            score = mean_top1p(output)
            amap = self.dists2map(output.reshape(grid), image.shape)
        return score, amap

    def run_official(self, data_root, category, shots, seed, out_dir, view_root):
        """Execute the actual upstream full-test inference function unchanged."""
        anomalies = sorted(p.name for p in (Path(data_root) / category / "test").iterdir()
                           if p.is_dir() and p.name != "good")
        torch.cuda.synchronize()
        start = time.perf_counter()
        scores, fit_s, inference = self.upstream_run(
            self.backbone, category, str(view_root), shots,
            {category: anomalies}, str(out_dir / "raw"), save_examples=False,
            masking=True, mask_ref_images=self.mask_ref_images, rotation=True,
            knn_metric="L2_normalized", knn_neighbors=1, faiss_on_cpu=True,
            seed=seed, save_patch_dists=True, save_tiffs=False)
        torch.cuda.synchronize()
        return scores, {"fit_s": fit_s, "cached_test_ms": 1000 * float(np.mean(list(inference.values()))),
                        "official_total_s": time.perf_counter() - start,
                        "feature_cache_enabled": self.backbone.cache_enabled,
                        "cache_hits": self.backbone.hits, "cache_misses": self.backbone.misses}

    def clear_cache(self):
        self.backbone.clear()

    def model_info(self):
        return {"backbone": "dinov2_vits14", "resolution": self.resolution,
                "upstream_commit": (self.repo / "SOURCE_COMMIT").read_text().strip(),
                "official_entrypoint": "src.detection.run_anomaly_detection",
                "masking": True, "rotation": True, "mask_ref_images": self.mask_ref_images,
                "pca_random_state": 0, "faiss_on_cpu": True,
                "faiss_threads": self.faiss_threads,
                "bank_patches": self.bank_patches, "original_bank_patches": self.original_patches,
                "feature_dim": getattr(self, "feature_dim", 384),
                "bank_mb": self.bank_patches * getattr(self, "feature_dim", 384) * 4 / 2**20}
