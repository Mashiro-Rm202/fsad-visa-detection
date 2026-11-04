"""Run the revised VisA protocol: sorted 20 calibration files and official refs."""
import argparse
import json
import os
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fsad.data import PROTOCOL, list_categories, load_category, load_image, resize_map, sample_references
from fsad.evaluation import finish_run
from fsad.methods import METHODS, build_method
from fsad.utils import seed_everything


def parse_opts(pairs):
    opts = {}
    for pair in pairs or []:
        key, sep, value = pair.partition("=")
        if not sep:
            raise ValueError(f"Expected key=value, got {pair!r}")
        opts[key.strip()] = yaml.safe_load(value)
    return opts


def resolve_categories(spec, data_root):
    presets = yaml.safe_load((ROOT / "configs/categories.yaml").read_text())
    if spec == ["all"]:
        return list_categories(data_root)
    return presets[spec[0]] if len(spec) == 1 and spec[0] in presets else spec


def official_view(data_root, categories, n_val, root):
    """Filesystem view excludes calibration files from upstream sorted sampling."""
    root = root.resolve()
    for category in categories:
        source = Path(data_root).resolve() / category
        train = root / category / "train/good"
        train.mkdir(parents=True, exist_ok=True)
        files, _ = load_category(str(Path(data_root).resolve()), category)
        expected = {Path(p).name for p in sorted(files)[n_val:]}
        for p in train.iterdir():
            if p.name not in expected:
                raise ValueError(f"Stale official dataset view: {p}")
        for name in expected:
            dst = train / name
            target = source / "train/good" / name
            if not dst.exists():
                dst.symlink_to(target)
            elif dst.resolve() != target.resolve():
                raise ValueError(f"Wrong official dataset link: {dst}")
        for name in ("test", "ground_truth"):
            dst = root / category / name
            if not dst.exists():
                dst.symlink_to(source / name, target_is_directory=True)
    return root


