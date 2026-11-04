"""Evaluate the outputs of the OFFICIAL AnomalyDINO run with our metric code.

scripts/run_official_anomalydino.sh leaves, per shot and seed, the patch-distance
grid of every test image (anomaly_maps/seed=<s>/<cat>/test/<type>/<stem>.npy) and
the timing log (measurements_seed=<s>.csv). This script rebuilds image scores and
anomaly maps exactly like the official code (score = mean of the top-1% patch
distances; map = bilinear upsampling to the image size + Gaussian sigma 4) and runs
them through fsad.protocol.evaluate_and_save, so "official AnomalyDINO",
the template baseline and the improved method share one evaluation pipeline.
The official per-category metrics are stored next to ours in model_info for
cross-checking.

  python scripts/import_official_anomalydino.py --data-root data/VisA_pytorch/1cls \
      --official-dir third_party/AnomalyDINO/results_VisA/dinov2_vits14_448 --official-tag calib20
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fsad import settings  # noqa: E402

from fsad.data import N_CALIB, load_category, load_references, resolve_categories  # noqa: E402
from fsad.methods.base import mean_top1p  # noqa: E402
from fsad.protocol import evaluate_and_save, to_eval_resolution  # noqa: E402


def official_map(dists: np.ndarray, image_hw) -> np.ndarray:
    """src/utils.py dists2map of the official code."""
    amap = cv2.resize(dists.astype(np.float32), (image_hw[1], image_hw[0]), interpolation=cv2.INTER_LINEAR)
    return gaussian_filter(amap, sigma=4)


def read_timings(run_dir: Path, seed: int, category: str):
    path = run_dir / f"measurements_seed={seed}.csv"
    if not path.exists():
        return {}
    with open(path) as f:
        rows = [r for r in csv.DictReader(f) if r["Object"] == category]
    if not rows:
        return {}
    peak = float("nan")  # written by the patched official code (peak_memory_seed=<s>.csv)
    peak_file = run_dir / f"peak_memory_seed={seed}.csv"
    if peak_file.exists():
        with open(peak_file) as f:
            peak = next((float(r["Peak_GPU_MB"]) for r in csv.DictReader(f) if r["Object"] == category), peak)
    return {"fit_s": float(rows[0]["MemoryBank_Time"]),
            "infer_ms": 1000 * float(np.mean([float(r["Inference_Time"]) for r in rows])),
            "peak_mem_mb": peak, "device": "cuda (official code, faiss on CPU)",
            "note": "official timer: feature extraction + masking + kNN per test image"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-root", default=settings.DATA_ROOT)
    ap.add_argument("--official-dir", default="third_party/AnomalyDINO/results_VisA/dinov2_vits14_448")
    ap.add_argument("--official-tag", default="calib20", help="--tag passed to the official run")
    ap.add_argument("--preprocess", default="agnostic")
    ap.add_argument("--refs-from", default="splits/visa", help="reference lists written by the official run")
    ap.add_argument("--categories", nargs="+", default=["course_subset"])
    ap.add_argument("--shots", nargs="+", type=int, default=[1, 2, 4, 8])
    ap.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    ap.add_argument("--n-calib", type=int, default=N_CALIB)
    ap.add_argument("--dataset", default="visa")
    ap.add_argument("--eval-size", type=int, default=256)
    ap.add_argument("--pro-limit", type=float, default=0.3)
    ap.add_argument("--out", default="results")
    ap.add_argument("--method-name", default="anomalydino_official")
    ap.add_argument("--save-maps", action="store_true")
    ap.add_argument("--save-panels", type=int, default=0)
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    args.data_root = settings.require_data_root(args.data_root)

    categories = resolve_categories(args.categories, args.data_root)
    official = Path(args.official_dir)

    for category in categories:
        _, test = load_category(args.data_root, category)
        for shots in args.shots:
            run_dir = official / (f"{shots}-shot_preprocess={args.preprocess}"
                                  + (f"_{args.official_tag}" if args.official_tag else ""))
            for seed in args.seeds:
                out_dir = Path(args.out) / args.dataset / args.method_name / category / f"shot{shots}_seed{seed}"
                if (out_dir / "metrics.json").exists() and not args.overwrite:
                    print(f"[skip] {out_dir} exists")
                    continue
                maps_dir = run_dir / "anomaly_maps" / f"seed={seed}" / category / "test"
                if not maps_dir.is_dir():
                    print(f"[missing] {maps_dir}")
                    continue
                refs, calib = load_references(args.refs_from, args.data_root, category, shots, seed, args.n_calib)
                scores, maps = [], []
                for s in test:
                    dists = np.load(maps_dir / s.defect_type / f"{Path(s.path).stem}.npy")
                    w, h = Image.open(s.path).size
                    scores.append(mean_top1p(dists.ravel()))
                    maps.append(to_eval_resolution(official_map(dists, (h, w)), (h, w), args.eval_size))
                official_metrics = {}
                metrics_file = run_dir / f"metrics_seed={seed}.json"
                if metrics_file.exists():
                    official_metrics = json.loads(metrics_file.read_text()).get(category, {})
                cfg = {
                    "dataset": args.dataset, "category": category, "method": args.method_name, "tag": "",
                    "shots": shots, "seed": seed, "eval_size": args.eval_size, "calib_percentile": 95.0,
                    "pixel_fpr": 0.01, "pro_limit": args.pro_limit, "references": refs,
                    "calibration": calib, "ref_source": f"file:{args.refs_from}",
                    "opts": {"official_dir": str(run_dir)},
                    "efficiency": read_timings(run_dir, seed, category),
                    "model_info": {"backbone": "dinov2_vits14", "resolution": 448,
                                   "preprocess": args.preprocess, "official_eval": official_metrics},
                }
                # The official run does not score the calibration images, so no OK/NG threshold here.
                r = evaluate_and_save(cfg, test, scores, np.stack(maps), [], None, out_dir,
                                      save_maps=args.save_maps, save_panels=args.save_panels)
                m = r["metrics"]
                ref_auroc = official_metrics.get("classification_AUROC", float("nan"))
                print(f"[{category:>12s}] shot={shots} seed={seed}  I-AUROC={m['image_auroc']*100:5.1f} "
                      f"(official eval {ref_auroc*100:5.1f})  P-AUROC={m['pixel_auroc']*100:5.1f} "
                      f"(official eval {official_metrics.get('seg_AUROC', float('nan'))*100:5.1f})")


if __name__ == "__main__":
    main()
