"""Independent, cache-disabled inference benchmark of the unchanged user methods.

Run only after the corrective matrix has stopped using the GPU. Five sorted
normal and five sorted anomalous images per category are decoded before timing; two calibration
images warm up each fitted model. Timings cover predict() end to end, including
preprocessing, feature extraction, scoring and map generation, but not disk I/O.
"""
import argparse
import platform
import subprocess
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
from fsad import settings
from fsad.data import VISA_COURSE, load_category, load_image, load_references
from fsad.methods import build_method
from fsad.utils import get_device, seed_everything, synchronize

VARIANTS = [
    ('anomalydino', 'anomalydino', {}),
    ('anomalydino_A_res448_672', 'anomalydino', {'resolutions': [448, 672]}),
    ('anomalydino_A_res672', 'anomalydino', {'resolution': 672}),
    ('anomalydino_B_refpca', 'anomalydino', {'mask_source': 'reference'}),
    ('template_diff', 'template_diff', {}),
    ('template_diff_noalign_open3', 'template_diff', {'align': 'none', 'open_size': 3}),
    # round 2: cheaper variants of the Part 3 model (run with --only ... and a separate --results)
    ('anomalydino_A_norot672', 'anomalydino', {'resolutions': [448, 672], 'extra_res_rotation': False}),
    ('anomalydino_A_half', 'anomalydino', {'resolutions': [448, 672], 'half': True}),
    ('anomalydino_A_norot672_half', 'anomalydino',
     {'resolutions': [448, 672], 'extra_res_rotation': False, 'half': True}),
    ('anomalydino_A_coreset10', 'anomalydino', {'resolutions': [448, 672], 'coreset': 0.1}),
    # round 3: coreset budget curve and the equal-budget random control (direction E)
    ('anomalydino_A_coreset25', 'anomalydino', {'resolutions': [448, 672], 'coreset': 0.25}),
    ('anomalydino_A_coreset50', 'anomalydino', {'resolutions': [448, 672], 'coreset': 0.5}),
    ('anomalydino_A_random10', 'anomalydino',
     {'resolutions': [448, 672], 'coreset': 0.1, 'coreset_method': 'random'}),
    ('anomalydino_A_random25', 'anomalydino',
     {'resolutions': [448, 672], 'coreset': 0.25, 'coreset_method': 'random'}),
    ('anomalydino_A_random50', 'anomalydino',
     {'resolutions': [448, 672], 'coreset': 0.5, 'coreset_method': 'random'}),
]


def git_commit():
    try:
        return subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:
        return 'unknown'


