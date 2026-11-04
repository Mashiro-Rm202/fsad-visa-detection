"""Part 2b: AnomalyCLIP (Zhou et al., ICLR 2024) zero-shot wrapper.

Thin adapter around the official repository so that AnomalyCLIP runs through the
same data split, resizing and metric code as every other method. Inference
mirrors the official test.py: ViT-L/14@336px, image size 518, patch features from
layers [6, 12, 18, 24], DPAM from layer 20, prompt depth 9 / n_ctx 12 / t_n_ctx 4,
Gaussian sigma 4. Use the checkpoint trained on the *other* dataset (VisA weights
for MVTec AD, MVTec weights for VisA) to stay zero-shot; scripts/run.py passes
test_dataset=--dataset, so VisA runs use the MVTec-trained prompts.

Setup: bash scripts/setup_anomalyclip.sh  (clones the repo into third_party/).
The checkpoint is picked from `test_dataset` unless `checkpoint` is given.
"""
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

import numpy as np
import torch
from PIL import Image
from scipy.ndimage import gaussian_filter

from fsad.data import resize_map
from fsad import settings
from fsad.methods.base import AnomalyDetector

DEFAULT_REPO = Path(__file__).resolve().parents[2] / "third_party" / "AnomalyCLIP"
# test.sh: "9_12_4_multiscale" is trained on VisA (use for MVTec AD),
# "9_12_4_multiscale_visa" is trained on MVTec AD (use for VisA).
CHECKPOINTS = {"mvtec": "9_12_4_multiscale", "visa": "9_12_4_multiscale_visa"}


def _install_pkg_resources_shim():
    """The official code only uses `pkg_resources.packaging`, which setuptools>=81 removed."""
    try:
        import pkg_resources  # noqa: F401
    except ImportError:
        import types

        import packaging.version
        shim = types.ModuleType("pkg_resources")
        shim.packaging = packaging
        sys.modules["pkg_resources"] = shim


class AnomalyCLIPAD(AnomalyDetector):
    name = "anomalyclip"
    zero_shot = True

    def __init__(self, device: str = "auto", checkpoint: str = None, test_dataset: str = "visa",
                 repo: str = str(DEFAULT_REPO), clip_cache: Optional[str] = None,
                 image_size: int = 518, features_list=(6, 12, 18, 24), depth: int = 9,
                 n_ctx: int = 12, t_n_ctx: int = 4, feature_map_layer=(0, 1, 2, 3),
                 dpam_layer: int = 20, sigma: float = 4.0):
        super().__init__(device)
        repo = Path(repo)
        if not repo.is_dir():
            raise FileNotFoundError(f"AnomalyCLIP repo not found at {repo}; run scripts/setup_anomalyclip.sh")
        if checkpoint is None:  # zero-shot: prompts trained on the *other* dataset
            checkpoint = repo / "checkpoints" / CHECKPOINTS[test_dataset] / "epoch_15.pth"
        self.checkpoint = str(checkpoint)
        _install_pkg_resources_shim()
        sys.path.insert(0, str(repo))
        import AnomalyCLIP_lib
        from prompt_ensemble import AnomalyCLIP_PromptLearner
        from utils import get_transform

        self.lib = AnomalyCLIP_lib
        self.image_size, self.features_list = image_size, list(features_list)
        self.feature_map_layer, self.dpam_layer, self.sigma = list(feature_map_layer), dpam_layer, sigma
        params = {"Prompt_length": n_ctx, "learnabel_text_embedding_depth": depth,
                  "learnabel_text_embedding_length": t_n_ctx}

        model, _ = AnomalyCLIP_lib.load("ViT-L/14@336px", device=self.device, design_details=params,
                                        download_root=str(Path(clip_cache or settings.CLIP_CACHE).expanduser()))
        model.eval()
        prompt_learner = AnomalyCLIP_PromptLearner(model.to("cpu"), params)
        state = torch.load(checkpoint, map_location="cpu")
        prompt_learner.load_state_dict(state["prompt_learner"])
        prompt_learner.to(self.device)
        model.to(self.device)
        model.visual.DAPM_replace(DPAM_layer=dpam_layer)
        self.model = model
        self.preprocess, _ = get_transform(SimpleNamespace(image_size=image_size))

        # Text features do not depend on the image: compute them once.
        with torch.no_grad():
            prompts, tokenized, compound = prompt_learner(cls_id=None)
            text = model.encode_text_learn(prompts, tokenized, compound).float()
            text = torch.stack(torch.chunk(text, dim=0, chunks=2), dim=1)
            self.text_features = text / text.norm(dim=-1, keepdim=True)

    def fit(self, ref_images, category="", dataset="", ref_keys=None):
        """Zero-shot: reference images are ignored."""

    @torch.no_grad()
    def predict(self, image, key=None):
        x = self.preprocess(Image.fromarray(image))[None].to(self.device)
        with self.timer("extract"):
            image_features, patch_features = self.model.encode_image(
                x, self.features_list, DPAM_layer=self.dpam_layer)
        with self.timer("score"):
            image_features = image_features / image_features.norm(dim=-1, keepdim=True)
            probs = image_features @ self.text_features.permute(0, 2, 1)
            score = float((probs / 0.07).softmax(-1)[:, 0, 1].item())

            maps = []
            for idx, patch in enumerate(patch_features):
                if idx >= self.feature_map_layer[0]:
                    patch = patch / patch.norm(dim=-1, keepdim=True)
                    sim, _ = self.lib.compute_similarity(patch, self.text_features[0])
                    sim_map = self.lib.get_similarity_map(sim[:, 1:, :], self.image_size)
                    maps.append((sim_map[..., 1] + 1 - sim_map[..., 0]) / 2.0)
            amap = torch.stack(maps).sum(dim=0)[0].float().cpu().numpy()
            amap = gaussian_filter(amap, sigma=self.sigma)
        return score, resize_map(amap, image.shape[:2])

    def model_info(self):
        return {"backbone": "ViT-L/14@336px", "image_size": self.image_size, "checkpoint": self.checkpoint}
