"""Interactive demo: product image -> anomaly score, OK/NG decision and heatmap.

References come either from a dataset category or from uploaded normal images.
With a dataset category the protocol of the brief is used: references follow the
official AnomalyDINO rule, and the OK/NG threshold is the 95th percentile of the
image scores of the first 20 sorted train/good images (calibration only, never
references). With uploads, the threshold comes from leave-one-out scoring of the uploads.

  python demo/app.py --data-root data/VisA_pytorch/1cls
"""
import argparse
import sys
from functools import lru_cache
from pathlib import Path

import gradio as gr
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fsad.data import N_CALIB, list_categories, load_category, load_image, sample_references  # noqa: E402
from fsad.methods import build_method  # noqa: E402
from fsad.metrics import threshold_at_fpr  # noqa: E402
from fsad.viz import binarize, colorize, draw_contours, overlay  # noqa: E402

ARGS = None
DEMO_METHODS = ["anomalydino", "template_diff"]


@lru_cache(maxsize=2)
def get_method(name: str):
    return build_method(name, device=ARGS.device)


def calibrate(method, refs, normals, category, dataset):
    """Fits on `refs`, then scores held-out `normals`: returns (image scores, subsampled pixel scores)."""
    method.fit([load_image(p) for p in refs], category=category, dataset=dataset, ref_keys=list(refs))
    scores, pixels = [], []
    for p in normals:
        s, amap = method.predict(load_image(p), key=p)
        scores.append(s)
        pixels.append(amap[::4, ::4].ravel())
    pixels = np.concatenate(pixels)
    return scores, pixels


def analyze(test_image, method_name, source, category, shots, seed, uploads, percentile, manual_thr):
    if test_image is None:
        raise gr.Error("Please upload a test image.")
    method = get_method(method_name)

    if source == "Dataset category":
        if not ARGS.data_root:
            raise gr.Error("Start the demo with --data-root to use dataset references.")
        train_good, _ = load_category(ARGS.data_root, category)
        refs, calib = sample_references(train_good, int(shots), int(seed), n_calib=N_CALIB)
        val_scores, val_pixels = calibrate(method, refs, calib, category, ARGS.dataset)
    else:
        paths = [f if isinstance(f, str) else f.name for f in (uploads or [])]
        if len(paths) < 2:
            raise gr.Error("Upload at least 2 normal reference images.")
        val_scores, val_pixels = [], []
        for i, held_out in enumerate(paths):  # leave-one-out calibration
            s, p = calibrate(method, paths[:i] + paths[i + 1:], [held_out], "custom", "custom")
            val_scores += s
            val_pixels.append(p)
        val_pixels = np.concatenate(val_pixels)
        method.fit([load_image(p) for p in paths], category="custom", dataset="custom", ref_keys=paths)

    img_thr = float(manual_thr) if manual_thr and manual_thr > 0 else \
        float(np.percentile(np.asarray(val_scores, np.float64), percentile))
    pix_thr = threshold_at_fpr(val_pixels, 0.01)
    score, amap = method.predict(np.ascontiguousarray(test_image[..., :3]))

    vmin = float(np.median(val_pixels))
    vmax = float(max(np.quantile(amap, 0.999), pix_thr * 1.5))
    pred = binarize(amap, pix_thr, min_area=int((min(amap.shape) / 64) ** 2))
    decision = "NG (anomalous)" if score > img_thr else "OK (normal)"
    summary = (f"### {decision}\n\n| | value |\n|---|---|\n| anomaly score | {score:.4f} |\n"
               f"| image threshold | {img_thr:.4f} |\n| method | {method_name} |\n"
               f"| calibration normals | {len(val_scores)} |\n"
               f"| threshold rule | {'manual' if manual_thr and manual_thr > 0 else f'{percentile:g}th percentile'} |")
    return summary, overlay(test_image[..., :3], amap, vmin, vmax), colorize(amap, vmin, vmax), \
        draw_contours(test_image[..., :3], pred, color=(255, 0, 0), thickness=3)


def build_ui():
    categories = list_categories(ARGS.data_root) if ARGS.data_root else []
    with gr.Blocks(title="Few-Shot Anomaly Detection") as demo:
        gr.Markdown("# Few-Shot Industrial Anomaly Detection\nUpload a product image; references are "
                    "a few defect-free images from a dataset category or your own uploads.")
        with gr.Row():
            with gr.Column(scale=1):
                test_image = gr.Image(label="Test image", type="numpy")
                method = gr.Dropdown(DEMO_METHODS, value="anomalydino", label="Method")
                source = gr.Radio(["Dataset category", "Upload references"],
                                  value="Dataset category" if categories else "Upload references",
                                  label="Normal references")
                category = gr.Dropdown(categories, value=categories[0] if categories else None, label="Category")
                with gr.Row():
                    shots = gr.Slider(1, 8, value=4, step=1, label="Shots")
                    seed = gr.Number(value=0, precision=0, label="Seed")
                uploads = gr.File(file_count="multiple", type="filepath", label="Normal reference images")
                percentile = gr.Slider(50, 100, value=95, step=1, label="Threshold percentile of calibration scores")
                manual_thr = gr.Number(value=0, label="Manual threshold (0 = calibrated)")
                run = gr.Button("Detect", variant="primary")
            with gr.Column(scale=2):
                summary = gr.Markdown()
                with gr.Row():
                    over = gr.Image(label="Heatmap overlay")
                    heat = gr.Image(label="Anomaly map")
                    mask = gr.Image(label="Predicted defect region")
        run.click(analyze, [test_image, method, source, category, shots, seed, uploads, percentile, manual_thr],
                  [summary, over, heat, mask])
    return demo


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", default=None)
    ap.add_argument("--dataset", default="visa")
    ap.add_argument("--device", default="auto")
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--share", action="store_true")
    ARGS = ap.parse_args()
    build_ui().launch(server_port=ARGS.port, share=ARGS.share)
