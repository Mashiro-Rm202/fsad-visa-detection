"""Descriptive tables of round 3 (docs/round3_plan.md); significance is in paired_bootstrap.

  coreset_budget.{csv,md,png}  direction E: k-centre vs. random selection at 50/25/10 %
  twelve_categories.{csv,md}   Part 1/2/3 on the six course categories (published), the
                               six other VisA categories (new) and all twelve
  robustness.{csv,md}          clean -> perturbed test images, clean threshold kept

Published records are read from runs.jsonl (round 1 and 2); new runs from metrics.json.
Every number is a mean over the (category, shots, seed) configurations that exist; the
tables state how many there are, so an incomplete step is visible, not hidden.

  python scripts/round3_summary.py --results results/round3 --out results/round3/summary
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fsad.data import resolve_categories  # noqa: E402
from fsad.perturb import PERTURBATIONS  # noqa: E402

RECORDS = ["experiments/visa6_userplan_2026-11-04", "experiments/visa6_round2_2026-11-06"]
METRICS = ["image_auroc", "pixel_auroc", "aupro", "pixel_ap", "test_fpr", "test_fnr"]
A = "anomalydino_A_res448_672"


def flatten(r, source):
    m, e = r["metrics"], r.get("efficiency", {})
    row = {"method": r["method"] + (f"_{r['tag']}" if r.get("tag") else ""), "category": r["category"],
           "shots": r["shots"], "seed": r["seed"], "source": source,
           "image_threshold": r.get("image_threshold"), "fit_s": e.get("fit_s"),
           "bank_patches": r.get("model_info", {}).get("bank_patches"),
           "mask_leaves_view": (r.get("perturbation") or {}).get("anomalous_images_whose_mask_left_the_view")}
    row.update({k: m.get(k) for k in METRICS})
    return row


def load(results, records):
    rows = []
    for rec in records:
        f = ROOT / rec / "runs.jsonl"
        if f.exists():
            rows += [flatten(json.loads(line), rec) for line in f.read_text().splitlines() if line.strip()]
    for f in sorted(Path(results).glob("visa/*/*/shot*_seed*/metrics.json")):
        rows.append(flatten(json.loads(f.read_text()), "new"))
    df = pd.DataFrame(rows)
    # a method re-run in this round (e.g. the C0 checks) never replaces a published run
    return df.drop_duplicates(["method", "category", "shots", "seed"], keep="first")


def pct(df):
    out = df.copy()
    for k in METRICS:
        if k in out:
            out[k] = (100 * out[k]).round(2)
    return out


def write(df, out, name, header):
    df.to_csv(out / f"{name}.csv", index=False)
    try:
        table = df.to_markdown(index=False)
    except ImportError:
        table = df.to_string(index=False)
    (out / f"{name}.md").write_text(header + "\n\n" + table + "\n")
    print(f"\n== {name}\n{table}")


def coreset_table(df, out):
    variants = [(A, "none (100 %)", 1.0), ("anomalydino_A_coreset50", "k-centre", 0.5),
                ("anomalydino_A_coreset25", "k-centre", 0.25), ("anomalydino_A_coreset10", "k-centre", 0.1),
                ("anomalydino_A_random50", "random", 0.5), ("anomalydino_A_random25", "random", 0.25),
                ("anomalydino_A_random10", "random", 0.1)]
    rows = []
    for method, selector, budget in variants:
        g = df[(df.method == method) & df.category.isin(resolve_categories(["course_subset"]))]
        if g.empty:
            continue
        rows.append({"method": method, "selector": selector, "budget": budget, "configs": len(g),
                     **{k: g[k].mean() for k in METRICS}, "bank_patches": g.bank_patches.mean(),
                     "fit_s": g.fit_s.mean()})
    if not rows:
        return
    t = pct(pd.DataFrame(rows)).round({"bank_patches": 0, "fit_s": 2})
    write(t, out, "coreset_budget",
          "Direction E on the Part 3 model (A), six course categories, mean over shots and seeds (%). "
          "k-centre vs. random selection of the same number of bank patches. fit_s comes from the accuracy "
          "matrix (may include concurrent jobs); latency and memory: benchmark/cold_inference.csv. "
          "Significance: summary/round3_bootstrap.md.")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(1, 2, figsize=(8, 3.2))
        full = t[t.selector.str.startswith("none")]
        for ax, k in zip(axes, ["image_auroc", "aupro"]):
            for sel, style in (("k-centre", "o-"), ("random", "s--")):
                s = pd.concat([full, t[t.selector == sel]]).sort_values("budget")
                ax.plot(s.budget * 100, s[k], style, label=sel)
            ax.set_xscale("log")
            ax.set_xticks([10, 25, 50, 100])
            ax.set_xticklabels(["10", "25", "50", "100"])
            ax.set_xlabel("memory bank kept (%)")
            ax.set_ylabel(k.replace("_", " ") + " (%)")
            ax.grid(alpha=0.3)
        axes[0].legend()
        fig.tight_layout()
        fig.savefig(out / "coreset_budget.png", dpi=150)
    except Exception as exc:  # the table is the result; the figure is a convenience
        print(f"[note] no coreset figure: {exc}")


def twelve_table(df, out):
    methods = [("template_diff", "Part 1 template (ECC)"), ("anomalydino", "Part 2 AnomalyDINO 448"),
               (A, "Part 3 A (448+672)")]
    groups = [("course six", resolve_categories(["course_subset"])),
              ("other six (new)", resolve_categories(["visa_extra"])),
              ("all twelve", resolve_categories(["visa_all"]))]
    if df[df.category.isin(groups[1][1]) & df.method.isin([m for m, _ in methods])].empty:
        return
    rows = []
    for method, label in methods:
        g = df[df.method == method]
        for gname, cats in groups:
            sub = g[g.category.isin(cats)]
            for shots in ["all"] + sorted(sub.shots.unique().tolist()):
                s = sub if shots == "all" else sub[sub.shots == shots]
                # mean over categories per seed, then mean +- std over seeds (as in the main tables)
                per_seed = s.groupby("seed")[METRICS].mean() if shots != "all" else \
                    s.groupby(["seed", "shots"])[METRICS].mean().groupby("seed").mean()
                row = {"method": label, "categories": gname, "shots": shots,
                       "n_categories": s.category.nunique(), "configs": len(s)}
                for k in ["image_auroc", "pixel_auroc", "aupro", "test_fpr", "test_fnr"]:
                    mean, std = 100 * per_seed[k].mean(), 100 * per_seed[k].std(ddof=1)
                    row[k] = f"{mean:.2f} ± {std:.2f}" if len(per_seed) > 1 else f"{mean:.2f}"
                rows.append(row)
    write(pd.DataFrame(rows), out, "twelve_categories",
          "Twelve VisA categories, same protocol. Course six: published round-1 runs; other six: this round "
          "(same machine, same code path, see check C0). Mean over categories per seed, then mean ± std over "
          "seeds (%). n_categories < 6 or 12 means the group is incomplete.")
    per_cat = df[df.method.isin([m for m, _ in methods]) & df.category.isin(groups[2][1])]
    per_cat = pct(per_cat.groupby(["category", "method"])[["image_auroc", "pixel_auroc", "aupro"]].mean()
                  .reset_index()).pivot(index="category", columns="method", values="image_auroc")
    per_cat.columns = [dict(methods).get(c, c) for c in per_cat.columns]
    write(per_cat.reset_index(), out, "twelve_categories_image_auroc",
          "Image AUROC (%) per category, mean over shots and seeds.")


def robustness_table(df, out):
    families = [("template_diff", "template_diff_rob_{p}"), ("anomalydino", "anomalydino_rob_{p}"),
                (A, "anomalydino_A_rob_{p}")]
    rows, keys = [], ["category", "shots", "seed"]
    for p in PERTURBATIONS:
        for clean_m, pert_pattern in families:
            pert_m = pert_pattern.format(p=p)
            pert = df[df.method == pert_m]
            if pert.empty:
                continue
            clean = df[df.method == clean_m]
            both = pert.merge(clean, on=keys, suffixes=("", "_clean"))
            row = {"perturbation": p, "method": clean_m, "configs": len(both)}
            for k in ["image_auroc", "pixel_auroc", "aupro", "test_fpr", "test_fnr"]:
                row[f"{k}_clean"] = 100 * both[f"{k}_clean"].mean()
                row[k] = 100 * both[k].mean()
                row[f"delta_{k}"] = row[k] - row[f"{k}_clean"]
            row["max_threshold_diff_vs_clean"] = float((both.image_threshold - both.image_threshold_clean).abs().max())
            if both.mask_leaves_view.notna().any():
                row["masks_leaving_view_per_run_max"] = int(both.mask_leaves_view.max())
            rows.append(row)
    if not rows:
        return
    write(pd.DataFrame(rows).round(3), out, "robustness",
          "Clean -> perturbed TEST images (references and calibration clean, so the OK/NG threshold is the "
          "clean one: max_threshold_diff_vs_clean should be 0). Six course categories, mean over shots and "
          "seeds (%). Significance and the A-vs-baseline difference of differences: summary/round3_bootstrap.md.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True, help="round-3 output folder (contains visa/)")
    ap.add_argument("--records", nargs="*", default=RECORDS)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    df = load(args.results, args.records)
    coreset_table(df, out)
    twelve_table(df, out)
    robustness_table(df, out)


if __name__ == "__main__":
    main()