def device_name(device):
    dev = get_device(device)
    if dev.type == 'cuda':
        return torch.cuda.get_device_name(dev)
    return {'mps': 'Apple MPS', 'cpu': platform.processor() or 'CPU'}.get(dev.type, str(dev))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--data-root', default=settings.DATA_ROOT)
    ap.add_argument('--results', type=Path, default=Path('results_supplement'))
    ap.add_argument('--hub-repo', default=settings.DINOV2_HUB, help='default: FSAD_DINOV2_HUB or GitHub')
    ap.add_argument('--device', default=settings.DEVICE, help='device of the DINO models (default: FSAD_DEVICE)')
    ap.add_argument('--threads', type=int, default=settings.THREADS or 4)
    ap.add_argument('--only', nargs='*', default=None, help='benchmark only these variant tags')
    args = ap.parse_args()
    variants = [v for v in VARIANTS if args.only is None or v[0] in args.only]
    args.data_root = settings.require_data_root(args.data_root)
    settings.apply_threads(args.threads)
    rows = []
    out = args.results / 'benchmark'
    out.mkdir(parents=True, exist_ok=True)
    for tag, method, opts in variants:
        for cat in VISA_COURSE:
            seed_everything(0)
            refs, calib = load_references(str(ROOT / 'splits/visa'), args.data_root, cat, 4, 0)
            _, test = load_category(args.data_root, cat)
            ref_images = [load_image(p) for p in refs]
            warmups = [load_image(p) for p in calib[:2]]
            selected = [s for s in test if s.label == 0][:5] + [s for s in test if s.label == 1][:5]
            assert len(selected) == 10
            images = [load_image(s.path) for s in selected]
            method_opts = dict(opts, device=args.device if method == 'anomalydino' else 'cpu')
            if method == 'anomalydino':
                method_opts.update(cache=False, hub_repo=args.hub_repo)
            start = time.perf_counter()
            model = build_method(method, **method_opts)
            synchronize(model.device)
            initialization = time.perf_counter() - start
            start = time.perf_counter()
            model.fit(ref_images, category=cat, dataset='visa', ref_keys=refs)
            synchronize(model.device)
            fit_seconds = time.perf_counter() - start
            for image in warmups:
                model.predict(image)
            model.reset_stats()
            durations = []
            for image in images:
                synchronize(model.device)
                start = time.perf_counter()
                model.predict(image)
                synchronize(model.device)
                durations.append(1000 * (time.perf_counter() - start))
            row = dict(method=tag, category=cat, shots=4, seed=0, images=len(images),
                       initialization_s=initialization, fit_s=fit_seconds,
                       predict_mean_ms=float(np.mean(durations)),
                       predict_median_ms=float(np.median(durations)),
                       peak_memory_mb=model.memory.peak_mb(),
                       memory_measure={'cuda': 'CUDA allocator peak after warmup',
                                       'mps': 'MPS driver allocation, sampled maximum'}.get(
                                           model.device.type, 'process max RSS upper bound, not resettable'),
                       device=str(model.device),
                       model_info=model.model_info(),
                       image_paths=[s.path for s in selected], durations_ms=durations)
            rows.append(row)
            (out / 'cold_inference.json').write_text(json.dumps(rows, indent=2))
            print(f"{tag} {cat}: {row['predict_mean_ms']:.1f} ms/image", flush=True)
            del model, ref_images, images, warmups
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
    flat = [{k: v for k, v in r.items() if k not in ('model_info', 'image_paths', 'durations_ms')}
            for r in rows]
    with (out / 'cold_inference.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(flat[0]))
        writer.writeheader()
        writer.writerows(flat)
    (out / 'protocol.json').write_text(json.dumps(dict(
        source_commit=git_commit(), cache=False, concurrent_experiment_workers=0,
        device=args.device, device_name=device_name(args.device), platform=platform.platform(),
        torch_version=torch.__version__,
        shots=4, seed=0, categories=VISA_COURSE, images_per_category=10,
        warmup_images_per_category=2, cpu_threads=args.threads,
        sampling='First five sorted normal and five sorted anomalous test samples in each category; speed sample, not accuracy evaluation',
        timed_scope='predict() including preprocessing, extraction, scoring, full-resolution map; disk decoding excluded',
        initialization_and_fit='Measured separately; caches disabled for both fit and prediction',
        matrix_timing_caveat='Accuracy-matrix timings may include concurrent jobs and cached extraction-time replay; use this independent benchmark for efficiency claims'
    ), indent=2))
    summary = args.results / 'summary'
    summary.mkdir(parents=True, exist_ok=True)
    for suffix in ['csv', 'md']:
        original = summary / f'efficiency.{suffix}'
        if original.exists():
            original.replace(summary / f'matrix_efficiency_uncontrolled.{suffix}')
    lines = ['Independent cache-disabled benchmark, 4-shot seed 0, six categories.', '',
             'Five normal and five anomalous test images per category, two warmups. '
             'Disk decoding excluded; all prediction stages included. No competing experiment workers.', '',
             f'Device: {device_name(args.device)}; CPU threads: {args.threads}; commit {git_commit()}.', '',
             '| method | mean ms/image | accelerator peak MB |', '|---|---:|---:|']
    efficiency = []
    for tag, _, _ in variants:
        group = [r for r in rows if r['method'] == tag]
        ms = float(np.mean([r['predict_mean_ms'] for r in group]))
        gpu = max(r['peak_memory_mb'] for r in group) if tag.startswith('anomalydino') else None
        efficiency.append(dict(method=tag, shots=4, seed=0, categories=6, images=60,
                               predict_mean_ms=ms, cuda_peak_mb=gpu))
        memory_text = f'{gpu:.1f}' if gpu is not None else 'CPU'
        lines.append(f'| {tag} | {ms:.2f} | {memory_text} |')
    lines += ['', 'CUDA peak is the PyTorch allocator peak after warmup, including model and bank. '
              'CPU RSS in the detailed benchmark is a process-wide upper bound.', '',
              'Original matrix timing is retained as `matrix_efficiency_uncontrolled.csv/.md`. '
              'It may include concurrent workers and cached-time replay; '
              'use the independent benchmark above for efficiency comparisons.']
    (summary / 'efficiency.md').write_text('\n'.join(lines) + '\n')
    with (summary / 'efficiency_cold.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(efficiency[0]))
        writer.writeheader()
        writer.writerows(efficiency)


if __name__ == '__main__':
    main()
