"""Part 1b: convolutional autoencoder trained only on normal images.

The anomaly map is a weighted sum of the per-pixel absolute error and the
structural error (1 - SSIM) between input and reconstruction.
"""
from typing import Optional

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from scipy.ndimage import gaussian_filter

from fsad.data import resize_map
from fsad.methods.base import AnomalyDetector, mean_top1p
from fsad.utils import seed_everything


def _gaussian_window(size: int = 11, sigma: float = 1.5) -> torch.Tensor:
    coords = torch.arange(size, dtype=torch.float32) - size // 2
    g = torch.exp(-coords ** 2 / (2 * sigma ** 2))
    g = g / g.sum()
    return (g[:, None] * g[None, :])[None, None]


def ssim_map_torch(x: torch.Tensor, y: torch.Tensor, window: torch.Tensor) -> torch.Tensor:
    """Per-pixel SSIM for (B, C, H, W) tensors in [0, 1]; returns (B, C, H, W)."""
    c1, c2 = 0.01 ** 2, 0.03 ** 2
    ch = x.shape[1]
    w = window.to(x.device).expand(ch, 1, -1, -1)
    pad = window.shape[-1] // 2
    blur = lambda t: F.conv2d(t, w, padding=pad, groups=ch)
    mu_x, mu_y = blur(x), blur(y)
    var_x = blur(x * x) - mu_x ** 2
    var_y = blur(y * y) - mu_y ** 2
    cov = blur(x * y) - mu_x * mu_y
    return ((2 * mu_x * mu_y + c1) * (2 * cov + c2)) / ((mu_x ** 2 + mu_y ** 2 + c1) * (var_x + var_y + c2))


class ConvAE(nn.Module):
    def __init__(self, in_ch: int = 3, base: int = 32, latent: int = 128):
        super().__init__()
        chs = [base, base * 2, base * 4, base * 8]

        def down(i, o, bn=True):
            layers = [nn.Conv2d(i, o, 4, 2, 1)]
            if bn:
                layers.append(nn.BatchNorm2d(o))
            return layers + [nn.LeakyReLU(0.2, inplace=True)]

        def up(i, o):
            return [nn.ConvTranspose2d(i, o, 4, 2, 1), nn.BatchNorm2d(o), nn.ReLU(inplace=True)]

        self.encoder = nn.Sequential(*down(in_ch, chs[0], bn=False), *down(chs[0], chs[1]),
                                     *down(chs[1], chs[2]), *down(chs[2], chs[3]),
                                     nn.Conv2d(chs[3], latent, 4, 2, 1))
        self.decoder = nn.Sequential(*up(latent, chs[3]), *up(chs[3], chs[2]), *up(chs[2], chs[1]),
                                     *up(chs[1], chs[0]), nn.ConvTranspose2d(chs[0], in_ch, 4, 2, 1),
                                     nn.Sigmoid())

    def forward(self, x):
        return self.decoder(self.encoder(x))


class AutoEncoderAD(AnomalyDetector):
    name = "autoencoder"

    def __init__(self, device: str = "auto", img_size: int = 256, latent: int = 128,
                 steps: int = 2000, batch_size: int = 16, lr: float = 1e-3,
                 ssim_weight: float = 0.5, augment: bool = True, sigma: float = 4.0,
                 seed: Optional[int] = None, verbose: bool = False):
        super().__init__(device)
        self.img_size, self.latent, self.steps = img_size, latent, steps
        self.batch_size, self.lr, self.ssim_weight = batch_size, lr, ssim_weight
        self.augment, self.seed, self.verbose = augment, seed, verbose
        self.sigma = sigma * img_size / 1024
        self.window = _gaussian_window()

    def _to_tensor(self, image: np.ndarray) -> torch.Tensor:
        t = torch.from_numpy(image).permute(2, 0, 1).float()[None] / 255.0
        return F.interpolate(t, size=(self.img_size, self.img_size), mode="bilinear",
                             antialias=True, align_corners=False)[0]

    def _augment(self, batch: torch.Tensor) -> torch.Tensor:
        # Mild, defect-free augmentations: small shifts and brightness jitter.
        shifts = torch.randint(-4, 5, (2,)).tolist()
        batch = torch.roll(batch, shifts=shifts, dims=(2, 3))
        gain = 1 + 0.05 * (2 * torch.rand(batch.shape[0], 1, 1, 1, device=batch.device) - 1)
        return (batch * gain).clamp(0, 1)

    def _error_map(self, x: torch.Tensor, recon: torch.Tensor) -> torch.Tensor:
        l1 = (x - recon).abs().mean(dim=1)
        dssim = (1 - ssim_map_torch(x, recon, self.window)).clamp(0, 1).mean(dim=1)
        return (1 - self.ssim_weight) * l1 + self.ssim_weight * dssim

    def fit(self, ref_images, category="", dataset="", ref_keys=None):
        if self.seed is not None:  # otherwise the runner's per-run seed is used
            seed_everything(self.seed)
        self.model = ConvAE(latent=self.latent).to(self.device)
        data = torch.stack([self._to_tensor(img) for img in ref_images]).to(self.device)
        opt = torch.optim.Adam(self.model.parameters(), lr=self.lr)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=self.steps)
        self.model.train()
        with self.timer("fit"):
            for step in range(self.steps):
                idx = torch.randint(0, len(data), (min(self.batch_size, max(len(data), 2)),))
                batch = data[idx]
                if self.augment:
                    batch = self._augment(batch)
                loss = self._error_map(batch, self.model(batch)).mean()
                opt.zero_grad()
                loss.backward()
                opt.step()
                sched.step()
                if self.verbose and step % 200 == 0:
                    print(f"  [AE] step {step:5d} loss {loss.item():.4f}")
        self.model.eval()

    @torch.no_grad()
    def predict(self, image, key=None):
        x = self._to_tensor(image)[None].to(self.device)
        with self.timer("reconstruct"):
            recon = self.model(x)
        with self.timer("score"):
            amap = self._error_map(x, recon)[0].cpu().numpy()
            amap = gaussian_filter(amap, sigma=self.sigma)
            score = mean_top1p(amap)
        return score, resize_map(amap, image.shape[:2])

    def model_info(self):
        n_params = sum(p.numel() for p in self.model.parameters()) if hasattr(self, "model") else 0
        return {"n_params": n_params, "train_steps": self.steps}
