"""Round-3 additions: test perturbations, the random coreset control and the
difference-of-differences bootstrap."""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fsad import perturb  # noqa: E402
from fsad.methods.anomalydino import AnomalyDINO  # noqa: E402


def image(h=300, w=400, seed=0):
    return np.random.default_rng(seed).integers(0, 256, (h, w, 3), dtype=np.uint8)


def test_perturbations_are_deterministic_and_keep_shape():
    img = image()
    key = "/data/visa/candle/test/bad/000.JPG"
    for name in perturb.PERTURBATIONS:
        a, b = perturb.apply(img, name, key), perturb.apply(img, name, key)
        assert a.shape == img.shape and a.dtype == np.uint8
        assert np.array_equal(a, b), name
        assert not np.array_equal(a, img), f"{name} changed nothing"


def test_noise_seed_ignores_machine_and_defect_folder():
    a = perturb.image_seed("/home/x/visa/candle/test/bad/000.JPG")
    b = perturb.image_seed("C:\\data\\VisA\\candle\\test\\anomaly\\000.JPG")
    c = perturb.image_seed("/home/x/visa/cashew/test/bad/000.JPG")
    assert a == b and a != c


def test_masks_follow_geometric_perturbations_only():
    mask = np.zeros((300, 400), bool)
    mask[100:140, 150:220] = True
    for name in perturb.PERTURBATIONS:
        moved = perturb.apply_mask(mask, name)
        if name in perturb.GEOMETRIC:
            assert moved.shape == mask.shape and not np.array_equal(moved, mask)
            # the mask moves exactly like a white square drawn into the image
            drawn = np.zeros((300, 400, 3), np.uint8)
            drawn[mask] = 255
            warped = perturb.apply(drawn, name)[..., 0] > 127
            assert (moved ^ warped).mean() < 0.002
        else:
            assert moved is mask


def bare_model(fraction, method):
    m = AnomalyDINO.__new__(AnomalyDINO)  # no backbone needed for the selection
    m.coreset, m.coreset_dim, m.coreset_method = fraction, 16, method
    return m


def test_random_coreset_has_the_same_budget_and_is_fixed():
    bank = torch.nn.functional.normalize(torch.randn(1000, 32), dim=-1)
    k = bare_model(0.1, "kcenter")._coreset_indices(bank)
    r1 = bare_model(0.1, "random")._coreset_indices(bank)
    r2 = bare_model(0.1, "random")._coreset_indices(bank)
    assert len(k) == len(r1) == 100
    assert torch.equal(r1, r2) and len(set(r1.tolist())) == 100
    assert not torch.equal(torch.sort(k).values, r1)


def test_bootstrap_did_equals_difference_of_pairs():
    rng = np.random.default_rng(0)
    rows = []
    for method, shift in (("a", 1.0), ("b", 0.5), ("c", 0.8), ("d", 0.2)):
        for cat in ("x", "y"):
            labels = np.r_[np.zeros(30), np.ones(30)].astype(int)
            noise = rng.normal(size=60)
            for shots in (1, 2):
                for i, (lab, n) in enumerate(zip(labels, noise)):
                    rows.append({"method": method, "category": cat, "shots": shots, "seed": 0,
                                 "path": f"{cat}/test/{lab}/{i:03d}.png", "label": lab,
                                 "score": n + shift * lab})
    with tempfile.TemporaryDirectory() as tmp:
        pred = Path(tmp) / "pred.csv"
        pd.DataFrame(rows).to_csv(pred, index=False)
        out = Path(tmp) / "boot"
        subprocess.run([sys.executable, str(ROOT / "scripts/paired_bootstrap.py"), "--predictions", str(pred),
                        "--pair", "a:b", "--pair", "c:d", "--did", "a:b:c:d", "--rounds", "50",
                        "--out", str(out)], check=True, capture_output=True)
        df = pd.read_csv(out.with_suffix(".csv"))
    get = lambda c: df[(df.comparison == c) & df.scope.str.startswith("all shots")].delta_pp.item()  # noqa: E731
    assert abs(get("(a vs b) - (c vs d)") - (get("a vs b") - get("c vs d"))) < 1e-9
