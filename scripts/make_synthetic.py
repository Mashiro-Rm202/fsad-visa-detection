"""Generate a tiny MVTec-format dataset for smoke-testing the pipeline (no download).

Two categories:
  synth_texture - smooth random texture; defects: scratch, stain
  synth_object  - a disc with a slot on a plain background, small random pose
                  changes; defects: scratch, missing (bite out of the disc)
"""
import argparse
from pathlib import Path

import cv2
import numpy as np


def texture(rng, size):
    noise = rng.normal(0, 1, (size // 8, size // 8, 3)).astype(np.float32)
    tex = cv2.resize(noise, (size, size), interpolation=cv2.INTER_CUBIC)
    tex = cv2.GaussianBlur(tex, (0, 0), 3)
    tex = (tex - tex.min()) / (tex.max() - tex.min())
    return (60 + 140 * tex * np.array([0.9, 0.7, 0.5])).astype(np.uint8)


def obj(rng, size):
    img = np.full((size, size, 3), 40, np.uint8)
    c = size // 2 + rng.integers(-6, 7, 2)
    r = size // 3
    cv2.circle(img, tuple(int(v) for v in c), r, (180, 180, 190), -1, cv2.LINE_AA)
    angle = rng.uniform(-10, 10)
    dx, dy = np.cos(np.deg2rad(angle)) * r * 0.6, np.sin(np.deg2rad(angle)) * r * 0.6
    cv2.line(img, (int(c[0] - dx), int(c[1] - dy)), (int(c[0] + dx), int(c[1] + dy)), (90, 90, 100), 6, cv2.LINE_AA)
    noise = rng.normal(0, 3, img.shape)  # zero-mean: add in a signed type, then clip
    img = np.clip(img.astype(np.int16) + noise.round().astype(np.int16), 0, 255).astype(np.uint8)
    return img, c, r


def scratch(rng, img, region_center, region_radius):
    mask = np.zeros(img.shape[:2], np.uint8)
    p = region_center + rng.integers(-region_radius // 2, region_radius // 2, 2)
    q = p + rng.integers(-region_radius // 2, region_radius // 2, 2)
    cv2.line(mask, tuple(int(v) for v in p), tuple(int(v) for v in q), 255, 3)
    img = img.copy()
    img[mask > 0] = (240, 240, 240)
    return img, mask


def stain(rng, img, size):
    mask = np.zeros(img.shape[:2], np.uint8)
    c = rng.integers(size // 5, 4 * size // 5, 2)
    cv2.ellipse(mask, tuple(int(v) for v in c), (int(rng.integers(6, 16)), int(rng.integers(6, 16))),
                float(rng.uniform(0, 180)), 0, 360, 255, -1)
    img = img.copy()
    img[mask > 0] = (img[mask > 0] * 0.4).astype(np.uint8)
    return img, mask


def missing(rng, img, c, r):
    mask = np.zeros(img.shape[:2], np.uint8)
    a = rng.uniform(0, 2 * np.pi)
    bite = (int(c[0] + r * np.cos(a)), int(c[1] + r * np.sin(a)))
    cv2.circle(mask, bite, r // 3, 255, -1)
    disc = np.zeros_like(mask)
    cv2.circle(disc, tuple(int(v) for v in c), r, 255, -1)
    mask = cv2.bitwise_and(mask, disc)
    img = img.copy()
    img[mask > 0] = 40
    return img, mask


def save(path, img):
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), cv2.cvtColor(img, cv2.COLOR_RGB2BGR) if img.ndim == 3 else img)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/synthetic")
    ap.add_argument("--size", type=int, default=256)
    ap.add_argument("--n-train", type=int, default=48, help="> 20 calibration + 24 for 8-shot x 3 seeds")
    ap.add_argument("--n-test-good", type=int, default=10)
    ap.add_argument("--n-test-defect", type=int, default=6)
    args = ap.parse_args()
    rng = np.random.default_rng(0)
    root, s = Path(args.out), args.size

    for i in range(args.n_train):
        save(root / "synth_texture/train/good" / f"{i:03d}.png", texture(rng, s))
        save(root / "synth_object/train/good" / f"{i:03d}.png", obj(rng, s)[0])
    for i in range(args.n_test_good):
        save(root / "synth_texture/test/good" / f"{i:03d}.png", texture(rng, s))
        save(root / "synth_object/test/good" / f"{i:03d}.png", obj(rng, s)[0])
    for i in range(args.n_test_defect):
        name = f"{i:03d}"
        t = texture(rng, s)
        for kind, (img, mask) in {"scratch": scratch(rng, t, np.array([s // 2, s // 2]), s // 2),
                                  "stain": stain(rng, t, s)}.items():
            save(root / "synth_texture/test" / kind / f"{name}.png", img)
            save(root / "synth_texture/ground_truth" / kind / f"{name}_mask.png", mask)
        o, c, r = obj(rng, s)
        for kind, (img, mask) in {"scratch": scratch(rng, o, c, r), "missing": missing(rng, o, c, r)}.items():
            save(root / "synth_object/test" / kind / f"{name}.png", img)
            save(root / "synth_object/ground_truth" / kind / f"{name}_mask.png", mask)
    print(f"Synthetic dataset written to {root}")


if __name__ == "__main__":
    main()
