"""Check that the current code reproduces published per-image scores (round 3, step C0).

Runs a few configurations again (scripts/run_round3.sh C0) and compares them with the
published round-1 record: per-image score difference, image AUROC and OK/NG threshold.
It guards a long run against code or data drift, and with `coreset=1.0` it is also the
"100 % passes through" check of the coreset module (direction E).

  python scripts/check_consistency.py --results results/round3/visa \
      --pair anomalydino_check448=anomalydino --pair anomalydino_checkA_coreset100=anomalydino_A_res448_672

Exit status 1 if any score differs by more than --atol (unless --warn-only), e.g. on
another machine, where small floating-point differences are expected (docs/RUNBOOK_zh.md).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
PUBLISHED = ROOT / "experiments/visa6_userplan_2026-11-04"


def image_key(df):
    # plain string split: Path() on every row is slow and depends on the OS that runs the check
    names = df["path"].astype(str).str.replace("\\", "/", regex=False).str.rsplit("/", n=1).str[-1]
    return df["label"].astype(str) + "/" + names


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True, help="<out>/visa folder of the new runs")
    ap.add_argument("--record", default=str(PUBLISHED), help="published record (predictions.csv.gz, runs.jsonl)")
    ap.add_argument("--pair", action="append", required=True, help="NEW_METHOD_DIR=PUBLISHED_METHOD")
    ap.add_argument("--atol", type=float, default=1e-4, help="max allowed |score difference|")
    ap.add_argument("--out", default=None, help="write the table here (.csv/.md)")
    ap.add_argument("--warn-only", action="store_true")
    args = ap.parse_args()
    record = Path(args.record)
    pub = pd.read_csv(record / "predictions.csv.gz")
    pub["image"] = image_key(pub)
    thresholds = {}
    for line in (record / "runs.jsonl").read_text().splitlines():
        r = json.loads(line)
        thresholds[(r["method"] + (f"_{r['tag']}" if r.get("tag") else ""), r["category"], r["shots"], r["seed"])] = \
            r["image_threshold"]

    rows = []
    for pair in args.pair:
        new, old = pair.split("=")
        runs = sorted(Path(args.results, new).glob("*/shot*_seed*/scores.csv"))
        if not runs:
            print(f"[missing] no runs under {Path(args.results, new)}")
            rows.append({"new": new, "published": old, "status": "missing"})
            continue
        for f in runs:
            cat = f.parents[1].name
            shots, seed = (int(x) for x in f.parent.name.replace("shot", "").split("_seed"))
            a = pd.read_csv(f)
            a["image"] = image_key(a)
            b = pub[(pub.method == old) & (pub.category == cat) & (pub.shots == shots) & (pub.seed == seed)]
            m = a.merge(b, on="image", suffixes=("_new", "_pub"))
            if len(m) != len(a) or len(m) != len(b):
                rows.append({"new": new, "published": old, "category": cat, "shots": shots, "seed": seed,
                             "status": f"image sets differ ({len(a)} new, {len(b)} published, {len(m)} common)"})
                continue
            meta = json.loads((f.parent / "metrics.json").read_text())
            thr_pub = thresholds.get((old, cat, shots, seed))
            diff = float(np.abs(m.score_new - m.score_pub).max())
            auc_new = roc_auc_score(m.label_new, m.score_new)
            auc_pub = roc_auc_score(m.label_new, m.score_pub)
            rows.append({"new": new, "published": old, "category": cat, "shots": shots, "seed": seed,
                         "images": len(m), "max_abs_score_diff": diff,
                         "image_auroc_diff_pp": 100 * (auc_new - auc_pub),
                         "threshold_diff": None if thr_pub is None else abs(meta["image_threshold"] - thr_pub),
                         "status": "ok" if diff <= args.atol else "DIFFERENT"})
    df = pd.DataFrame(rows)
    print(df.to_string(index=False))
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(out.with_suffix(".csv"), index=False)
        try:
            table = df.to_markdown(index=False)
        except ImportError:
            table = df.to_string(index=False)
        out.with_suffix(".md").write_text(
            f"Re-run vs. published round-1 scores (tolerance {args.atol:g}).\n\n{table}\n")
    bad = df[df.status != "ok"]
    if len(bad):
        print(f"\n{len(bad)} configuration(s) differ from the published record or are missing.")
        if not args.warn_only:
            sys.exit(1)
    else:
        print(f"\nAll {len(df)} configurations reproduce the published scores (max |diff| "
              f"{df.max_abs_score_diff.max():.2e}).")


if __name__ == "__main__":
    main()
