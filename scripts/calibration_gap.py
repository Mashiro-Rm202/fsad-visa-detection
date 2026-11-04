"""Why does the OK/NG threshold give a test FPR far above 5 %?

The threshold is the 95th percentile of 20 calibration normals (the first 20 sorted
training files). Two explanations predict different things:

  (a) small-sample noise: the 95th percentile of 20 values is basically the 19th/20th
      order statistic, so the threshold is very variable; another 20 training normals
      would give a different FPR, and a large training sample gives ~5 %;
  (b) distribution shift: training normals score systematically lower than test normals
      (e.g. capture session, references come from the same pool), so even a large
      training sample under-estimates the test-normal tail.

Needs runs re-scored with  scripts/run.py ... --calib-only --extra-normals 100  (only
training normals are scored). Per run it reports the test FPR at
  * the stored threshold (first 20 sorted),
  * thresholds from random 20-image subsets of the extra normals (median and 90 % range),
  * the 95th percentile of all extra normals (large-sample training threshold),
and the Kolmogorov–Smirnov distance between training normals and test normals.
Test labels are used only to measure FPR, never to set anything.

  python scripts/calibration_gap.py --results results_supplement/visa \
      --methods anomalydino anomalydino_A_res448_672 --out results_supplement/calibration_gap
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fsad.data import resolve_categories  # noqa: E402


def fpr(normal_scores, thr):
    return float((np.asarray(normal_scores) > thr).mean())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True)
    ap.add_argument("--methods", nargs="+", required=True)
    ap.add_argument("--categories", nargs="+", default=["course_subset"])
    ap.add_argument("--percentile", type=float, default=95.0)
    ap.add_argument("--subsets", type=int, default=1000, help="random 20-image calibration subsets")
    ap.add_argument("--out", default="calibration_gap")
    ap.add_argument("--predictions", default=None,
                    help="per-image test predictions (e.g. the published predictions.csv.gz) used when a "
                         "run folder has no scores.csv, e.g. calibration re-scored on another machine")
    args = ap.parse_args()
    published = pd.read_csv(args.predictions) if args.predictions else None
    rng = np.random.default_rng(0)
    rows = []
    for method in args.methods:
        for cat in resolve_categories(args.categories):
            for run in sorted((Path(args.results) / method / cat).glob("shot*_seed*")):
                cfile = run / "calibration_scores.json"
                if not cfile.exists():
                    print(f"[skip] {run}: run scripts/run.py ... --calib-only first")
                    continue
                c = json.loads(cfile.read_text())
                if (run / "scores.csv").exists():
                    with open(run / "scores.csv") as f:
                        test_normal = [float(r["score"]) for r in csv.DictReader(f) if r["label"] == "0"]
                elif published is not None:
                    q = published[(published.method == method) & (published.category == cat) &
                                  (published.shots == c["shots"]) & (published.seed == c["seed"]) &
                                  (published.label == 0)]
                    test_normal = q.score.tolist()
                else:
                    test_normal = []
                if not test_normal:
                    print(f"[skip] {run}: no test scores (scores.csv or --predictions)")
                    continue
                thr = c["image_threshold_stored"] if c["image_threshold_stored"] is not None \
                    else c["image_threshold_recomputed"]
                calib = list(c["calibration"].values())
                extra = np.array(list(c["extra_normals"].values()))
                row = {"method": method, "category": cat, "shots": c["shots"], "seed": c["seed"],
                       "n_test_normal": len(test_normal), "n_extra": len(extra),
                       "fpr_first20": fpr(test_normal, thr),
                       "threshold_check": c["threshold_matches"]}
                if len(extra) >= len(calib):
                    subs = [fpr(test_normal, np.percentile(rng.choice(extra, len(calib), replace=False),
                                                           args.percentile)) for _ in range(args.subsets)]
                    row.update({"fpr_random20_median": float(np.median(subs)),
                                "fpr_random20_p05": float(np.percentile(subs, 5)),
                                "fpr_random20_p95": float(np.percentile(subs, 95)),
                                "fpr_large_sample": fpr(test_normal, np.percentile(extra, args.percentile)),
                                "ks_train_vs_test": float(ks_2samp(extra, test_normal).statistic),
                                "ks_train_vs_test_p": float(ks_2samp(extra, test_normal).pvalue),
                                "first20_vs_extra_ks_p": float(ks_2samp(calib, extra).pvalue)})
                rows.append(row)
    df = pd.DataFrame(rows)
    if df.empty:
        sys.exit("No calibration_scores.json found")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out.with_suffix(".csv"), index=False)
    cols = [c for c in ["fpr_first20", "fpr_random20_median", "fpr_random20_p05", "fpr_random20_p95",
                        "fpr_large_sample", "ks_train_vs_test", "first20_vs_extra_ks_p"] if c in df]
    summary = df.groupby(["method", "category"])[cols].mean()
    lines = [f"Test FPR (%) at the {args.percentile:g}th-percentile threshold, mean over shots and seeds. "
             "first20 = protocol threshold; random20 = random 20 other training normals (median, 5–95 % range); "
             "large_sample = all extra training normals. If large_sample is still far above "
             f"{100 - args.percentile:g} %, training and test normals differ (shift), not only small-sample noise.", ""]
    summary_pct = summary.copy()
    for c in cols:
        if c.startswith("fpr"):
            summary_pct[c] = (summary[c] * 100).round(1)
        else:
            summary_pct[c] = summary[c].round(3)
    try:
        lines.append(summary_pct.reset_index().to_markdown(index=False))
    except ImportError:  # tabulate not installed
        lines.append(summary_pct.to_string())
    out.with_suffix(".md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
