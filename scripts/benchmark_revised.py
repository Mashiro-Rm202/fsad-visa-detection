"""Complete inference timings without feature caches or disk-image decoding."""
import argparse
import csv
import gc
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fsad.data import COURSE_CATEGORIES, load_category, load_image, sample_references
from fsad.methods import build_method
from fsad.utils import seed_everything, synchronize


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-root", default="/home/xzx/fsad_resources/data/visa")
    ap.add_argument("--out", default="results_revised/summary")
    ap.add_argument("--samples", type=int, default=10)
    ap.add_argument("--required-only", action="store_true")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cv2.setNumThreads(4)
    torch.set_num_threads(4)
    props = torch.cuda.get_device_properties(0)
    (out / "benchmark_environment.json").write_text(json.dumps({
        "torch": torch.__version__, "cuda_runtime": torch.version.cuda,
        "gpu": props.name, "gpu_total_bytes": props.total_memory,
        "compute_capability": [props.major, props.minor],
        "torch_cpu_threads": torch.get_num_threads(), "faiss_cpu_threads": 8,
        "samples_per_category": args.samples, "warmup_images": 2,
        "input_policy": "first sorted test images, predecoded RGB; no disk decode in timing",
        "memory_policy": "PyTorch allocator peak after fitting; includes resident model and GPU bank",
    }, indent=2))
    rows = []
    variants = [
        ("template_diff", "template_diff", dict(work_size=448, align="none", n_templates=1)),
        ("official_anomalydino", "official_anomalydino", dict(cache=False)),
        ("official_anomalydino_foreground_bank", "official_anomalydino", dict(cache=False, mask_ref_images=True)),
        ("anomalydino", "anomalydino", dict(cache=False)),
        ("anomalyclip", "anomalyclip", dict(test_dataset="visa")),
        ("autoencoder", "autoencoder", dict(steps=2000)),
    ]
    if args.required_only:
        variants = variants[:3]
    for label, name, opts in variants:
        method = build_method(name, device="cuda", **opts)
        for cat in COURSE_CATEGORIES:
            seed_everything(0)
            train, test = load_category(args.data_root, cat)
            shots = 0 if method.zero_shot else (8 if name == "autoencoder" else 4)
            refs, val = sample_references(train, shots, 0, 20)
            method.reset_stats()
            if name == "autoencoder":
                from fsad.methods.autoencoder import ConvAE
                checkpoint = out.parent / "visa/autoencoder" / cat / "shot8_seed0/model.pt"
                state = torch.load(checkpoint, map_location="cpu", weights_only=True)
                method.model = ConvAE(latent=state["latent"]).to(method.device)
                method.model.load_state_dict(state["model_state"])
                method.model.eval()
            else:
                method.fit([load_image(p) for p in refs], cat, "visa", refs)
            method.memory.reset()
            for p in val[:2]:
                method.predict(load_image(p))
            selected = test[:args.samples]
            images = [load_image(s.path) for s in selected]
            times = []
            for img in images:
                synchronize(method.device)
                start = time.perf_counter()
                method.predict(img)
                synchronize(method.device)
                times.append(1000 * (time.perf_counter() - start))
            info = method.model_info()
            rows.append({"method": label, "category": cat, "shots": shots, "seed": 0,
                         "samples": len(images), "mean_ms": float(np.mean(times)),
                         "std_ms": float(np.std(times, ddof=1)), "p95_ms": float(np.quantile(times, .95)),
                         "peak_gpu_mib": method.memory.peak_mb() if method.device.type == "cuda" else 0,
                         "bank_mb": info.get("bank_mb", 0), "device": str(method.device),
                         "resolution": info.get("resolution", info.get("image_size", 256 if name == "autoencoder" else 448)),
                         "includes_feature_extraction": True, "includes_disk_decode": False,
                         "feature_cache": False, "memory_measurement": "torch_allocator_inference_peak"})
            print("[benchmark]", label, cat, round(np.mean(times), 2), "ms", flush=True)
            method.clear_cache()
        del method
        gc.collect()
        torch.cuda.empty_cache()
    with (out / "efficiency_cold_per_category.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = []
    for label, _, _ in variants:
        group = [r for r in rows if r["method"] == label]
        summary.append({"method": label, "mean_ms": float(np.mean([r["mean_ms"] for r in group])),
                        "peak_gpu_mib": max(r["peak_gpu_mib"] for r in group),
                        "mean_bank_mb": float(np.mean([r["bank_mb"] for r in group])),
                        "categories": len(group), "images_per_category": args.samples,
                        "shots": group[0]["shots"], "feature_cache": False, "includes_feature_extraction": True,
                        "includes_disk_decode": False})
    with (out / "efficiency_cold.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    (out / "efficiency_cold.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
