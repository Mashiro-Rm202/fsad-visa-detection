"""Collect metrics.json files into report-ready tables and few-shot curves.

Follows Section 6.2 of the brief: every category is reported, the summary is the
unweighted mean over the selected categories (default: the six VisA categories),
and each few-shot entry is mean ± std over seeds (category mean per seed first,
then mean / std across seeds).

Outputs (in --out, default <results>/summary):
  main_<metric>.csv / .md  rows = method x shots, columns = categories + Mean
                           (image_auroc and pixel_auroc are the required metrics)
  overall.csv / .md        category-averaged metrics for every method x shots
  per_category.csv / .md   long format, every metric
  efficiency.csv / .md     per-image inference time (feature extraction included),
                           fit time, peak GPU memory, memory-bank size
  fewshot_<metric>.png     metric vs. number of shots, one line per method
"""
import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
METRICS = ["image_auroc", "image_ap", "image_f1max", "pixel_auroc", "pixel_ap", "aupro", "test_fpr", "test_fnr"]
MAIN_METRICS = ["image_auroc", "pixel_auroc"]
EFFICIENCY = ["infer_ms", "extract_ms", "score_ms", "align_ms", "fit_s", "peak_mem_mb"]


def resolve_categories(spec):
    presets = yaml.safe_load(open(ROOT / "configs" / "categories.yaml"))
    if spec == ["all"]:
        return None
    if len(spec) == 1 and spec[0] in presets:
        return presets[spec[0]]
    return spec


def load_rows(results_dir: Path) -> pd.DataFrame:
    rows = []
    for path in results_dir.rglob("metrics.json"):
        r = json.loads(path.read_text())
        info = r.get("model_info", {})
        row = {"dataset": r["dataset"], "method": r["method"] + (f"_{r['tag']}" if r["tag"] else ""),
               "category": r["category"], "shots": r["shots"], "seed": r["seed"],
               "resolution": info.get("resolution", info.get("image_size", info.get("work_size_wh", ""))),
               "bank_mb": info.get("bank_mb")}
        row["resolution"] = str(row["resolution"])
        row.update({k: r["metrics"].get(k) for k in METRICS})
        row.update({k: r["efficiency"].get(k) for k in EFFICIENCY})
        rows.append(row)
    if not rows:
        sys.exit(f"No metrics.json found under {results_dir}")
    return pd.DataFrame(rows)


def fmt(mean, std, scale=100.0):
    if pd.isna(mean):
        return "–"
    return f"{mean * scale:.1f} ± {0 if pd.isna(std) else std * scale:.1f}"


def mean_pm_std(df: pd.DataFrame, keys, cols, scale=100.0) -> pd.DataFrame:
    g = df.groupby(keys)[cols]
    mean, std = g.mean(), g.std()
    out = mean.copy().astype(object)
    for c in cols:
        out[c] = [fmt(m, s, scale) for m, s in zip(mean[c], std[c])]
    return out.reset_index()


def to_markdown(df: pd.DataFrame) -> str:
    lines = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    lines += ["| " + " | ".join(map(str, row)) + " |" for row in df.itertuples(index=False)]
    return "\n".join(lines) + "\n"


def write(df: pd.DataFrame, out: Path, name: str, header: str = "") -> None:
    df.to_csv(out / f"{name}.csv", index=False)
    (out / f"{name}.md").write_text((header + "\n\n" if header else "") + to_markdown(df))


def check_complete(df: pd.DataFrame, categories) -> None:
    for (dataset, method, shots), g in df.groupby(["dataset", "method", "shots"]):
        for seed, gs in g.groupby("seed"):
            missing = sorted(set(categories) - set(gs.category))
            if missing:
                print(f"[warn] {dataset}/{method} shot={shots} seed={seed}: missing {missing}; "
                      f"its Mean is over fewer categories")


