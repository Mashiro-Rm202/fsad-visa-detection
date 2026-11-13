"""Run a small, paired sensitivity analysis for the Part 1 template baseline.

The raw run.py outputs may contain local absolute paths. Keep --raw-out outside
the repository; this driver writes only sanitized filenames and metrics to the
experiment archive.
"""
import argparse
import csv
import gzip
import hashlib
import json
import locale
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fsad.data import VISA_COURSE, load_category, sample_references

ARCHIVE = ROOT / "experiments" / "visa6_template_sensitivity_2026-11-13"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def variants():
    rows = []
    for size in (16, 32, 64):
        rows.append((f"thumb{size}", size, 0.5, 0.5))
    for name, w_rgb, w_ssim in (
        ("rgb_only", 1.0, 0.0), ("rgb75_ssim25", 0.75, 0.25),
        ("rgb25_ssim75", 0.25, 0.75), ("ssim_only", 0.0, 1.0),
    ):
        rows.append((name, 32, w_rgb, w_ssim))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--raw-out", required=True, help="local-only directory outside the Git repository")
    ap.add_argument("--device", default="cpu")
    args = ap.parse_args()
    data_root, raw_root = Path(args.data_root).resolve(), Path(args.raw_out).resolve()
    if not data_root.is_dir():
        ap.error(f"data root does not exist: {data_root}")
    if raw_root == ROOT or ROOT in raw_root.parents:
        ap.error("raw outputs must be stored outside the Git repository")
    raw_root.mkdir(parents=True, exist_ok=True)
    ARCHIVE.mkdir(parents=True, exist_ok=True)

    run_rows, pred_rows, calib_rows = [], [], []
    log_lines = []
    for name, thumb, w_rgb, w_ssim in variants():
        cmd = [sys.executable, str(ROOT / "scripts" / "run.py"),
               "--data-root", str(data_root), "--dataset", "visa",
               "--categories", *VISA_COURSE, "--method", "template_diff",
               "--shots", "4", "--seeds", "0", "--eval-size", "256",
               "--device", args.device, "--tag", f"sensitivity_{name}",
               "--out", str(raw_root), "--opt", f"thumbnail_size={thumb}",
               f"w_abs={w_rgb}", f"w_ssim={w_ssim}"]
        proc = subprocess.run(cmd, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT)
        log_lines.extend(line for line in proc.stdout.splitlines()
                         if line.startswith("[") and ("AUROC=" in line or "[run]" in line))
        if proc.returncode:
            (ARCHIVE / "execution.log").write_text("\n".join(log_lines + proc.stdout.splitlines()) + "\n",
                                                   encoding="utf-8")
            raise RuntimeError(f"{name} failed (exit {proc.returncode}); see execution.log")

        for category in VISA_COURSE:
            out = raw_root / "visa" / f"template_diff_sensitivity_{name}" / category / "shot4_seed0"
            result = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
            metrics, efficiency = result["metrics"], result["efficiency"]
            train, test = load_category(str(data_root), category)
            refs, calib = sample_references(train, shots=4, seed=0)
            run_rows.append({
                "variant": name, "category": category, "thumbnail_px": thumb,
                "w_rgb": w_rgb, "w_ssim": w_ssim, "w_grad": 0.0,
                "n_shot": 4, "seed": 0, "n_refs": len(refs), "n_calib": len(calib),
                "n_test": result["n_test"], "image_threshold": result["image_threshold"],
                "pixel_threshold": result["pixel_threshold"],
                "image_auroc": metrics["image_auroc"], "image_ap": metrics["image_ap"],
                "pixel_auroc": metrics["pixel_auroc"], "pixel_ap": metrics["pixel_ap"],
                "aupro_030": metrics["aupro"], "test_fpr": metrics.get("test_fpr"),
                "test_fnr": metrics.get("test_fnr"), "infer_ms_per_image": efficiency["infer_ms"],
                "fit_seconds": efficiency["fit_s"], "references": [Path(p).name for p in refs],
                "calibration": [Path(p).name for p in calib],
                "calibration_scores": result["calibration_scores"],
            })
            with open(out / "scores.csv", newline="", encoding=locale.getpreferredencoding(False)) as stream:
                for row in csv.DictReader(stream):
                    pred_rows.append([name, category, Path(row["path"]).name, row["defect_type"],
                                      row["label"], row["score"], row["pred"]])
            for i, score in enumerate(result["calibration_scores"]):
                calib_rows.append([name, category, Path(calib[i]).name, score])

    fields = list(run_rows[0])
    with open(ARCHIVE / "runs.jsonl", "w", encoding="utf-8", newline="\n") as stream:
        for row in run_rows:
            stream.write(json.dumps(row, sort_keys=True) + "\n")
    with open(ARCHIVE / "summary_by_category.csv", "w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=[f for f in fields if f not in ("references", "calibration", "calibration_scores")])
        writer.writeheader()
        writer.writerows([{k: v for k, v in row.items() if k in writer.fieldnames} for row in run_rows])
    with gzip.open(ARCHIVE / "predictions.csv.gz", "wt", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["variant", "category", "image", "defect_type", "label", "image_score", "predicted_ng"])
        writer.writerows(pred_rows)
    with open(ARCHIVE / "calibration_scores.csv", "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["variant", "category", "image", "image_score"])
        writer.writerows(calib_rows)

    manifest = {
        "completed_utc": datetime.now(timezone.utc).isoformat(),
        "experiment_start_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "source_sha256": sha256(ROOT / "fsad" / "methods" / "template_diff.py"),
        "runner_sha256": sha256(ROOT / "scripts" / "run_template_sensitivity.py"),
        "analysis_sha256": sha256(ARCHIVE / "analyze.py"),
        "python": sys.version, "platform": sys.platform,
        "numpy": __import__("numpy").__version__, "opencv": __import__("cv2").__version__,
        "protocol": {"categories": VISA_COURSE, "shots": 4, "seed": 0, "calibration_normals": 20,
                     "image_threshold_percentile": 95, "eval_size": 256,
                     "alignment": "ECC affine", "opening": 3, "sigma": 4.0,
                     "test_split": "official VisA 1cls", "device": args.device},
        "variants": [{"name": n, "thumbnail_px": t, "w_rgb": r, "w_ssim": s}
                     for n, t, r, s in variants()],
        "data_filename_manifest_sha256": {},
        "records": len(run_rows), "predictions": len(pred_rows),
        "note": "Raw outputs remain outside Git because upstream run.py stores local absolute paths.",
    }
    for category in VISA_COURSE:
        _, test = load_category(str(data_root), category)
        names = sorted(Path(s.path).name for s in test)
        manifest["data_filename_manifest_sha256"][category] = hashlib.sha256("\n".join(names).encode()).hexdigest()
    (ARCHIVE / "environment.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (ARCHIVE / "execution.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    print(f"Wrote {len(run_rows)} category records and {len(pred_rows)} predictions to {ARCHIVE}")


if __name__ == "__main__":
    main()
