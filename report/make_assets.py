"""Generate every table and data figure of the report from the committed result archives.

  python report/make_assets.py          # writes report/tab/*.tex and report/fig/*.pdf|png

Sources (read-only):
  experiments/visa6_userplan_2026-11-04   round 1: Parts 1-3, controls, 504 runs
  experiments/visa6_round2_2026-11-06     round 2: aggregation, calibration, cheaper variants
  experiments/visa6_round3_2026-11-13     round 3: coreset control, twelve categories, robustness
  report/data/bootstrap_672_vs_448.csv    one extra paired bootstrap (same script, seed 0)

No number in report/tab is typed by hand; the text of the report quotes these tables.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
R1 = ROOT / "experiments/visa6_userplan_2026-11-04"
R2 = ROOT / "experiments/visa6_round2_2026-11-06"
R3 = ROOT / "experiments/visa6_round3_2026-11-13"
RS = ROOT / "experiments/visa6_template_sensitivity_2026-11-13"  # Part 1 design choices
TAB, FIG = ROOT / "report/tab", ROOT / "report/fig"
COURSE = ["candle", "capsules", "cashew", "chewinggum", "fryum", "pipe_fryum"]
EXTRA = ["macaroni1", "macaroni2", "pcb1", "pcb2", "pcb3", "pcb4"]
A = "anomalydino_A_res448_672"
METRICS = ["image_auroc", "pixel_auroc", "aupro", "pixel_ap", "test_fpr", "test_fnr"]

plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "legend.fontsize": 7, "xtick.labelsize": 7,
                     "ytick.labelsize": 7, "font.family": "serif", "pdf.fonttype": 42})
C448, CA, C672, CTD = "#4c72b0", "#c44e52", "#55a868", "#8c8c8c"


# ------------------------------------------------------------------ data
def runs():
    rows = []
    for rec in (R1, R2, R3):
        for line in (rec / "runs.jsonl").read_text().splitlines():
            r = json.loads(line)
            row = {"method": r["method"] + (f"_{r['tag']}" if r.get("tag") else ""), "category": r["category"],
                   "shots": r["shots"], "seed": r["seed"]}
            row.update({k: 100 * r["metrics"][k] if k in r["metrics"] else np.nan for k in METRICS})  # official import: no threshold
            rows.append(row)
    return pd.DataFrame(rows).drop_duplicates(["method", "category", "shots", "seed"], keep="first")


def bootstraps():
    files = [R1 / "summary/paired_bootstrap.csv", R2 / "summary/round2_bootstrap.csv",
             ROOT / "report/data/bootstrap_672_vs_448.csv"]
    files += sorted((R3 / "summary").glob("summary_round3_bootstrap_*.csv"))
    return pd.concat([pd.read_csv(f) for f in files], ignore_index=True)


def ci(boot, comparison, scope="all shots", digits=2):
    r = boot[(boot.comparison == comparison) & boot.scope.str.startswith(scope)].iloc[0]
    return (f"{r.delta_pp:+.{digits}f}", f"[{r.ci95_low_pp:+.{digits}f}, {r.ci95_high_pp:+.{digits}f}]",
            not (r.ci95_low_pp <= 0 <= r.ci95_high_pp))


def write(name, text):
    (TAB / name).write_text(text)
    print(f"tab/{name}")


def pm(cell):
    mean, std = [x.strip() for x in cell.replace("*", "").split("±")]
    return mean, std


# ------------------------------------------------------------------ tables
def table_main():
    methods = [("template_diff", "Template"), ("anomalydino_official", "AnomalyDINO"), (A, "Ours (A)")]
    out = []
    for metric, title in (("image", "Image AUROC"), ("pixel", "Pixel AUROC")):
        df = pd.read_csv(R1 / f"summary/main_{metric}_auroc.csv")
        lines = []
        for k in (1, 2, 4, 8):
            block = {m: df[(df.method == m) & (df.shots == k)].iloc[0] for m, _ in methods}
            best = {c: max(float(pm(block[m][c])[0]) for m, _ in methods) for c in COURSE + ["Mean"]}
            for i, (m, label) in enumerate(methods):
                cells = []
                for c in COURSE + ["Mean"]:
                    mean, std = pm(block[m][c])
                    body = f"\\textbf{{{mean}}}" if float(mean) == best[c] else mean
                    cells.append(f"{body}{{\\tiny$\\pm${std}}}")
                first = f"\\multirow{{3}}{{*}}{{{k}}}" if i == 0 else ""
                lines.append(f"{first} & {label} & " + " & ".join(cells) + " \\\\")
            lines.append("\\midrule" if k != 8 else "")
        out.append((title, "\n".join(lines).rstrip()))
    head = "Shots & Method & " + " & ".join(c.replace("_", "\\_") for c in COURSE) + " & Mean \\\\"
    text = "\\begin{tabular}{@{}cl" + "c" * 7 + "@{}}\n\\toprule\n"
    for i, (title, body) in enumerate(out):
        text += (f"\\multicolumn{{9}}{{c}}{{\\textit{{{title} (\\%)}}}} \\\\\n" + head + "\n\\midrule\n" + body
                 + ("\n\\midrule\\midrule\n" if i == 0 else "\n"))
    write("main.tex", text + "\\bottomrule\n\\end{tabular}\n")


def table_overall(df):
    rows = [("template_diff", "Template difference"), ("anomalydino_official", "AnomalyDINO, official"),
            ("anomalydino", "AnomalyDINO, re-impl."), (A, "448+672 fusion (ours)")]
    lines = []
    for m, label in rows:
        g = df[(df.method == m) & df.category.isin(COURSE)]
        vals = [g[k].mean() for k in ["image_auroc", "pixel_auroc", "pixel_ap", "aupro"]]
        op = ["--", "--"] if g.test_fpr.isna().all() else [f"{g.test_fpr.mean():.1f}", f"{g.test_fnr.mean():.1f}"]
        lines.append(f"{label} & " + " & ".join(f"{v:.2f}" for v in vals) + " & " + " & ".join(op) + " \\\\")
    write("overall.tex", "\\begin{tabular}{@{}lcccccc@{}}\n\\toprule\n"
          "Method & I-AUROC & P-AUROC & P-AP & AUPRO & FPR & FNR \\\\\n\\midrule\n" + "\n".join(lines)
          + "\n\\bottomrule\n\\end{tabular}\n")


def table_ablation(df, boot):
    mem = {}
    for rec, f in ((R1, "summary/efficiency_cold.csv"), (R2, "summary/summary_efficiency_cold.csv"),
                   (R3, "summary/summary_efficiency_cold.csv")):
        for _, r in pd.read_csv(rec / f).iterrows():
            if pd.notna(r.cuda_peak_mb):
                mem.setdefault(r.method, r.cuda_peak_mb)
    mem["anomalydino_max448"], mem["anomalydino_A_max"] = mem["anomalydino"], mem[A]

    def row(m, label, ref):
        g = df[(df.method == m) & df.category.isin(COURSE)]
        vals = " & ".join(f"{g[k].mean():.2f}" for k in ["image_auroc", "pixel_auroc", "aupro"])
        if ref is None:
            delta = "\\multicolumn{1}{c}{--} & \\multicolumn{1}{c}{--}"
        else:
            d, c, sig = ci(boot, f"{m} vs {ref}")
            delta = (f"\\textbf{{{d}}}" if sig else d) + f" & {c}"
        memory = f"{mem[m]:.0f}" if m in mem else "--"
        return f"{label} & {vals} & {delta} & {memory} \\\\"

    base = [("anomalydino", "AnomalyDINO 448 (Part 2)", None), ("anomalydino_A_res672", "672 px only", "anomalydino"),
            (A, "\\textbf{448+672 fusion (ours, A)}", "anomalydino"),
            ("anomalydino_layers8_11", "layers 8+11 at 448", "anomalydino"),
            ("anomalydino_B_refpca", "reference-fitted PCA mask (B)", "anomalydino"),
            ("anomalydino_max448", "max aggregation at 448", "anomalydino")]
    onA = [("anomalydino_A_max", "max aggregation", A), ("anomalydino_A_norot672", "no rotations in the 672 bank", A),
           ("anomalydino_A_half", "half precision", A), ("anomalydino_A_coreset10", "k-centre coreset, 10\\,\\% bank (E)", A),
           ("anomalydino_A_random10", "random subset, 10\\,\\% bank", A)]
    text = ("\\begin{tabular}{@{}lccc r@{\\,}l r@{}}\n\\toprule\n"
            "Variant & I-AUROC & P-AUROC & AUPRO & \\multicolumn{2}{c}{$\\Delta$ I-AUROC [95\\,\\% CI]} & MiB \\\\\n\\midrule\n"
            "\\multicolumn{7}{@{}l}{\\textit{$\\Delta$ relative to AnomalyDINO 448}} \\\\\n"
            + "\n".join(row(*r) for r in base)
            + "\n\\midrule\n\\multicolumn{7}{@{}l}{\\textit{Variants of A; $\\Delta$ relative to A}} \\\\\n"
            + "\n".join(row(*r) for r in onA) + "\n\\bottomrule\n\\end{tabular}\n")
    write("ablation.tex", text)


def table_efficiency():
    s1 = pd.read_csv(R1 / "summary/efficiency_cold.csv").set_index("method")
    s2 = pd.read_csv(R2 / "summary/summary_efficiency_cold.csv").set_index("method")
    s3 = pd.read_csv(R3 / "summary/budget_efficiency.csv").set_index("method")

    def line(label, s, m, fit=None):
        r = s.loc[m]
        ms = r.predict_mean_ms
        memory = r.get("cuda_peak_mb", r.get("cuda_peak_mib"))
        memory = "CPU" if pd.isna(memory) else f"{memory:.0f}"
        return f"{label} & {ms:.0f} & {memory} & {fit if fit else '--'} \\\\"

    lines = ["\\multicolumn{4}{@{}l}{\\textit{Session 1}} \\\\",
             line("Template difference (ECC)", s1, "template_diff"),
             line("AnomalyDINO 448", s1, "anomalydino"), line("672 px only", s1, "anomalydino_A_res672"),
             line("448+672 fusion (A)", s1, A), "\\midrule",
             "\\multicolumn{4}{@{}l}{\\textit{Session 2}} \\\\",
             line("AnomalyDINO 448", s2, "anomalydino"), line("448+672 fusion (A)", s2, A),
             line("A, no rotations at 672", s2, "anomalydino_A_norot672"), line("A, half precision", s2, "anomalydino_A_half"),
             line("A, both", s2, "anomalydino_A_norot672_half"), "\\midrule",
             "\\multicolumn{4}{@{}l}{\\textit{Session 3}} \\\\"]
    for m, label in ((A, "448+672 fusion (A)"), ("anomalydino_A_coreset50", "A, k-centre 50\\,\\%"),
                     ("anomalydino_A_coreset25", "A, k-centre 25\\,\\%"), ("anomalydino_A_coreset10", "A, k-centre 10\\,\\%"),
                     ("anomalydino_A_random10", "A, random 10\\,\\%")):
        lines.append(line(label, s3, m, fit=f"{s3.loc[m].benchmark_fit_mean_s:.1f}"))
    write("efficiency.tex", "\\begin{tabular}{@{}lrrr@{}}\n\\toprule\nMethod & ms/img & peak MiB & fit (s) \\\\\n\\midrule\n"
          + "\n".join(lines) + "\n\\bottomrule\n\\end{tabular}\n")


def table_twelve(df, boot):
    groups = [("Course six", COURSE), ("Held-out six", EXTRA), ("All twelve", COURSE + EXTRA)]
    methods = [("template_diff", "Template"), ("anomalydino", "AnomalyDINO"), (A, "Ours (A)")]
    lines = []
    for gi, (gname, cats) in enumerate(groups):
        for i, (m, label) in enumerate(methods):
            g = df[(df.method == m) & df.category.isin(cats)]
            assert len(g) == len(cats) * 12, (m, gname, len(g))
            per_seed = g.groupby(["seed", "shots"])[["image_auroc", "pixel_auroc", "aupro"]].mean().groupby("seed").mean()
            cells = [f"{per_seed[k].mean():.2f}{{\\tiny$\\pm${per_seed[k].std(ddof=1):.2f}}}" for k in per_seed]
            first = f"\\multirow{{3}}{{*}}{{{gname}}}" if i == 0 else ""
            lines.append(f"{first} & {label} & " + " & ".join(cells) + " \\\\")
        if gi < 2:
            lines.append("\\midrule")
    write("twelve.tex", "\\begin{tabular}{@{}llccc@{}}\n\\toprule\nCategories & Method & I-AUROC & P-AUROC & AUPRO \\\\\n\\midrule\n"
          + "\n".join(lines) + "\n\\bottomrule\n\\end{tabular}\n")


def table_robustness(boot):
    rob = pd.read_csv(R3 / "summary/summary_robustness.csv").set_index(["perturbation", "method"])
    names = [("brightness", "Darker ($\\times 0.7$)"), ("rotate", "Rotation $5^\\circ$"), ("noise", "Gaussian noise"),
             ("blur", "Gaussian blur"), ("jpeg", "JPEG, quality 30")]
    lines = []
    for p, label in names:
        cells = []
        for clean, pert in (("template_diff", f"template_diff_rob_{p}"), ("anomalydino", f"anomalydino_rob_{p}"),
                            (A, f"anomalydino_A_rob_{p}")):
            d, _, sig = ci(boot, f"{pert} vs {clean}", digits=1)
            cells.append(f"\\textbf{{{d}}}" if sig else d)
        fpr = [f"{rob.loc[(p, m)].test_fpr:.0f}" for m in ("anomalydino", A)]
        adv, _, sig = ci(boot, f"anomalydino_A_rob_{p} vs anomalydino_rob_{p}", digits=2)
        lines.append(f"{label} & " + " & ".join(cells) + " & " + " & ".join(fpr) + " & "
                     + (f"\\textbf{{{adv}}}" if sig else adv) + " \\\\")
    clean = [f"{rob.loc[('blur', m)].test_fpr_clean:.0f}" for m in ("anomalydino", A)]
    adv, _, _ = ci(boot, f"{A} vs anomalydino")
    lines.insert(0, f"Clean test images & 0 & 0 & 0 & {clean[0]} & {clean[1]} & \\textbf{{{adv}}} \\\\\n\\midrule")
    write("robustness.tex", "\\begin{tabular}{@{}lrrrrrr@{}}\n\\toprule\n"
          " & \\multicolumn{3}{c}{$\\Delta$ I-AUROC (pp)} & \\multicolumn{2}{c}{FPR (\\%)} & A$-$448 \\\\\n"
          "\\cmidrule(lr){2-4}\\cmidrule(lr){5-6}\n"
          "Test perturbation & Templ. & 448 & A & 448 & A & (pp) \\\\\n\\midrule\n" + "\n".join(lines)
          + "\n\\bottomrule\n\\end{tabular}\n")


def table_calibration():
    c = pd.read_csv(R2 / "summary/calibration_gap_overall.csv").set_index("method")
    rng = np.random.default_rng(0)
    theory = {}
    for n in (20, 100):  # Median exceedance for uniform scores and linear percentile interpolation
        s = np.sort(rng.uniform(size=(200000, n)), axis=1)
        pos = (n - 1) * 0.95
        k, w = int(pos), pos - int(pos)
        theory[n] = 100 * np.median(1 - (s[:, k] * (1 - w) + s[:, k + 1] * w))
    lines = [f"Protocol: first 20 sorted & -- & {c.loc['anomalydino'].fpr_first20:.1f} & {c.loc[A].fpr_first20:.1f} \\\\",
             f"Random 20 (median) & {theory[20]:.1f} & {c.loc['anomalydino'].fpr_random20_median:.1f} & {c.loc[A].fpr_random20_median:.1f} \\\\",
             f"100 other normals & {theory[100]:.1f} & {c.loc['anomalydino'].fpr_large_sample:.1f} & {c.loc[A].fpr_large_sample:.1f} \\\\"]
    write("calibration.tex", "\\begin{tabular}{@{}lccc@{}}\n\\toprule\nCalibration images & Uniform ref. & 448 & A \\\\\n\\midrule\n"
          + "\n".join(lines) + "\n\\bottomrule\n\\end{tabular}\n")


# ------------------------------------------------------------------ figures
def fig_fewshot(df):
    fig, axes = plt.subplots(1, 3, figsize=(6.9, 2.05))
    for ax, (k, name) in zip(axes, (("image_auroc", "Image AUROC (%)"), ("pixel_auroc", "Pixel AUROC (%)"), ("aupro", "AUPRO (%)"))):
        for m, label, color, marker in (("anomalydino", "AnomalyDINO 448", C448, "o"), ("anomalydino_A_res672", "672 only", C672, "^"),
                                        (A, "448+672 fusion (ours)", CA, "s")):
            g = df[(df.method == m) & df.category.isin(COURSE)].groupby(["shots", "seed"])[k].mean().groupby("shots")
            ax.errorbar(range(4), g.mean(), yerr=g.std(ddof=1), label=label, color=color, marker=marker, ms=3.5, lw=1.2, capsize=2)
        ax.set_xticks(range(4))
        ax.set_xticklabels([1, 2, 4, 8])
        ax.set_xlabel("reference images $k$")
        ax.set_ylabel(name)
        ax.grid(alpha=0.3)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(pad=0.3, rect=(0, 0, 1, 0.92))
    fig.savefig(FIG / "fewshot.pdf")
    plt.close(fig)
    print("fig/fewshot.pdf")


def fig_tradeoff(df):
    eff = pd.read_csv(R3 / "summary/budget_efficiency.csv")
    fig, axes = plt.subplots(1, 2, figsize=(3.3, 1.75), sharey=True)
    full = eff[eff.budget == 1.0]
    for sel, color, marker, label in (("k-centre", CA, "s", "k-centre"), ("random", C448, "o", "random")):
        s = pd.concat([full, eff[eff.selector == sel]]).sort_values("budget")
        axes[0].plot(s.budget * 100, s.image_auroc, color=color, marker=marker, ms=3.5, lw=1.2, label=label)
        axes[1].plot(s.cuda_peak_mib, s.image_auroc, color=color, marker=marker, ms=3.5, lw=1.2, label=label)
    axes[0].set_xscale("log")
    axes[0].set_xticks([10, 25, 50, 100])
    axes[0].set_xticklabels(["10", "25", "50", "100"])
    axes[0].set_xlabel("bank kept (%)")
    axes[0].set_ylabel("Image AUROC (%)")
    axes[1].set_xlabel("peak GPU memory (MiB)")
    for ax in axes:
        ax.axhline(df[(df.method == "anomalydino") & df.category.isin(COURSE)].image_auroc.mean(), color=CTD, ls=":", lw=1)
        ax.grid(alpha=0.3)
    axes[1].text(axes[1].get_xlim()[1], df[(df.method == "anomalydino") & df.category.isin(COURSE)].image_auroc.mean() + 0.02,
                 "448 baseline ", ha="right", va="bottom", fontsize=6, color=CTD)
    # sharey already hides the right axis labels; set_yticklabels([]) here would also blank the left axis
    axes[0].legend(frameon=False, loc="center right")
    fig.tight_layout(pad=0.3, w_pad=0.6)
    fig.savefig(FIG / "coreset.pdf", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print("fig/coreset.pdf")


def box(ax, x, y, w, h, text, color="#eef2f7", edge="#3b4a5a", fontsize=6.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=color, ec=edge, lw=0.8))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fontsize, weight="bold" if bold else "normal")


def arrow(ax, p, q, color="#3b4a5a", style="-|>", ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=7, lw=0.8, color=color, ls=ls,
                                 shrinkA=0, shrinkB=0))


def fig_pipeline():
    fig, ax = plt.subplots(figsize=(6.9, 2.9))
    ax.set_xlim(0, 20)
    ax.set_ylim(0, 8.7)
    ax.axis("off")
    blue, red, grey, green, f = "#dfe8f5", "#f8dedd", "#eeeeee", "#e2f0e4", 6.2
    c1, c2, c3, w = 3.8, 7.1, 10.4, 2.9
    # shared inputs
    box(ax, 0.1, 6.2, 2.4, 1.5, "$k$ normal\nreferences\n$k$ = 1, 2, 4, 8", green, fontsize=f)
    box(ax, 0.1, 3.7, 2.4, 1.4, "test image", green, fontsize=f)
    box(ax, 0.1, 0.1, 2.4, 1.5, "20 calibration\nnormals\n(threshold only)", green, fontsize=f)
    rows = {"p1": 7.0, "p2": 4.6, "p3": 2.2}
    for y, color in ((rows["p1"], "#777777"), (rows["p2"], C448), (rows["p3"], CA)):
        arrow(ax, (2.5, 6.95), (c1, y + 0.65), color=color)      # references
        arrow(ax, (2.5, 4.4), (c1, y + 0.35), color=color)       # test image
    # Part 1
    ax.text(c1, 8.25, "Part 1: template difference (CPU)", fontsize=7, weight="bold", color="#555555")
    box(ax, c1, rows["p1"], w, 1.0, "nearest template\n+ ECC alignment", grey, fontsize=f)
    box(ax, c2, rows["p1"], w, 1.0, "|RGB| + (1$-$SSIM),\nopening, blur", grey, fontsize=f)
    arrow(ax, (c1 + w, 7.5), (c2, 7.5))
    # Part 2
    ax.text(c1, 5.85, "Part 2: AnomalyDINO, 448 px", fontsize=7, weight="bold", color=C448)
    box(ax, c1, rows["p2"], w, 1.0, "DINOv2 ViT-S/14\npatches at 448 px", blue, fontsize=f)
    box(ax, c2, rows["p2"], w, 1.0, "memory bank $M_{448}$\n(8 rotations)", blue, fontsize=f)
    box(ax, c3, rows["p2"], 3.1, 1.0, "PCA foreground mask,\n1-NN cosine distance,\nscore: mean of top 1 %", blue, fontsize=5.8)
    arrow(ax, (c1 + w, 5.1), (c2, 5.1))
    arrow(ax, (c2 + w, 5.1), (c3, 5.1))
    # Part 3
    ax.text(c1, 3.45, "Part 3 (ours): 672 px branch + fusion", fontsize=7, weight="bold", color=CA)
    box(ax, c1, rows["p3"], w, 1.0, "DINOv2 ViT-S/14\npatches at 672 px", red, fontsize=f)
    box(ax, c2, rows["p3"], w, 1.0, "memory bank $M_{672}$\n(8 rotations)", red, fontsize=f)
    box(ax, c3, rows["p3"], 3.1, 1.0, "PCA foreground mask,\n1-NN cosine distance,\nscore: mean of top 1 %", red, fontsize=5.8)
    arrow(ax, (c1 + w, 2.7), (c2, 2.7), color=CA)
    arrow(ax, (c2 + w, 2.7), (c3, 2.7), color=CA)
    box(ax, c2 - 0.5, 0.75, w + 0.5, 0.8, "optional: k-centre coreset\nkeeps 10 % of each bank", "#fff4d6", fontsize=5.8)
    arrow(ax, (c2 + w / 2, 2.2), (c2 + w / 2, 1.55), color="#b58900", style="<|-|>")
    # the same selection is applied to M_448: route a line through the gap between the bank and kNN columns
    gx = c2 + w + 0.2
    ax.plot([c2 + w, gx, gx, c2 + w - 0.4], [1.15, 1.15, 4.3, 4.3], color="#b58900", lw=0.8, ls=(0, (2, 1.5)))
    arrow(ax, (c2 + w - 0.4, 4.3), (c2 + w - 0.4, rows["p2"]), color="#b58900")
    # fusion and outputs
    box(ax, 13.8, 3.2, 2.6, 1.6, "fusion:\nmean of upsampled\nmaps and of scores", red, fontsize=5.8)
    arrow(ax, (13.5, 5.1), (13.8, 4.45))
    arrow(ax, (13.5, 2.7), (13.8, 3.55), color=CA)
    box(ax, 16.7, 5.2, 3.2, 1.1, "anomaly map\n(method-specific smoothing)", "#ffffff", fontsize=f)
    box(ax, 16.7, 3.45, 3.2, 1.1, "image score $s$", "#ffffff", fontsize=f)
    box(ax, 16.7, 0.1, 3.2, 1.6, "OK / NG:  $s > \\tau$\n$\\tau$: 95th percentile of\ncalibration scores", "#ffffff", fontsize=f)
    arrow(ax, (16.4, 4.3), (16.7, 5.5))
    arrow(ax, (16.4, 4.0), (16.7, 4.0))
    arrow(ax, (18.3, 3.45), (18.3, 1.7))
    arrow(ax, (2.5, 0.4), (16.7, 0.4), ls="--")
    ax.text(13.3, 0.55, "scored by the same method", fontsize=5.8, ha="center", color="#555555")
    ax.plot([c2 + w, 18.3], [7.5, 7.5], color="#3b4a5a", lw=0.8)
    arrow(ax, (18.3, 7.5), (18.3, 6.3))
    ax.text(14.2, 7.65, "Part 1 yields the same three outputs", fontsize=5.8, ha="center", color="#555555")
    fig.tight_layout(pad=0.1)
    fig.savefig(FIG / "pipeline.pdf")
    plt.close(fig)
    print("fig/pipeline.pdf")


def tile_boxes(img):
    """Bounding boxes of the image tiles in the archived panel: 10 rows x 7 columns."""
    a = np.asarray(img.convert("L"))
    dark = a < 245
    rows = dark.mean(axis=1) > 0.5          # a tile row is mostly non-white
    edges = np.flatnonzero(np.diff(np.r_[0, rows.astype(int), 0]))
    bands = [(s, e) for s, e in zip(edges[::2], edges[1::2]) if e - s > 100]
    boxes = []
    for top, bottom in bands:
        cols = dark[top:bottom].mean(axis=0) > 0.5
        ce = np.flatnonzero(np.diff(np.r_[0, cols.astype(int), 0]))
        boxes.append([(s, top, e, bottom) for s, e in zip(ce[::2], ce[1::2]) if e - s > 100])
    return boxes


def fig_difficult():
    src = Image.open(R1 / "figures/difficult_examples.png").convert("RGB")
    boxes = tile_boxes(src)
    assert len(boxes) == 10 and all(len(b) == 7 for b in boxes), [len(b) for b in boxes]
    meta = pd.read_csv(R1 / "figures/difficult_examples.csv")
    cols = [(0, "input"), (None, "input (zoom)"), (1, "ground truth"), (2, "template"), (3, "AnomalyDINO 448"), (4, "ours (448+672)")]
    fig, axes = plt.subplots(5, 6, figsize=(6.9, 5.6))
    for i in range(5):
        r = meta.iloc[i]
        kind = "defect" if r.label == 1 else "normal"
        decisions = {3: (r.template_diff_score, r.template_diff_decision), 4: (r.anomalydino_score, r.anomalydino_decision),
                     5: (r[f"{A}_score"], r[f"{A}_decision"])}
        for j, (col, title) in enumerate(cols):
            ax = axes[i, j]
            tile = src.crop(boxes[2 * i][0]) if j == 0 else src.crop(boxes[2 * i + 1][0 if col is None else col])
            ax.imshow(tile)
            ax.set_xticks([])
            ax.set_yticks([])
            if i == 0:
                ax.set_title(title, fontsize=7, pad=3)
            if j == 0:
                ax.set_ylabel(f"({'abcde'[i]}) {r.category.replace('_', ' ')}\n{kind}", fontsize=7)
            if j in decisions:
                score, dec = decisions[j]
                wrong = (dec == "NG") != (r.label == 1)
                ax.set_xlabel(f"{score:.3f}  {dec}" + ("  (wrong)" if wrong else ""), fontsize=6.5,
                              color="#b22222" if wrong else "#1b7837", labelpad=2)
    fig.tight_layout(pad=0.2, h_pad=0.35, w_pad=0.2)
    fig.savefig(FIG / "difficult.png", dpi=300)
    plt.close(fig)
    print("fig/difficult.png")


def table_sensitivity():
    """Part 1 design choices (4-shot, seed 0): thumbnail size and RGB/SSIM weights."""
    s = pd.read_csv(RS / "summary_by_category.csv")
    m = s.groupby("variant")[["image_auroc", "pixel_auroc", "aupro_030"]].mean() * 100
    b = pd.read_csv(RS / "paired_bootstrap.csv").set_index("comparison")
    order = [("thumb16", "16", "0.5/0.5"), ("thumb32", "32", "0.5/0.5"), ("thumb64", "64", "0.5/0.5"),
             ("rgb_only", "32", "1/0"), ("rgb75_ssim25", "32", "0.75/0.25"),
             ("rgb25_ssim75", "32", "0.25/0.75"), ("ssim_only", "32", "0/1")]
    lines = []
    for v, th, w in order:
        r = m.loc[v]
        if v == "thumb32":
            d = "\\multicolumn{1}{c}{--} & \\multicolumn{1}{c}{--}"
        else:
            x = b.loc[f"{v} vs thumb32"]
            delta = f"{x.delta_pp:+.2f}"
            if not (x.ci95_low_pp <= 0 <= x.ci95_high_pp):
                delta = f"\\textbf{{{delta}}}"
            d = f"{delta} & [{x.ci95_low_pp:+.2f}, {x.ci95_high_pp:+.2f}]"
        name = f"{th}\\,px, {w}" + (" (Part 1)" if v == "thumb32" else "")
        lines.append(f"{name} & {r.image_auroc:.2f} & {r.pixel_auroc:.2f} & {r.aupro_030:.2f} & {d} \\\\")
        if v == "thumb64":
            lines.append("\\midrule")
    write("sensitivity.tex", "\\begin{tabular}{@{}lccc r@{\\,}l@{}}\n\\toprule\n"
          "Thumbnail, RGB/SSIM & I-AUROC & P-AUROC & AUPRO & \\multicolumn{2}{c}{$\\Delta$ I-AUROC [95\\,\\% CI]} \\\\\n\\midrule\n"
          + "\n".join(lines) + "\n\\bottomrule\n\\end{tabular}\n")


def main():
    TAB.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    df, boot = runs(), bootstraps()
    table_main()
    table_overall(df)
    table_ablation(df, boot)
    table_efficiency()
    table_twelve(df, boot)
    table_robustness(boot)
    table_calibration()
    table_sensitivity()
    fig_fewshot(df)
    fig_tradeoff(df)
    fig_pipeline()
    fig_difficult()


if __name__ == "__main__":
    main()
