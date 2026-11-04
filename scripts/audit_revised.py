"""Validate source provenance, official VisA split and complete paired results."""
import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fsad.data import COURSE_CATEGORIES, PROTOCOL, load_category, sample_references


def audit_data(raw, converted):
    expected = {}
    with (raw / "split_csv/1cls.csv").open() as f:
        for r in csv.DictReader(f):
            if r["object"] not in COURSE_CATEGORIES:
                continue
            label = "good" if r["label"] == "normal" else "anomaly"
            path = converted / r["object"] / r["split"] / label / Path(r["image"]).name
            assert path.is_file(), f"Missing data: {path}"
            assert hashlib.sha256(path.read_bytes()).digest() == hashlib.sha256((raw / r["image"]).read_bytes()).digest(), path
            if label == "anomaly":
                mask = converted / r["object"] / "ground_truth/anomaly" / (path.stem + "_mask.png")
                assert np.array_equal(np.array(Image.open(mask).convert("L")) > 0,
                                      np.array(Image.open(raw / r["mask"]).convert("L")) > 0), mask
            expected[str(path)] = (r["object"], r["split"], label)
    counts = Counter(v for v in expected.values())
    for cat in COURSE_CATEGORIES:
        train, test = load_category(str(converted), cat)
        actual = set(train) | {s.path for s in test}
        assert actual == {p for p, v in expected.items() if v[0] == cat}, cat
        for k in (1, 2, 4, 8):
            for seed in (0, 1, 2):
                refs, val = sample_references(train, k, seed, 20)
                assert not set(refs) & set(val)
    return {"/".join(k): v for k, v in sorted(counts.items())}


def audit_results(results, converted, optional):
    required = ["template_diff", "official_anomalydino", "official_anomalydino_foreground_bank"]
    if optional:
        required.append("anomalydino")
    runs = {}
    for p in (results / "visa").rglob("metrics.json"):
        r = json.loads(p.read_text())
        assert r["protocol"] == PROTOCOL, p
        key = (p.parts[-4], r["category"], r["shots"], r["seed"])
        assert key not in runs, key
        runs[key] = r
        train, test = load_category(str(converted), r["category"])
        refs, val = sample_references(train, r["shots"], r["seed"], 20)
        assert r["references"] == refs and r["validation"] == val, p
        assert r["n_test"] == len(test), p
        assert all(np.isfinite(x) for x in r["metrics"].values()), p
        assert abs(r["image_threshold"] - np.quantile(r["calibration_scores"], .95)) < 1e-12, p
        with (p.parent / "scores.csv").open() as f:
            scores = list(csv.DictReader(f))
        assert [x["path"] for x in scores] == [s.path for s in test], p
        assert [int(x["label"]) for x in scores] == [s.label for s in test], p
        with np.load(p.parent / "maps.npz") as z:
            maps = z["maps"]
            assert len(maps) == len(test) and np.isfinite(maps).all(), p
            assert list(z["paths"]) == [s.path for s in test], p
    for method in required:
        for cat in COURSE_CATEGORIES:
            for k in (1, 2, 4, 8):
                for seed in (0, 1, 2):
                    assert (method, cat, k, seed) in runs, (method, cat, k, seed)
    if optional:
        for cat in COURSE_CATEGORIES:
            for k in (-1, 8):
                assert ("autoencoder", cat, k, 0) in runs
            r = runs[("anomalyclip", cat, 0, 0)]
            assert r["opts"]["test_dataset"] == "visa"
            assert "9_12_4_multiscale_visa" in r["model_info"]["checkpoint"]
    return dict(Counter(k[0] for k in runs))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--resources", default="/home/xzx/fsad_resources")
    ap.add_argument("--results", default="results_revised")
    ap.add_argument("--data-only", action="store_true")
    ap.add_argument("--required-only", action="store_true")
    args = ap.parse_args()
    results = Path(args.results)
    resources = Path(args.resources)
    report = {"protocol": PROTOCOL, "old_project_deleted": not Path("/home/xzx/project2_fsad").exists(),
              "data_counts": audit_data(resources / "data/VisA_20220922", resources / "data/visa")}
    source = json.loads((ROOT / "configs/official_sources.json").read_text(encoding="utf-8-sig"))
    assert (ROOT / "third_party/AnomalyDINO/SOURCE_COMMIT").read_text().strip() == source["commit"]
    for relative, expected in source["source_hashes"].items():
        assert hashlib.sha256((ROOT / "third_party/AnomalyDINO" / relative).read_bytes()).hexdigest() == expected
    report["official_source_unchanged"] = True
    if not args.data_only:
        report["completed_runs"] = audit_results(results, resources / "data/visa", not args.required_only)
        report["expected_runs"] = 216 if args.required_only else 306
        assert sum(report["completed_runs"].values()) == report["expected_runs"]
    report["status"] = "passed"
    target = results / ("dataset_audit.json" if args.data_only else "audit.json")
    target.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
