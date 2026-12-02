"""Verify every published result archive without data, model weights or a GPU.

Round 1 is checked by `verify_published_results.py` (called from here). Rounds 2 and 3
and the Part 1 sensitivity study are checked here:

* every file listed in the archive manifest has the recorded SHA-256. A text file also
  passes if its LF or CRLF form has the recorded hash: the sensitivity manifest was
  written on Windows with CRLF line endings while git stores LF, and a Windows checkout
  (core.autocrlf) turns LF into CRLF;
* the run matrix is complete and has no duplicates; every run uses the published
  reference and calibration lists (``splits/visa`` or ``splits/visa_extra``) and no
  reference is a calibration image;
* image AUROC and image AP recomputed from the per-image predictions equal the stored
  metrics, and every OK/NG decision equals ``score > threshold``;
* round 2: every stored threshold is the 95th percentile of its 20 calibration scores;
  sensitivity: the same, from the scores stored in ``runs.jsonl``.

Pixel metrics are only range-checked: the archives contain no full-resolution maps.

    python scripts/verify_all_archives.py              # all four archives
    python scripts/verify_all_archives.py --skip-round1
"""
import argparse
import gzip
import csv
import hashlib
import json
import subprocess
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path, PurePosixPath

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments"
COURSE = ("candle", "capsules", "cashew", "chewinggum", "fryum", "pipe_fryum")
EXTRA = ("macaroni1", "macaroni2", "pcb1", "pcb2", "pcb3", "pcb4")
GRID = [(k, s) for k in (1, 2, 4, 8) for s in (0, 1, 2)]
TOL = 1e-12


class Failed(Exception):
    pass


def require(cond, msg):
    if not cond:
        raise Failed(msg)


def name(p):
    return PurePosixPath(str(p).replace("\\", "/")).name


@lru_cache(maxsize=None)
def split_list(category, k, seed):
    base = ROOT / ("splits/visa" if category in COURSE else "splits/visa_extra")
    return (base / f"shot{k}_seed{seed}" / f"{category}.txt").read_text(encoding="utf-8").splitlines()


@lru_cache(maxsize=None)
def calib_list(category):
    base = ROOT / ("splits/visa" if category in COURSE else "splits/visa_extra")
    return (base / "calibration" / f"{category}.txt").read_text(encoding="utf-8").splitlines()


def check_hashes(folder, table, optional=()):
    n = 0
    for rel, expected in table.items():
        expected = expected["sha256"] if isinstance(expected, dict) else expected
        path = folder / rel
        if rel in optional and not path.exists():
            continue
        require(path.exists(), f"{folder.name}: listed file missing: {rel}")
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest != expected and b"\0" not in data[:4096]:  # text file: try the other line ending
            lf = data.replace(b"\r\n", b"\n")
            if hashlib.sha256(lf).hexdigest() == expected:
                digest = expected
            else:
                digest = hashlib.sha256(lf.replace(b"\n", b"\r\n")).hexdigest()
        require(digest == expected, f"{folder.name}: hash mismatch: {rel}")
        n += 1
    return n


