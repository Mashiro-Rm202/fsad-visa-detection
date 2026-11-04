"""Collect metrics.json files into report-ready tables and few-shot curves.

Outputs (in --out):
  per_category.csv / .md   mean +- std over seeds for every (method, category, shots)
  overall.csv / .md        category-averaged metrics, mean +- std over seeds
                           (averaged per seed first, then across seeds)
  efficiency.csv / .md     runtime, peak memory and memory-bank size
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

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fsad.data import MVTEC_TEXTURES  # noqa: E402

METRICS = ["image_auroc", "image_ap", "pixel_auroc", "pixel_ap", "aupro", "test_fpr", "test_fnr"]
EFFICIENCY = ["fit_s", "extract_ms", "score_ms", "peak_mem_mb"]
DISPLAY_NAMES = {"template_diff": "Template difference", "official_anomalydino": "Official DINO",
                 "official_anomalydino_foreground_bank": "DINO + reference mask",
                 "anomalydino": "Local DINO", "autoencoder": "Autoencoder", "anomalyclip": "AnomalyCLIP"}


def load_rows(results_dir: Path) -> pd.DataFrame:
    rows = []
    for path in results_dir.rglob("metrics.json"):
        r = json.loads(path.read_text())
        row = {"dataset": r["dataset"], "method": r["method"] + (f"_{r['tag']}" if r["tag"] else ""),
               "category": r["category"], "shots": r["shots"], "seed": r["seed"]}
        row.update({k: r["metrics"].get(k) for k in METRICS})
        row.update({k: r["efficiency"].get(k) for k in EFFICIENCY})
        row["bank_mb"] = r["model_info"].get("bank_mb")
        if r["dataset"] == "mvtec":  # object / texture split only exists for MVTec AD
            row["group"] = "texture" if r["category"] in MVTEC_TEXTURES else "object"
        rows.append(row)
    if not rows:
        sys.exit(f"No metrics.json found under {results_dir}")
    return pd.DataFrame(rows)


def mean_pm_std(df: pd.DataFrame, keys, cols, scale=100.0) -> pd.DataFrame:
    g = df.groupby(keys)[cols]
    mean, std = g.mean() * scale, g.std() * scale
    out = mean.copy().astype(object)
    for c in cols:
        out[c] = [f"{m:.1f} ± {s:.1f}" if pd.notna(s) else f"{m:.1f} (n=1)"
                  for m, s in zip(mean[c], std[c])]
    return out.reset_index()


def to_markdown(df: pd.DataFrame) -> str:
    lines = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    lines += ["| " + " | ".join(map(str, row)) + " |" for row in df.itertuples(index=False)]
    return "\n".join(lines) + "\n"


def write(df: pd.DataFrame, out: Path, name: str) -> None:
    df.to_csv(out / f"{name}.csv", index=False)
    (out / f"{name}.md").write_text(to_markdown(df))


def plot_curves(df: pd.DataFrame, out: Path, metric: str) -> None:
    per_seed = df.groupby(["dataset", "method", "shots", "seed"])[metric].mean().reset_index()
    stats = per_seed.groupby(["dataset", "method", "shots"])[metric].agg(["mean", "std"]).reset_index()
    for dataset, d in stats.groupby("dataset"):
        fig, ax = plt.subplots(figsize=(4.5, 3.2))
        few = d[d.shots > 0]
        for method, m in few.groupby("method"):
            ax.errorbar(m.shots, 100 * m["mean"], yerr=100 * m["std"].fillna(0), marker="o", capsize=3,
                        label=DISPLAY_NAMES.get(method, method))
        for method, m in d[d.shots == 0].groupby("method"):  # zero-shot methods: horizontal line
            ax.axhline(100 * m["mean"].iloc[0], ls="--", lw=1, color="gray", label=f"{DISPLAY_NAMES.get(method, method)} (0-shot)")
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
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default=None, help="default: <results>/summary")
    args = ap.parse_args()
    results = Path(args.results)
    out = Path(args.out) if args.out else results / "summary"
    out.mkdir(parents=True, exist_ok=True)

    df = load_rows(results)
    metrics = [m for m in METRICS if df[m].notna().any()]
    write(mean_pm_std(df, ["dataset", "method", "category", "shots"], metrics), out, "per_category")

    overall = []
    groups = list(df.groupby("group")) if "group" in df else []
    for group_name, sub in [("all", df)] + groups:
        per_seed = sub.groupby(["dataset", "method", "shots", "seed"])[metrics].mean().reset_index()
        t = mean_pm_std(per_seed, ["dataset", "method", "shots"], metrics)
        t.insert(1, "categories", group_name)
        overall.append(t)
    write(pd.concat(overall), out, "overall")

    eff = df.groupby(["dataset", "method", "shots"])[EFFICIENCY + ["bank_mb"]].mean().round(2).reset_index()
    write(eff, out, "efficiency")

    for metric in ("image_auroc", "pixel_auroc", "aupro"):
        if metric in metrics:
            plot_curves(df, out, metric)
    print((out / "overall.md").read_text())
    print(f"\nTables and plots written to {out}")


if __name__ == "__main__":
    main()
