"""Summarize paired image-AUROC sensitivity results and bootstrap test-image CIs."""
import argparse
import csv
import gzip
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
BASE = "thumb32"
VARIANTS = ["thumb16", "thumb64", "rgb_only", "rgb75_ssim25", "rgb25_ssim75", "ssim_only"]


def auroc(labels, scores):
    labels, scores = np.asarray(labels), np.asarray(scores)
    pos, neg = scores[labels == 1], scores[labels == 0]
    return float(((pos[:, None] > neg[None, :]).mean() +
                  0.5 * (pos[:, None] == neg[None, :]).mean()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261113)
    args = ap.parse_args()
    with gzip.open(HERE / "predictions.csv.gz", "rt", newline="", encoding="utf-8") as stream:
        records = list(csv.DictReader(stream))
    data = {}
    for category in sorted({r["category"] for r in records}):
        subset = [r for r in records if r["category"] == category]
        labels = sorted({int(r["label"]) for r in subset})
        keys = sorted({(int(r["label"]), r["image"]) for r in subset})
        per_variant = {}
        for variant in [BASE, *VARIANTS]:
            lookup = {(int(r["label"]), r["image"]): float(r["image_score"])
                      for r in subset if r["variant"] == variant}
            if set(lookup) != set(keys):
                raise ValueError(f"paired test filenames/labels differ: {category}/{variant}")
            per_variant[variant] = np.asarray([lookup[k] for k in keys])
        data[category] = (np.asarray([k[0] for k in keys]), per_variant)

    overall_rows = []
    for variant in [BASE, *VARIANTS]:
        category_aucs = [auroc(labels, scores[variant]) for labels, scores in data.values()]
        overall_rows.append({"variant": variant, "mean_image_auroc": float(np.mean(category_aucs)),
                             "categories": len(category_aucs)})
    with open(HERE / "overall_summary.csv", "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=overall_rows[0].keys())
        writer.writeheader()
        writer.writerows(overall_rows)

    rng = np.random.default_rng(args.seed)
    result_rows = []
    for variant in VARIANTS:
        category_deltas = []
        boot = np.zeros(args.rounds, dtype=np.float64)
        for labels, scores in data.values():
            pos, neg = np.flatnonzero(labels == 1), np.flatnonzero(labels == 0)
            delta = auroc(labels, scores[variant]) - auroc(labels, scores[BASE])
            category_deltas.append(delta)
            for i in range(args.rounds):
                idx = np.concatenate([rng.choice(pos, len(pos), replace=True),
                                      rng.choice(neg, len(neg), replace=True)])
                boot[i] += auroc(labels[idx], scores[variant][idx]) - auroc(labels[idx], scores[BASE][idx])
        boot /= len(data)
        point = float(np.mean(category_deltas))
        lo, hi = np.percentile(boot, [2.5, 97.5])
        p = min(1.0, max(2 * min(np.mean(boot <= 0), np.mean(boot >= 0)), 1 / args.rounds))
        result_rows.append({"comparison": f"{variant} vs {BASE}", "delta_pp": point * 100,
                            "ci95_low_pp": float(lo * 100), "ci95_high_pp": float(hi * 100),
                            "p_two_sided": float(p), "bootstrap_rounds": args.rounds,
                            "seed": args.seed})
    with open(HERE / "paired_bootstrap.csv", "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=result_rows[0].keys())
        writer.writeheader()
        writer.writerows(result_rows)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), constrained_layout=True)
    for ax, names, title, friendly in (
        (axes[0], ["thumb16", BASE, "thumb64"], "Thumbnail size", {"thumb16": "16 px", BASE: "32 px (baseline)", "thumb64": "64 px"}),
        (axes[1], ["rgb_only", "rgb75_ssim25", BASE, "rgb25_ssim75", "ssim_only"],
         "RGB / SSIM weight", {"rgb_only": "1.00 / 0.00", "rgb75_ssim25": "0.75 / 0.25",
                               BASE: "0.50 / 0.50 (baseline)", "rgb25_ssim75": "0.25 / 0.75",
                               "ssim_only": "0.00 / 1.00"}),
    ):
        means = {r["variant"]: r["mean_image_auroc"] * 100 for r in overall_rows}
        y = np.arange(len(names))
        x = [means[name] for name in names]
        low_err, high_err = [], []
        by_name = {r["comparison"].split(" vs ")[0]: r for r in result_rows}
        for name in names:
            if name == BASE:
                low_err.append(0.0); high_err.append(0.0)
            else:
                row = by_name[name]
                low_ci = means[BASE] + row["ci95_low_pp"]
                high_ci = means[BASE] + row["ci95_high_pp"]
                low_err.append(max(0.0, x[len(low_err)] - low_ci))
                high_err.append(max(0.0, high_ci - x[len(high_err)]))
        ax.errorbar(x, y, xerr=[low_err, high_err], fmt="o", capsize=3, color="#245a81")
        ax.set_yticks(y, labels=[friendly[name] for name in names])
        ax.invert_yaxis()
        ax.axvline(means[BASE], color="#bd6b3a", linestyle="--", linewidth=1)
        ax.set_title(title)
        ax.set_xlabel("Mean image AUROC (%)\n(error bars: paired bootstrap 95% CI vs baseline)")
        ax.grid(axis="x", alpha=0.25)
    fig.suptitle("Part 1 template-baseline sensitivity (6 categories, 4-shot, seed 0)")
    fig.savefig(HERE / "sensitivity_image_auroc.png", dpi=180)
    plt.close(fig)
    print("variant, mean_image_auroc")
    for row in overall_rows:
        print(f"{row['variant']}, {row['mean_image_auroc']:.6f}")
    print("\npaired differences vs thumb32, percentage points")
    for row in result_rows:
        print(f"{row['comparison']}: {row['delta_pp']:+.3f} [{row['ci95_low_pp']:+.3f}, "
              f"{row['ci95_high_pp']:+.3f}], p={row['p_two_sided']:.4f}")


if __name__ == "__main__":
    main()