def read_predictions(folder):
    """Groups the per-image predictions by run as compact (file name, label, score, pred) tuples."""
    groups = defaultdict(list)
    with gzip.open(folder / "predictions.csv.gz", "rt", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            groups[(row["method"], row["category"], int(row["shots"]), int(row["seed"]))].append(
                (name(row["path"]), int(row["label"]), float(row["score"]), int(row["pred"])))
    return groups


def check_runs(folder, expected_counts):
    """Common checks of rounds 2 and 3 (runs.jsonl + predictions.csv.gz)."""
    records = {}
    for line in (folder / "runs.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        method = r["method"] + ("_" + r["tag"] if r["tag"] else "")
        key = (method, r["category"], r["shots"], r["seed"])
        require(key not in records, f"{folder.name}: duplicate run {key}")
        records[key] = r
        refs, calib = split_list(r["category"], r["shots"], r["seed"]), calib_list(r["category"])
        require([name(p) for p in r["references"]] == refs, f"{folder.name}: references differ {key}")
        require([name(p) for p in r["calibration"]] == calib, f"{folder.name}: calibration differs {key}")
        require(len(refs) == r["shots"] and len(calib) == 20 and not set(refs) & set(calib),
                f"{folder.name}: split size or leakage {key}")
        require(r["eval_size"] == 256 and r["pro_limit"] == 0.3, f"{folder.name}: protocol {key}")
        for m in ("image_auroc", "image_ap", "pixel_auroc", "pixel_ap", "aupro"):
            v = r["metrics"][m]
            require(np.isfinite(v) and 0 <= v <= 1, f"{folder.name}: invalid {m} {key}")
    counts = Counter(k[0] for k in records)
    require(dict(counts) == expected_counts, f"{folder.name}: run matrix {dict(counts)}")

    groups = read_predictions(folder)
    require(set(groups) == set(records), f"{folder.name}: prediction groups differ from runs")
    n_pred, test_ids = 0, {}
    for key, rows in groups.items():
        r = records[key]
        ids = [(x[0], x[1]) for x in rows]
        require(len(ids) == len(set(ids)) == r["n_test"], f"{folder.name}: test set size {key}")
        test_ids.setdefault(key[1], set(ids))
        require(set(ids) == test_ids[key[1]], f"{folder.name}: test images differ {key}")
        y = np.array([i[1] for i in ids])
        s = np.array([x[2] for x in rows])
        require(np.isfinite(s).all(), f"{folder.name}: non-finite score {key}")
        require(abs(roc_auc_score(y, s) - r["metrics"]["image_auroc"]) < TOL, f"{folder.name}: AUROC {key}")
        require(abs(average_precision_score(y, s) - r["metrics"]["image_ap"]) < TOL, f"{folder.name}: AP {key}")
        t = r["image_threshold"]
        require(all(x[3] == int(x[2] > t) for x in rows), f"{folder.name}: OK/NG {key}")
        n_pred += len(rows)
    return records, n_pred


def round2():
    folder = EXP / "visa6_round2_2026-11-06"
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    n_files = check_hashes(folder, manifest)
    tags = ("A_coreset10", "A_half", "A_max", "A_norot672", "layers8_11", "max448")
    expected = {f"anomalydino_{t}": 72 for t in tags}
    expected.update({"template_diff_ecc_check": 72, "template_diff_orb": 72})
    records, n_pred = check_runs(folder, expected)
    audit = json.loads((folder / "audit.json").read_text(encoding="utf-8"))
    require(len(records) == audit["new_configurations"] == 576, "round 2: run total")
    require(n_pred == audit["test_predictions"] == 92160, "round 2: prediction total")
    # Calibration scores re-computed in round 2 for the 448 and fusion models of round 1:
    # the 95th percentile must give the threshold that round 1 used.
    round1 = {}
    for line in (EXP / "visa6_userplan_2026-11-04/runs.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        round1[(r["method"], r["tag"], r["category"], r["shots"], r["seed"])] = r["image_threshold"]
    n_cal = 0
    for line in (folder / "calibration_scores.jsonl").read_text(encoding="utf-8").splitlines():
        c = json.loads(line)
        key = (c["method"], c["tag"], c["category"], c["shots"], c["seed"])
        scores = np.array(list(c["calibration"].values()))
        require(len(scores) == 20 and list(c["calibration"]) == calib_list(c["category"]),
                f"round 2: calibration images {key}")
        require(abs(np.percentile(scores, 95) - round1[key]) < 1e-9, f"round 2: threshold {key}")
        n_cal += 1
    require(n_cal == audit["calibration_rechecks"] == 144, "round 2: calibration rechecks")
    return {"runs": len(records), "predictions": n_pred, "file_hashes": n_files, "thresholds_recomputed": n_cal}


def round3():
    folder = EXP / "visa6_round3_2026-11-13"
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    n_files = check_hashes(folder, manifest)
    expected = {"anomalydino": 72, "anomalydino_A_res448_672": 72, "template_diff": 72,
                "anomalydino_check448": 4, "anomalydino_checkA_coreset100": 4, "template_diff_checkTD": 4}
    for b in ("25", "50"):
        expected[f"anomalydino_A_coreset{b}"] = 72
    for b in ("10", "25", "50"):
        expected[f"anomalydino_A_random{b}"] = 72
    for p in ("blur", "brightness", "jpeg", "noise", "rotate"):
        for m in ("anomalydino_rob_", "anomalydino_A_rob_", "template_diff_rob_"):
            expected[m + p] = 72
    records, n_pred = check_runs(folder, expected)
    audit = json.loads((folder / "audit.json").read_text(encoding="utf-8"))
    require(len(records) == audit["configurations"] == 1668, "round 3: run total")
    require(n_pred == audit["per_image_predictions"] == 276072, "round 3: prediction total")
    extra = {k for k in records if k[1] in EXTRA}
    require(len(extra) == 216, "round 3: held-out matrix")
    return {"runs": len(records), "predictions": n_pred, "file_hashes": n_files, "held_out_runs": len(extra)}


def sensitivity():
    folder = EXP / "visa6_template_sensitivity_2026-11-13"
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    n_files = check_hashes(folder, manifest["files_sha256"], optional={"__pycache__/analyze.cpython-311.pyc"})
    runs = [json.loads(l) for l in (folder / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
    variants = {"thumb16", "thumb32", "thumb64", "rgb_only", "rgb75_ssim25", "rgb25_ssim75", "ssim_only"}
    keys = {(r["variant"], r["category"]) for r in runs}
    require(len(runs) == len(keys) == 42 and {k[0] for k in keys} == variants
            and {k[1] for k in keys} == set(COURSE), "sensitivity: run matrix")
    preds = defaultdict(list)
    with gzip.open(folder / "predictions.csv.gz", "rt", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            preds[(row["variant"], row["category"])].append(row)
    require(set(preds) == keys, "sensitivity: prediction groups")
    for r in runs:
        key = (r["variant"], r["category"])
        require(r["references"] == split_list(r["category"], 4, 0), f"sensitivity: references {key}")
        require(r["calibration"] == calib_list(r["category"]), f"sensitivity: calibration {key}")
        require(abs(np.percentile(r["calibration_scores"], 95) - r["image_threshold"]) < 1e-9,
                f"sensitivity: threshold {key}")
        rows = preds[key]
        y = np.array([int(x["label"]) for x in rows])
        s = np.array([float(x["image_score"]) for x in rows])
        require(len(rows) == r["n_test"], f"sensitivity: test size {key}")
        require(abs(roc_auc_score(y, s) - r["image_auroc"]) < TOL, f"sensitivity: AUROC {key}")
        require(abs(average_precision_score(y, s) - r["image_ap"]) < TOL, f"sensitivity: AP {key}")
        require(all(int(x["predicted_ng"]) == int(float(x["image_score"]) > r["image_threshold"]) for x in rows),
                f"sensitivity: OK/NG {key}")
        require(abs(np.mean(s[y == 0] > r["image_threshold"]) - r["test_fpr"]) < 1e-9, f"sensitivity: FPR {key}")
    return {"runs": len(runs), "predictions": sum(map(len, preds.values())), "file_hashes": n_files}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skip-round1", action="store_true", help="do not run verify_published_results.py")
    args = ap.parse_args()
    report, ok = {}, True
    if not args.skip_round1:
        done = subprocess.run([sys.executable, str(ROOT / "scripts/verify_published_results.py")],
                              cwd=ROOT, capture_output=True, text=True)
        ok &= done.returncode == 0
        report["round1"] = "passed" if done.returncode == 0 else "FAILED: " + done.stderr.strip().splitlines()[-1]
    for label, fn in (("round2", round2), ("round3", round3), ("template_sensitivity", sensitivity)):
        try:
            report[label] = fn()
        except Failed as e:
            ok, report[label] = False, f"FAILED: {e}"
    print(json.dumps(report, indent=2))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