def main_table(df: pd.DataFrame, categories, metric: str) -> pd.DataFrame:
    """rows = (dataset, method, shots); columns = categories + Mean, each mean ± std over seeds."""
    keys = ["dataset", "method", "shots"]
    per_cat = df.groupby(keys + ["category"])[metric].agg(["mean", "std"]).reset_index()
    per_seed = df.groupby(keys + ["seed"])[metric].agg(["mean", "count"]).reset_index()
    overall = per_seed.groupby(keys).agg(mean=("mean", "mean"), std=("mean", "std"),
                                         seeds=("seed", "count"), n_cat=("count", "min")).reset_index()
    table = overall[keys].copy()
    for c in categories:
        sub = per_cat[per_cat.category == c].set_index(keys)
        table[c] = [fmt(*sub.loc[tuple(k), ["mean", "std"]]) if tuple(k) in sub.index else "–"
                    for k in table[keys].values]
    # "*": some seed lacks a category, so this is not the required all-category mean.
    table["Mean"] = [fmt(m, s) + ("" if n == len(categories) else " *")
                     for m, s, n in zip(overall["mean"], overall["std"], overall["n_cat"])]
    table["seeds"] = overall["seeds"].values
    return table


def plot_curves(df: pd.DataFrame, out: Path, metric: str) -> None:
    per_seed = df.groupby(["dataset", "method", "shots", "seed"])[metric].mean().reset_index()
    stats = per_seed.groupby(["dataset", "method", "shots"])[metric].agg(["mean", "std"]).reset_index()
    for dataset, d in stats.groupby("dataset"):
        fig, ax = plt.subplots(figsize=(4.5, 3.2))
        few = d[d.shots > 0]
        for method, m in few.groupby("method"):
            ax.errorbar(m.shots, 100 * m["mean"], yerr=100 * m["std"].fillna(0), marker="o", capsize=3, label=method)
        for method, m in d[d.shots == 0].groupby("method"):  # zero-shot methods: horizontal line
            ax.axhline(100 * m["mean"].iloc[0], ls="--", lw=1, color="gray", label=f"{method} (0-shot)")
        if not few.empty:
            ax.set_xscale("log", base=2)
            ax.set_xticks(sorted(few.shots.unique()), [str(s) for s in sorted(few.shots.unique())])
        ax.set_xlabel("# normal reference images")
        ax.set_ylabel(metric.replace("_", " ").upper() + " (%)")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(out / f"fewshot_{metric}_{dataset}.png", dpi=200)
        plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default=None, help="default: <results>/summary")
    ap.add_argument("--categories", nargs="+", default=["course_subset"],
                    help="categories averaged in the summary (preset, names, or 'all')")
    args = ap.parse_args()
    results = Path(args.results)
    out = Path(args.out) if args.out else results / "summary"
    out.mkdir(parents=True, exist_ok=True)

    df = load_rows(results)
    categories = resolve_categories(args.categories)
    if categories is not None:
        df = df[df.category.isin(categories)]
        if df.empty:
            sys.exit(f"No results for categories {categories}")
    else:
        categories = sorted(df.category.unique())
    check_complete(df, categories)
    metrics = [m for m in METRICS if df[m].notna().any()]

    for metric in MAIN_METRICS:
        if metric in metrics:
            write(main_table(df, categories, metric), out, f"main_{metric}",
                  f"{metric} (%), mean ± std over seeds; Mean = unweighted mean over "
                  f"{len(categories)} categories, computed per seed (* = some categories missing)")
    per_seed = df.groupby(["dataset", "method", "shots", "seed"])[metrics].mean().reset_index()
    write(mean_pm_std(per_seed, ["dataset", "method", "shots"], metrics), out, "overall",
          f"Unweighted mean over {len(categories)} categories, mean ± std over seeds (%)")
    write(mean_pm_std(df, ["dataset", "method", "category", "shots"], metrics), out, "per_category")

    eff_cols = [c for c in EFFICIENCY + ["bank_mb"] if c in df and df[c].notna().any()]
    agg = {c: ("max" if c == "peak_mem_mb" else "mean") for c in eff_cols}
    eff = df.groupby(["dataset", "method", "shots", "resolution"]).agg(agg).round(2).reset_index()
    write(eff, out, "efficiency",
          "Per test image: infer_ms = all inference stages incl. feature extraction "
          "(cached features are charged their first measured extraction time); "
          "fit_s = memory-bank / model fit; peak_mem_mb = max CUDA allocator peak over runs")

    for metric in ("image_auroc", "pixel_auroc", "aupro"):
        if metric in metrics:
            plot_curves(df, out, metric)
    for metric in MAIN_METRICS:
        if (out / f"main_{metric}.md").exists():
            print((out / f"main_{metric}.md").read_text())
    print(f"Tables and plots written to {out}")


if __name__ == "__main__":
    main()