@contextmanager
def claim_run(out_dir):
    """Coordinate independent workers without duplicating an experiment."""
    out_dir.mkdir(parents=True, exist_ok=True)
    lock = out_dir / ".running.json"
    while True:
        try:
            fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as f:
                json.dump({"pid": os.getpid()}, f)
            break
        except FileExistsError:
            try:
                pid = json.loads(lock.read_text())["pid"]
                os.kill(pid, 0)
            except ProcessLookupError:
                lock.unlink(missing_ok=True)
                continue
            except (json.JSONDecodeError, KeyError):
                pass  # Another worker may still be writing the lock.
            time.sleep(1)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def run_once(method, args, category, train_good, test, shots, seed, out_dir):
    refs, val = sample_references(train_good, shots, seed, args.n_val)
    args.current_shots, args.current_seed = shots, seed
    seed_everything(seed)
    method.reset_stats()
    scores, maps = [], []
    efficiency = {}
    if hasattr(method, "run_official"):
        official_scores, efficiency = method.run_official(
            args.data_root, category, shots, seed, out_dir, args.official_view)
        for s in test:
            img = load_image(s.path)
            key = f"{s.defect_type}/{Path(s.path).name}"
            raw = out_dir / "raw/anomaly_maps" / f"seed={seed}" / category / "test" / s.defect_type / f"{Path(s.path).stem}.npy"
            amap = method.dists2map(np.load(raw), img.shape)
            scores.append(official_scores[key])
            maps.append(resize_map(amap, (args.eval_size, args.eval_size)))
        # Calibration uses the same fitted algorithm; test scores above came
        # from the actual upstream full inference entrypoint.
        method.fit([load_image(p) for p in refs], category, args.dataset, refs)
    else:
        start = time.perf_counter()
        method.fit([load_image(p) for p in refs], category, args.dataset, refs)
        efficiency["fit_s"] = time.perf_counter() - start
        if method.name == "autoencoder":
            import torch
            out_dir.mkdir(parents=True, exist_ok=True)
            torch.save({"model_state": {k: v.detach().cpu() for k, v in method.model.state_dict().items()},
                        "img_size": method.img_size, "latent": method.latent,
                        "train_steps": method.steps, "references": refs}, out_dir / "model.pt")
    val_scores, val_pixels = [], []
    for path in val:
        score, amap = method.predict(load_image(path), key=path)
        val_scores.append(score)
        val_pixels.append(resize_map(amap, (args.eval_size, args.eval_size)).ravel())
    if not hasattr(method, "run_official"):
        for s in test:
            score, amap = method.predict(load_image(s.path), key=s.path)
            scores.append(score)
            maps.append(resize_map(amap, (args.eval_size, args.eval_size)))
    efficiency.update(method.timer.summary_ms())
    efficiency["timing_note"] = "Feature caches may be warm; use summary/efficiency_cold.csv for complete inference timing"
    return finish_run(method, args, category, refs, val, test, scores, maps,
                      val_scores, val_pixels, efficiency, out_dir)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--dataset", default="visa", choices=["visa", "mvtec", "custom"])
    ap.add_argument("--categories", nargs="+", default=["course_subset"])
    ap.add_argument("--method", required=True, choices=METHODS)
    ap.add_argument("--shots", nargs="+", type=int, default=[1, 2, 4, 8])
    ap.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    ap.add_argument("--n-val", type=int, default=20)
    ap.add_argument("--target-fpr", type=float, default=0.05)
    ap.add_argument("--pixel-fpr", type=float, default=0.01)
    ap.add_argument("--eval-size", type=int, default=256)
    ap.add_argument("--pro-limit", type=float, default=0.3)
    ap.add_argument("--extra-metrics", action="store_true", help="Also calculate optional pixel AP and AUPRO")
    ap.add_argument("--out", default="results_revised")
    ap.add_argument("--tag", default="")
    ap.add_argument("--device", default="auto")
    ap.add_argument("--opt", nargs="*")
    ap.add_argument("--save-maps", action="store_true")
    ap.add_argument("--save-panels", type=int, default=0)
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--threads", type=int, default=4)
    args = ap.parse_args()
    if args.eval_size <= 0:
        ap.error("Use a positive shared metric resolution")
    import cv2
    import torch
    cv2.setNumThreads(args.threads)
    torch.set_num_threads(args.threads)
    args.opts_dict = parse_opts(args.opt)
    if args.method == "anomalyclip":
        args.opts_dict.setdefault("test_dataset", args.dataset)
    categories = resolve_categories(args.categories, args.data_root)
    if args.method == "official_anomalydino":
        args.official_view = official_view(args.data_root, categories, args.n_val,
                                          Path(args.out) / "_official_data")
    method = build_method(args.method, device=args.device, **args.opts_dict)
    method_dir = method.name + (f"_{args.tag}" if args.tag else "")
    shots_list = [0] if method.zero_shot else args.shots
    seeds = args.seeds[:1] if method.zero_shot else args.seeds
    print(f"[run] {method_dir} device={method.device} protocol={PROTOCOL}", flush=True)
    for category in categories:
        train_good, test = load_category(args.data_root, category)
        for shots in shots_list:
            for seed in seeds:
                out_dir = Path(args.out) / args.dataset / method_dir / category / f"shot{shots}_seed{seed}"
                done = out_dir / "metrics.json"
                if done.exists() and not args.overwrite:
                    old = json.loads(done.read_text())
                    if old.get("protocol") != PROTOCOL or old.get("opts") != args.opts_dict:
                        raise ValueError(f"Incompatible previous run at {done}")
                    print(f"[skip] {out_dir}", flush=True)
                    continue
                with claim_run(out_dir):
                    if done.exists() and not args.overwrite:
                        old = json.loads(done.read_text())
                        if old.get("protocol") != PROTOCOL or old.get("opts") != args.opts_dict:
                            raise ValueError(f"Incompatible previous run at {done}")
                        print(f"[skip] {out_dir} completed by another worker", flush=True)
                        continue
                    result = run_once(method, args, category, train_good, test, shots, seed, out_dir)
                m = result["metrics"]
                print(f"[done] {method_dir} {category} shot={shots} seed={seed} "
                      f"I-AUROC={100*m['image_auroc']:.2f} P-AUROC={100*m['pixel_auroc']:.2f}", flush=True)
        method.clear_cache()


if __name__ == "__main__":
    main()
