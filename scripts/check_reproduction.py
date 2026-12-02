"""Compare a fresh run with the published archive (reproduction check on another machine).

Every run folder found under --results (<method>/<category>/shotK_seedS/metrics.json +
scores.csv, as written by scripts/run.py) is matched with the archived run of the same
method, category, shot count and seed, and compared per test image:

* image AUROC, image threshold and pixel AUROC (absolute difference in AUROC points);
* the largest per-image score difference and the number of changed OK/NG decisions.

    python scripts/check_reproduction.py --results results/repro/visa
    python scripts/check_reproduction.py --results results/repro/visa --archive experiments/visa6_round3_2026-11-13

Exit status 1 if any image AUROC differs by more than --tol points (default 0.1).
Small differences are expected across GPUs, drivers and library versions; the report
lists them so they can be judged, instead of hiding them.
"""
import argparse
import csv
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]


def key_of(method, tag, category, shots, seed):
    return (method + ("_" + tag if tag else ""), category, int(shots), int(seed))


def image_id(path):
    parts = str(path).replace("\\", "/").rsplit("/", 2)  # plain string ops: called for every archived row
    return f"{parts[-2]}/{parts[-1]}"  # e.g. anomaly/027.JPG (bad/ and anomaly/ are treated alike below)


def norm(identifier):
    folder, name = identifier.split("/")
    return ("defect" if folder in ("anomaly", "bad") else folder) + "/" + name


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True, help="results/<dataset> folder of the new run")
    ap.add_argument("--archive", default=str(ROOT / "experiments/visa6_userplan_2026-11-04"))
    ap.add_argument("--tol", type=float, default=0.1, help="allowed image-AUROC difference in points")
    args = ap.parse_args()
    archive = Path(args.archive)

    runs = {}
    for line in (archive / "runs.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        runs[key_of(r["method"], r["tag"], r["category"], r["shots"], r["seed"])] = r
    preds = defaultdict(dict)
    with gzip.open(archive / "predictions.csv.gz", "rt", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            k = (row["method"], row["category"], int(row["shots"]), int(row["seed"]))
            preds[k][norm(image_id(row["path"]))] = float(row["score"])

    rows, worst = [], 0.0
    for metrics_file in sorted(Path(args.results).glob("*/*/shot*_seed*/metrics.json")):
        m = json.loads(metrics_file.read_text())
        k = key_of(m["method"], m["tag"], m["category"], m["shots"], m["seed"])
        if k not in runs:
            print(f"[skip] {k}: not in {archive.name}")
            continue
        a = runs[k]
        with open(metrics_file.parent / "scores.csv") as fh:
            new_rows = list(csv.DictReader(fh))
        new = {norm(image_id(r["path"])): float(r["score"]) for r in new_rows}
        labels = {norm(image_id(r["path"])): int(r["label"]) for r in new_rows}
        old = preds[k]
        if set(new) != set(old):
            sys.exit(f"{k}: test images differ from the archive ({len(new)} vs {len(old)})")
        names = sorted(new)
        dscore = max(abs(new[n] - old[n]) for n in names)
        flips = sum((new[n] > m["image_threshold"]) != (old[n] > a["image_threshold"]) for n in names)
        y = [labels[n] for n in names]
        new_auroc = roc_auc_score(y, [new[n] for n in names])  # recomputed, not read from metrics.json
        old_auroc = roc_auc_score(y, [old[n] for n in names])
        require_close = abs(old_auroc - a["metrics"]["image_auroc"]) < 1e-12
        if not require_close:
            sys.exit(f"{k}: archive predictions and metrics disagree")
        d_iauroc = 100 * (new_auroc - old_auroc)
        d_pauroc = 100 * (m["metrics"]["pixel_auroc"] - a["metrics"]["pixel_auroc"])
        worst = max(worst, abs(d_iauroc))
        rows.append((k[0], k[1], k[2], k[3], 100 * new_auroc, d_iauroc, d_pauroc,
                     m["image_threshold"] - a["image_threshold"], dscore, flips, len(names)))
    if not rows:
        sys.exit(f"No matching run folders under {args.results}")
    print(f"{'method':28s} {'category':11s} k s  I-AUROC  dI-AUROC dP-AUROC  d-thr     max|d-score| flips")
    for r in rows:
        print(f"{r[0]:28s} {r[1]:11s} {r[2]} {r[3]}  {r[4]:7.2f}  {r[5]:+8.3f} {r[6]:+8.3f}  {r[7]:+.2e}  {r[8]:.2e}    {r[9]}/{r[10]}")
    print(f"\n{len(rows)} runs compared; largest image-AUROC difference {worst:.3f} points (tolerance {args.tol}).")
    sys.exit(0 if worst <= args.tol else 1)


if __name__ == "__main__":
    main()
