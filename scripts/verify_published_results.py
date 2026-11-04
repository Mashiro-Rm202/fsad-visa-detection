"""Verify published file hashes, paired references and all image AUROCs offline."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--evidence", type=Path, default=Path("experiments/visa6_2026-11-04"))
    args = ap.parse_args()
    root = args.evidence
    manifest = json.loads((root / "manifest.json").read_text())
    for name, record in manifest["files"].items():
        path = root / name
        assert path.stat().st_size == record["bytes"], name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"], name
    records = [json.loads(line) for line in (root / "runs.jsonl").read_text().splitlines()]
    predictions = defaultdict(list)
    with gzip.open(root / "predictions.csv.gz", "rt", newline="") as f:
        for r in csv.DictReader(f):
            predictions[(r["method"], r["category"], int(r["shots"]), int(r["seed"]))].append(r)
    paired = {}
    total = 0
    for r in records:
        key = (r["variant"], r["category"], r["shots"], r["seed"])
        rows = predictions[key]
        assert len(rows) == r["n_test"], key
        labels, scores = [int(x["label"]) for x in rows], [float(x["score"]) for x in rows]
        assert abs(roc_auc_score(labels, scores) - r["metrics"]["image_auroc"]) < 1e-12, key
        assert len(r["validation"]) == 20 and not set(r["references"]) & set(r["validation"]), key
        assert abs(np.quantile(r["calibration_scores"], .95) - r["image_threshold"]) < 1e-12, key
        assert all(int(x["pred"]) == int(float(x["score"]) > r["image_threshold"]) for x in rows), key
        if r["variant"] in ["template_diff", "anomalydino", "official_anomalydino", "official_anomalydino_foreground_bank"]:
            pair = (r["category"], r["shots"], r["seed"])
            value = (r["references"], r["validation"])
            assert paired.setdefault(pair, value) == value, key
        total += len(rows)
    assert len(records) == manifest["runs"] == 306
    assert total == manifest["predictions"]
    print(f"Published evidence verified: {len(records)} runs, {total} predictions, {len(manifest['files'])} file hashes; all image AUROCs match")


if __name__ == "__main__":
    main()
