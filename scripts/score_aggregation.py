"""Image-score aggregation ablation from SAVED anomaly maps (no GPU, no re-run).

Failure analysis: some defects are localised (high pixel response) but the image score
— mean of the top 1% patch distances — stays below the threshold, because a defect
covering 1–3 patches is averaged with ~10 normal patches. This script re-scores every
test image of finished runs (made with --save-maps) from its stored map:

  current   score in scores.csv (mean of top 1% patch distances; reference)
  map_max   maximum of the smoothed map               (pre-registered primary variant)
  map_top01 mean of the top 0.1% map pixels (~1 patch at 448 px, 256x256 maps)

Maps are the stored smoothed 256x256 float16 maps, so this is an approximation of a
patch-level max; scripts/run.py --opt score_agg=max is the exact version (needs a GPU).
Calibration maps are not stored, so only threshold-free metrics (AUROC) are reported.

Writes <out>.csv (summary) and <out>_predictions.csv.gz in the format of
predictions.csv.gz, so the paired bootstrap can be reused:

  python scripts/score_aggregation.py --results results_supplement/visa \
      --methods anomalydino anomalydino_A_res448_672 --out results_supplement/score_aggregation
  python scripts/paired_bootstrap.py --predictions results_supplement/score_aggregation_predictions.csv.gz \
      --pair anomalydino__map_max:anomalydino__current --out results_supplement/score_aggregation_bootstrap
"""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fsad.data import resolve_categories  # noqa: E402

AGGREGATIONS = {
    "map_max": lambda m: float(m.max()),
    "map_top01": lambda m: float(np.sort(m.ravel())[-max(1, m.size // 1000):].mean()),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True, help="<out>/<dataset> of scripts/run.py")
    ap.add_argument("--methods", nargs="+", required=True)
    ap.add_argument("--categories", nargs="+", default=["course_subset"])
    ap.add_argument("--out", default="score_aggregation")
    args = ap.parse_args()
    rows, preds = [], []
    for method in args.methods:
        for cat in resolve_categories(args.categories):
            for run in sorted((Path(args.results) / method / cat).glob("shot*_seed*")):
                if not (run / "maps.npz").exists():
                    print(f"[skip] {run}: no maps.npz")
                    continue
                z = np.load(run / "maps.npz")
                maps = {str(p): m.astype(np.float32) for p, m in zip(z["paths"], z["maps"])}
                with open(run / "scores.csv") as f:
                    recs = list(csv.DictReader(f))
                shots, seed = (int(x) for x in run.name.replace("shot", "").split("_seed"))
                labels = np.array([int(r["label"]) for r in recs])
                variants = {"current": np.array([float(r["score"]) for r in recs])}
                for name, fn in AGGREGATIONS.items():
                    variants[name] = np.array([fn(maps[r["path"]]) for r in recs])
                for name, sc in variants.items():
                    rows.append({"method": method, "aggregation": name, "category": cat, "shots": shots,
                                 "seed": seed, "image_auroc": roc_auc_score(labels, sc)})
                    preds += [{"method": f"{method}__{name}", "category": cat, "shots": shots, "seed": seed,
                               "path": r["path"], "defect_type": r["defect_type"], "label": int(r["label"]),
                               "score": s} for r, s in zip(recs, sc)]
    df = pd.DataFrame(rows)
    if df.empty:
        sys.exit("No runs with maps.npz found")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out.with_suffix(".csv"), index=False)
    pd.DataFrame(preds).to_csv(str(out) + "_predictions.csv.gz", index=False)
    # six-category mean per seed, then mean +- std over seeds
    per_seed = df.groupby(["method", "aggregation", "shots", "seed"]).image_auroc.mean().reset_index()
    table = per_seed.groupby(["method", "aggregation", "shots"]).image_auroc.agg(["mean", "std"]) * 100
    print(table.round(2).to_string())
    print(f"Written {out.with_suffix('.csv')} and {out}_predictions.csv.gz")


if __name__ == "__main__":
    main()
