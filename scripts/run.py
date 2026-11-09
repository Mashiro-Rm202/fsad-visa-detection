"""Run one method over categories x shots x seeds with the protocol of the project brief.

Protocol (identical for every method):
  * calibration: the first `--n-calib` (20) files of train/good in sorted order. They are
    scored once per run to set the OK/NG threshold (95th percentile of their image
    scores) and never enter a memory bank or fit a model;
  * references: the official AnomalyDINO rule on the remaining files
    (pool[seed*k:(seed+1)*k]), or the exact lists saved by the patched official run
    when `--refs-from splits/visa` is given;
  * test: the official 1cls test split (all normal and defective images); maps are
    resized to eval_size x eval_size (bilinear), masks with nearest neighbour.

Robustness (round 3): --perturb NAME perturbs only the test images (fsad/perturb.py);
references and calibration images stay clean, so the threshold is the clean one.

Example:
  python scripts/run.py --data-root data/VisA_pytorch/1cls --method anomalydino \
      --shots 1 2 4 8 --seeds 0 1 2 --refs-from splits/visa
"""
import argparse
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fsad.data import N_CALIB, load_category, load_image, load_mask, load_references, resolve_categories, sample_references  # noqa: E402
from fsad import perturb  # noqa: E402
from fsad.methods import METHODS, build_method  # noqa: E402
from fsad.protocol import evaluate_and_save, to_eval_resolution  # noqa: E402
from fsad import settings  # noqa: E402
from fsad.utils import seed_everything  # noqa: E402


def parse_opts(pairs):
    """--opt key=value pairs; values are parsed as YAML (numbers, bools, lists, null)."""
    opts = {}
    for pair in pairs or []:
        key, _, value = pair.partition("=")
        opts[key.strip()] = yaml.safe_load(value)
    return opts


def get_references(args, category, train_good, shots, seed):
    if args.refs_from and shots > 0:
        refs, calib = load_references(args.refs_from, args.data_root, category, shots, seed, args.n_calib)
        return refs, calib, f"file:{args.refs_from}"
    refs, calib = sample_references(train_good, shots, seed, args.n_calib)
    return refs, calib, "rule:official_anomalydino"


def score_normals_only(method, args, category, train_good, shots, seed, out_dir):
    """--calib-only: fit a configuration and score only normal TRAINING images: the 20
    calibration files and, optionally, `--extra-normals` further normals that are neither
    references nor calibration files (evenly spaced over the sorted pool). Writes
    calibration_scores.json. If the folder already holds a finished run (metrics.json),
    that file is left unchanged and the recomputed threshold is checked against it; the
    folder may also be new (e.g. on another machine). No test image is touched."""
    meta_file = out_dir / "metrics.json"
    meta = json.loads(meta_file.read_text()) if meta_file.exists() else None
    refs, calib, _ = get_references(args, category, train_good, shots, seed)
    if meta and [Path(p).name for p in refs] != [Path(p).name for p in meta["references"]]:
        raise SystemExit(f"{out_dir}: references differ from the stored run")
    out_dir.mkdir(parents=True, exist_ok=True)
    seed_everything(seed)
    method.fit([load_image(p) for p in refs], category=category, dataset=args.dataset, ref_keys=refs)
    used = {Path(p).name for p in refs} | {Path(p).name for p in calib}
    pool = [p for p in sorted(train_good, key=lambda q: Path(q).name) if Path(p).name not in used]
    n = min(args.extra_normals, len(pool))
    extra = [pool[int(i)] for i in np.linspace(0, len(pool) - 1, n)] if n > 0 else []
    scores = {}
    for group, paths in (("calibration", calib), ("extra_normals", extra)):
        scores[group] = {Path(p).name: float(method.predict(load_image(p), key=p)[0]) for p in paths}
    thr = float(np.percentile(list(scores["calibration"].values()), args.calib_percentile))
    stored = meta["image_threshold"] if meta else None
    out = {"method": method.name, "tag": args.tag, "category": category, "shots": shots, "seed": seed,
           "references": [Path(p).name for p in refs],
           "image_threshold_recomputed": thr, "image_threshold_stored": stored,
           "threshold_matches": None if stored is None else bool(np.isclose(thr, stored, rtol=1e-5, atol=1e-7)),
           **scores}
    (out_dir / "calibration_scores.json").write_text(json.dumps(out, indent=2))
    return out


