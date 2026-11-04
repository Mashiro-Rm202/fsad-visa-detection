"""Paired comparisons, five real difficult examples and submission demo bundle."""
import argparse
import csv
import json
import shutil
import sys
import zipfile
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fsad.data import COURSE_CATEGORIES, Sample, find_mask, load_image, load_mask
from fsad.viz import make_panel


def package_demo(results):
    """Bundle runnable source, upstream license and reviewed example outputs."""
    bundle = results / "anomaly_demo.zip"
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as z:
        for folder in (ROOT / "fsad", ROOT / "demo", ROOT / "scripts", ROOT / "tests", ROOT / "configs",
                       results / "difficult_examples", results / "demo_run"):
            if not folder.exists():
                continue
            prefix = "representative_outputs" if folder.name == "difficult_examples" else folder.name
            for p in folder.rglob("*"):
                if p.is_file() and "__pycache__" not in p.parts:
                    z.write(p, str(Path(prefix) / p.relative_to(folder)))
        for p in [ROOT / "README.md", ROOT / "requirements.txt", ROOT / "docs/project_brief.pdf"]:
            z.write(p, str(p.relative_to(ROOT)))
        repo = ROOT / "third_party/AnomalyDINO"
        for p in list((repo / "src").glob("*.py")) + [repo / name for name in
                ("LICENSE", "SOURCE_COMMIT", "run_anomalydino.py")]:
            z.write(p, str(p.relative_to(ROOT)))
    return bundle


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results_revised")
    args = ap.parse_args()
    results = Path(args.results)
    out = results / "summary"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    records = {}
    for path in (results / "visa").rglob("metrics.json"):
        r = json.loads(path.read_text())
        method = path.parts[-4]
        rows.append({"method": method, "category": r["category"], "shots": r["shots"],
                     "seed": r["seed"], **r["metrics"], "bank_mb": r["model_info"].get("bank_mb", 0),
                     "bank_patches": r["model_info"].get("bank_patches", 0)})
        records[(method, r["category"], r["shots"], r["seed"])] = (path, r)
    df = pd.DataFrame(rows)
    base = df[df.method == "official_anomalydino"]
    improved = df[df.method == "official_anomalydino_foreground_bank"]
    paired = base.merge(improved, on=["category", "shots", "seed"], suffixes=("_official", "_improved"))
    for metric in ("image_auroc", "pixel_auroc"):
        paired[f"delta_{metric}_pp"] = 100 * (paired[f"{metric}_improved"] - paired[f"{metric}_official"])
    paired["bank_reduction_percent"] = 100 * (1 - paired.bank_mb_improved / paired.bank_mb_official)
    assert len(paired) == 72
    paired.to_csv(out / "paired_improvement.csv", index=False)
    local = df[df.method == "anomalydino"]
    agreement = base.merge(local, on=["category", "shots", "seed"], suffixes=("_official", "_local"))
    for metric in ("image_auroc", "pixel_auroc"):
        agreement[f"delta_{metric}_pp"] = 100 * (agreement[f"{metric}_local"] - agreement[f"{metric}_official"])
    agreement.to_csv(out / "reimplementation_agreement.csv", index=False)
    seeds = df.groupby(["method", "shots", "seed"])[["image_auroc", "pixel_auroc"]].mean().reset_index()
    seeds.to_csv(out / "macro_per_seed.csv", index=False)
    stats = seeds.groupby(["method", "shots"])[["image_auroc", "pixel_auroc"]].agg(["mean", "std"])
    stats.to_csv(out / "macro_mean_std.csv")
    summary = {"paired_runs": len(paired), "improvement": "PCA foreground filtering of reference memory bank",
               "selection_policy": "Chosen before new test evaluation; no test-based hyperparameter search",
               "delta_image_auroc_pp": float(paired.delta_image_auroc_pp.mean()),
               "delta_pixel_auroc_pp": float(paired.delta_pixel_auroc_pp.mean()),
               "mean_bank_reduction_percent": float(paired.bank_reduction_percent.mean()),
               "image_improved_runs": int((paired.delta_image_auroc_pp > 0).sum()),
               "image_worse_runs": int((paired.delta_image_auroc_pp < 0).sum())}
    if not agreement.empty:
        summary["reimplementation_max_abs_image_auroc_delta_pp"] = float(agreement.delta_image_auroc_pp.abs().max())
        summary["reimplementation_max_abs_pixel_auroc_delta_pp"] = float(agreement.delta_pixel_auroc_pp.abs().max())
    # Select actual FN/FP errors at the normal-only threshold, across categories.
    candidates = []
    for cat in COURSE_CATEGORIES:
        path, r = records[("official_anomalydino_foreground_bank", cat, 4, 0)]
        with (path.parent / "scores.csv").open() as f:
            for s in csv.DictReader(f):
                score, label = float(s["score"]), int(s["label"])
                predicted = int(score > r["image_threshold"])
                if predicted != label:
                    candidates.append({**s, "category": cat, "kind": "FN" if label else "FP",
                                       "score": score, "threshold": r["image_threshold"],
                                       "relative_margin": abs(score-r["image_threshold"]) / max(abs(r["image_threshold"]), 1e-8)})
    candidates.sort(key=lambda r: (r["kind"] != "FN", -r["relative_margin"]))
    chosen, used = [], set()
    for r in candidates:
        if r["category"] not in used:
            chosen.append(r)
            used.add(r["category"])
        if len(chosen) == 5:
            break
    for r in candidates:
        if len(chosen) == 5:
            break
        if r not in chosen:
            chosen.append(r)
    assert len(chosen) == 5, "Report the actual number of available errors; do not fabricate cases"
    examples = results / "difficult_examples"
    examples.mkdir(exist_ok=True)
    for i, r in enumerate(chosen, 1):
        image = load_image(r["path"])
        tiles = []
        for method in ("template_diff", "official_anomalydino", "official_anomalydino_foreground_bank"):
            path, meta = records[(method, r["category"], 4, 0)]
            with np.load(path.parent / "maps.npz") as z:
                idx = list(z["paths"]).index(r["path"])
                amap = z["maps"][idx].astype(np.float32)
            sample = Sample(r["path"], int(r["label"]), r["defect_type"], find_mask(r["path"]) if int(r["label"]) else None)
            mask = load_mask(sample, amap.shape)
            label = {"template_diff": "Template difference", "official_anomalydino": "Official DINO",
                     "official_anomalydino_foreground_bank": "Foreground bank"}[method]
            panel = make_panel(image, mask, amap, meta["pixel_threshold"], meta["vmin"], meta["vmax"],
                               titles=("input", "ground truth", label, "red prediction / green GT"))
            tiles.append(panel)
        filename = f"{i:02d}_{r['category']}_{r['kind']}_{Path(r['path']).stem}.jpg"
        cv2.imwrite(str(examples / filename), cv2.cvtColor(np.vstack(tiles), cv2.COLOR_RGB2BGR))
        r["panel"] = filename
        r["notes"] = "Pending visual inspection; FP/FN is measured, cause must be interpreted from image"
    with (examples / "cases.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(chosen[0]))
        writer.writeheader()
        writer.writerows(chosen)
    summary["difficult_examples"] = chosen
    (out / "analysis.json").write_text(json.dumps(summary, indent=2))
    notes = ["# Revised six-category VisA results", "",
             "All main methods use the same sorted 20 calibration files, official reference selections,",
             "448 px shorter-edge input and 256 x 256 shared metric maps. Normal test images are included.",
             "Means are unweighted over categories, then mean/sample standard deviation over seeds 0/1/2.", "",
             f"Paired image AUROC change: {summary['delta_image_auroc_pp']:+.3f} percentage points.",
             f"Paired pixel AUROC change: {summary['delta_pixel_auroc_pp']:+.3f} percentage points.",
             f"Mean reference-bank reduction: {summary['mean_bank_reduction_percent']:.2f}%.", "",
             "Foreground masking can remove legitimate normal details as well as unstable background;",
             "negative deltas are retained. Settings were fixed before these new test results.", "",
             "See overall.csv, per_category.csv, paired_improvement.csv, efficiency_cold.csv and difficult_examples/cases.csv.",
             "Frozen-feature experiment caches accelerate the matrix. Only efficiency_cold.csv reports full uncached inference.",
             "The optional AE (256px) and CLIP (518px) have different resolutions and are separate extensions."]
    (out / "RESULTS.md").write_text("\n".join(notes) + "\n")
    bundle = package_demo(results)
    print(json.dumps({k: v for k, v in summary.items() if k != "difficult_examples"}, indent=2))
    print("Demo bundle:", bundle)


if __name__ == "__main__":
    main()
