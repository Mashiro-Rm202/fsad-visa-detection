"""Export compact, portable evidence from the audited revised experiment run."""
import argparse
import csv
import gzip
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path


def portable(value):
    if isinstance(value, dict):
        return {k: portable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [portable(v) for v in value]
    if isinstance(value, str):
        for prefix, replacement in (
            ("/home/xzx/fsad_resources/data/visa/", ""),
            ("/mnt/d/project_run/third_party/", "third_party/"),
            ("results_revised/", ""),
        ):
            value = value.replace(prefix, replacement)
    return value


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", type=Path, default=Path("results_revised"))
    ap.add_argument("--out", type=Path, default=Path("experiments/visa6_2026-11-04"))
    args = ap.parse_args()
    source, out = args.results, args.out
    audit = json.loads((source / "audit.json").read_text())
    assert audit["status"] == "passed" and audit["expected_runs"] == 306
    out.mkdir(parents=True, exist_ok=True)
    for part in ("summary", "difficult_examples", "demo_run"):
        target = out / part
        target.mkdir(exist_ok=True)
        for p in sorted((source / part).iterdir()):
            if not p.is_file() or (part == "demo_run" and p.name == "input.JPG"):
                continue
            if p.suffix == ".json":
                data = portable(json.loads(p.read_text()))
                if part == "demo_run":
                    data.pop("server", None)
                    data.pop("bundle", None)
                (target / p.name).write_text(json.dumps(data, indent=2), encoding="utf-8")
            elif p.suffix in (".md", ".csv"):
                (target / p.name).write_text(portable(p.read_text()), encoding="utf-8")
            else:
                shutil.copy2(p, target / p.name)
    audit.pop("old_project_deleted", None)
    (out / "audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    environment = json.loads((source / "environment.json").read_text())
    environment.pop("executable", None)
    (out / "environment.json").write_text(json.dumps(environment, indent=2), encoding="utf-8")
    demo = portable(json.loads((source / "demo_smoke.json").read_text()))
    demo.pop("server", None)
    demo.pop("bundle", None)
    (out / "demo_smoke.json").write_text(json.dumps(demo, indent=2), encoding="utf-8")
    metrics = sorted((source / "visa").glob("*/*/shot*/metrics.json"))
    assert len(metrics) == 306
    counts, predictions = Counter(), 0
    columns = ["method", "category", "shots", "seed", "path", "defect_type", "label", "score", "pred"]
    # A fixed gzip timestamp makes repeated exports byte-for-byte reproducible.
    import io
    with (out / "runs.jsonl").open("w", encoding="utf-8") as runs, \
            (out / "predictions.csv.gz").open("wb") as binary, \
            gzip.GzipFile(filename="", fileobj=binary, mode="wb", mtime=0) as compressed, \
            io.TextIOWrapper(compressed, encoding="utf-8", newline="") as text:
        writer = csv.DictWriter(text, fieldnames=columns)
        writer.writeheader()
        for p in metrics:
            r = portable(json.loads(p.read_text()))
            method = p.parts[-4]
            r["variant"] = method
            counts[method] += 1
            runs.write(json.dumps(r, separators=(",", ":")) + "\n")
            with (p.parent / "scores.csv").open() as f:
                rows = list(csv.DictReader(f))
            assert len(rows) == r["n_test"]
            for row in rows:
                writer.writerow({"method": method, "category": r["category"],
                                 "shots": r["shots"], "seed": r["seed"], **portable(row)})
                predictions += 1
    files = {}
    for p in sorted(out.rglob("*")):
        if p.is_file() and p.name != "manifest.json":
            files[p.relative_to(out).as_posix()] = {
                "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
    manifest = {"schema_version": 1, "experiment_date": "2026-11-04",
                "protocol": audit["protocol"], "runs": 306,
                "configurations": dict(counts), "predictions": predictions,
                "path_policy": "Image, reference and calibration paths are relative to the converted VisA root",
                "excluded": ["datasets", "weights", "full-resolution raw outputs", "all maps.npz", "local progress display"],
                "files": files}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({"runs": 306, "predictions": predictions, "files": len(files),
                      "bytes": sum(v["bytes"] for v in files.values()), "out": str(out)}, indent=2))


if __name__ == "__main__":
    main()