def run_once(method, args, category, train_good, test, shots, seed, out_dir):
    refs, calib, ref_source = get_references(args, category, train_good, shots, seed)
    seed_everything(seed)
    method.reset_stats()

    t0 = time.perf_counter()
    method.fit([load_image(p) for p in refs], category=category, dataset=args.dataset, ref_keys=refs)
    fit_s = time.perf_counter() - t0

    # OK/NG threshold from the calibration normals only.
    calib_scores, calib_pixels = [], []
    for path in calib:
        img = load_image(path)
        score, amap = method.predict(img, key=path)
        calib_scores.append(score)
        calib_pixels.append(to_eval_resolution(amap, img.shape[:2], args.eval_size).ravel())
    calib_pixels = np.concatenate(calib_pixels)

    # Test images: timings are collected on these only. With --perturb the test image is
    # perturbed after decoding (outside the timer) and cached under its own key; a
    # geometric perturbation also moves the ground-truth mask.
    pert = args.perturb
    geometric = pert in perturb.GEOMETRIC
    method.timer.reset()
    scores, maps, masks, lost_masks = [], [], [], 0
    for s in test:
        img = load_image(s.path)
        if pert:
            img = perturb.apply(img, pert, key=s.path)
        score, amap = method.predict(img, key=f"{s.path}#{pert}" if pert else s.path)
        scores.append(score)
        maps.append(to_eval_resolution(amap, img.shape[:2], args.eval_size))
        if geometric:
            full = load_mask(s, img.shape[:2])
            moved = perturb.apply_mask(full, pert)
            lost_masks += int(full.any() and not moved.any())
            eh, ew = maps[-1].shape
            masks.append(cv2.resize(moved.astype(np.uint8), (ew, eh), interpolation=cv2.INTER_NEAREST) > 0)
    timings = method.timer.summary_ms()

    cfg = {
        "dataset": args.dataset, "category": category, "method": method.name, "tag": args.tag,
        "shots": shots, "seed": seed, "eval_size": args.eval_size,
        "calib_percentile": args.calib_percentile, "pixel_fpr": args.pixel_fpr,
        "pro_limit": args.pro_limit, "references": refs, "calibration": calib,
        "ref_source": ref_source, "opts": args.opts_dict, "model_info": method.model_info(),
        "efficiency": {"fit_s": fit_s, **timings, "infer_ms": float(sum(timings.values())),
                       "peak_mem_mb": method.memory.peak_mb(), "device": str(method.device)},
    }
    if pert:
        cfg["perturbation"] = {**perturb.describe(pert), "anomalous_images_whose_mask_left_the_view": lost_masks}
    return evaluate_and_save(cfg, test, scores, np.stack(maps), calib_scores, calib_pixels, out_dir,
                             save_maps=args.save_maps, save_panels=args.save_panels,
                             masks=np.stack(masks) if geometric else None)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-root", default=None, help="VisA 1cls folder (default: FSAD_DATA_ROOT)")
    ap.add_argument("--dataset", default="visa", help="visa | mvtec | custom (selects method defaults)")
    ap.add_argument("--categories", nargs="+", default=["course_subset"],
                    help="names, a preset from configs/categories.yaml, or 'all'")
    ap.add_argument("--method", required=True, choices=METHODS)
    ap.add_argument("--shots", nargs="+", type=int, default=[1, 2, 4, 8], help="-1 = all non-calibration images")
    ap.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    ap.add_argument("--n-calib", type=int, default=N_CALIB,
                    help="first N sorted train/good files reserved for calibration")
    ap.add_argument("--refs-from", default=None,
                    help="directory with shot<k>_seed<s>/<category>.txt written by the patched official "
                         "AnomalyDINO (default: recompute the same rule)")
    ap.add_argument("--calib-percentile", type=float, default=95.0,
                    help="OK/NG threshold = this percentile of the calibration image scores")
    ap.add_argument("--pixel-fpr", type=float, default=0.01, help="pixel FPR on calibration images (figure masks)")
    ap.add_argument("--eval-size", type=int, default=256, help="metric resolution; 0 = original size")
    ap.add_argument("--pro-limit", type=float, default=0.3)
    ap.add_argument("--out", default="results")
    ap.add_argument("--tag", default="", help="suffix to distinguish variants, e.g. 'layers_8_11'")
    ap.add_argument("--device", default=settings.DEVICE, help="auto|cuda|cuda:N|mps|cpu (default: FSAD_DEVICE or auto)")
    ap.add_argument("--threads", type=int, default=None, help="CPU threads (default: FSAD_THREADS)")
    ap.add_argument("--opt", nargs="*", help="method options, e.g. --opt resolution=672 masking=false")
    ap.add_argument("--save-maps", action="store_true", help="store anomaly maps (needed for failure analysis)")
    ap.add_argument("--save-panels", type=int, default=0, help="qualitative panels per defect type")
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--calib-only", action="store_true",
                    help="score only the calibration (and --extra-normals) training normals and write "
                         "calibration_scores.json (into an existing run folder or a new one); no test images")
    ap.add_argument("--extra-normals", type=int, default=0,
                    help="with --calib-only: also score this many other non-reference training normals")
    ap.add_argument("--perturb", default=None, choices=sorted(perturb.PERTURBATIONS),
                    help="perturb only the test images (robustness); threshold stays the clean one")
    args = ap.parse_args()
    if args.perturb and args.calib_only:
        ap.error("--perturb only applies to test images; it cannot be combined with --calib-only")
    if args.perturb and args.save_panels:
        print("[note] --save-panels is ignored with --perturb (panels would show the clean image)")
        args.save_panels = 0
    args.opts_dict = parse_opts(args.opt)
    args.data_root = settings.require_data_root(args.data_root)
    settings.apply_threads(args.threads)

    build_opts = dict(args.opts_dict)
    if args.method == "anomalyclip":  # zero-shot: prompts trained on the other dataset
        build_opts.setdefault("test_dataset", args.dataset)
    method = build_method(args.method, device=args.device, **build_opts)
    method_dir = method.name + (f"_{args.tag}" if args.tag else "")
    shots_list = [0] if method.zero_shot else args.shots
    seeds = args.seeds[:1] if method.zero_shot else args.seeds
    print(f"[run] method={method_dir} device={method.device} shots={shots_list} seeds={seeds} "
          f"refs={'file ' + args.refs_from if args.refs_from else 'official rule'}"
          + (f" perturb={args.perturb}" if args.perturb else ""))

    for category in resolve_categories(args.categories, args.data_root):
        train_good, test = load_category(args.data_root, category)
        for shots in shots_list:
            for seed in seeds:
                out_dir = Path(args.out) / args.dataset / method_dir / category / f"shot{shots}_seed{seed}"
                if args.calib_only:
                    if (out_dir / "calibration_scores.json").exists() and not args.overwrite:
                        print(f"[skip] {out_dir} has calibration_scores.json")
                        continue
                    c = score_normals_only(method, args, category, train_good, shots, seed, out_dir)
                    print(f"[{category:>12s}] shot={shots:<3d} seed={seed}  calibration re-scored, "
                          f"threshold matches stored: {c['threshold_matches']}, "
                          f"extra normals: {len(c['extra_normals'])}")
                    continue
                if (out_dir / "metrics.json").exists() and not args.overwrite:
                    print(f"[skip] {out_dir} exists")
                    continue
                r = run_once(method, args, category, train_good, test, shots, seed, out_dir)
                m, e = r["metrics"], r["efficiency"]
                print(f"[{category:>12s}] shot={shots:<3d} seed={seed}  "
                      f"I-AUROC={m['image_auroc']*100:5.1f}  P-AUROC={m['pixel_auroc']*100:5.1f}  "
                      f"AUPRO={m['aupro']*100:5.1f}  FPR@thr={m.get('test_fpr', float('nan'))*100:5.1f}  "
                      f"fit={e['fit_s']:.1f}s  infer={e['infer_ms']:.1f}ms")
        method.clear_cache()


if __name__ == "__main__":
    main()
