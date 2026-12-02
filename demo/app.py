"""Interactive demo: product image -> anomaly score, OK/NG decision and heatmap.

References come either from a dataset category or from uploaded normal images.
With a dataset category the protocol of the brief is used: references follow the
official AnomalyDINO rule, and the OK/NG threshold is the 95th percentile of the
image scores of the first 20 sorted train/good images (calibration only, never
references). With uploads, the threshold comes from leave-one-out scoring of the uploads.

Methods: the Part 3 model (AnomalyDINO with 448+672 multi-resolution fusion, default),
AnomalyDINO with the official settings (448) and the Part 1 template difference.

  python demo/app.py --data-root data/VisA_pytorch/1cls
  python demo/app.py      # with FSAD_DATA_ROOT / FSAD_DINOV2_HUB set in configs/local.env
"""
import argparse
import sys
from functools import lru_cache
from pathlib import Path

import gradio as gr
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fsad.data import N_CALIB, list_categories, load_category, load_image, sample_references  # noqa: E402
from fsad import settings  # noqa: E402
from fsad.methods import build_method  # noqa: E402
from fsad.metrics import threshold_at_fpr  # noqa: E402
from fsad.viz import binarize, colorize, draw_contours, overlay  # noqa: E402

ARGS = None
LAST_CATEGORY = {}  # method label -> category whose features the method has cached
# label -> (method, options); the same presets as the reported experiments
DEMO_METHODS = {
    "Part 3: AnomalyDINO + 448/672 fusion": ("anomalydino", {"resolutions": [448, 672]}),
    "Part 2: AnomalyDINO (official settings, 448)": ("anomalydino", {}),
    "Part 1: template difference (ECC)": ("template_diff", {}),
}
DEFAULT_METHOD = next(iter(DEMO_METHODS))


@lru_cache(maxsize=len(DEMO_METHODS))
def get_method(label: str):
    name, opts = DEMO_METHODS[label]
    opts = dict(opts)
    if name == "anomalydino" and ARGS.hub_repo:
        opts["hub_repo"] = str(Path(ARGS.hub_repo).expanduser())
    return build_method(name, device=ARGS.device, **opts)


def random_test_image(category):
    """Picks a random test image of the category (for live demos); shows its ground truth."""
    if not ARGS.data_root or not category:
        raise gr.Error("Start the demo with --data-root and choose a category.")
    _, test = load_category(ARGS.data_root, category)
    s = test[np.random.default_rng().integers(len(test))]
    truth = "defect" if s.label else "normal"
    return load_image(s.path), f"Ground truth of `{Path(s.path).name}`: **{truth}** ({s.defect_type})"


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
    key = category if source == "Dataset category" else "custom"
    if LAST_CATEGORY.get(method_name) != key:  # features are cached per image; keep one category
        method.clear_cache()
        LAST_CATEGORY[method_name] = key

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
               f"| references | {int(shots) if source == 'Dataset category' else f'{len(paths)} uploads'} |\n"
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
                with gr.Row():
                    pick = gr.Button("Random test image of the category")
                truth = gr.Markdown()
                method = gr.Dropdown(list(DEMO_METHODS), value=DEFAULT_METHOD, label="Method")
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
        pick.click(random_test_image, [category], [test_image, truth])
        test_image.upload(lambda: "", None, truth)  # a new upload has no known ground truth
        test_image.clear(lambda: "", None, truth)
        run.click(analyze, [test_image, method, source, category, shots, seed, uploads, percentile, manual_thr],
                  [summary, over, heat, mask])
    return demo


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", default=settings.DATA_ROOT, help="default: FSAD_DATA_ROOT")
    ap.add_argument("--dataset", default="visa")
    ap.add_argument("--device", default=settings.DEVICE, help="default: FSAD_DEVICE or auto")
    ap.add_argument("--hub-repo", default=None, help="local DINOv2 torch.hub directory (default: FSAD_DINOV2_HUB)")
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--share", action="store_true")
    ARGS = ap.parse_args()
    build_ui().launch(server_port=ARGS.port, share=ARGS.share)
