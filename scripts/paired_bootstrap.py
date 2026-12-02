"""Paired bootstrap over test images for image-AUROC differences between two methods.

The 72 (category, shots, seed) pairs of a comparison are not independent samples:
all seeds of a category share the same test images. The uncertainty that matters is
the finite test set. For every bootstrap round the test images of each category are
resampled once (stratified by label) and the SAME indices are used for both methods
and for all seeds and shots, so the difference is paired. Each round gives the
six-category mean difference per shot (averaged over seeds) and overall.

Input: predictions.csv.gz of an experiment record (per-image scores of every run).

  python scripts/paired_bootstrap.py --record experiments/visa6_userplan_2026-11-04 \
      --pair anomalydino_A_res448_672:anomalydino --pair anomalydino_A_res448_672:anomalydino_A_res672

--did A:B:C:D gives the difference of differences (A - B) - (C - D) with the same paired
resampling, e.g. whether A loses less than the baseline under a test perturbation:
  --did anomalydino_A_rob_blur:anomalydino_A_res448_672:anomalydino_rob_blur:anomalydino
--categories restricts the comparison to some categories (names or a preset).
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fsad.data import resolve_categories  # noqa: E402


def auroc(labels: np.ndarray, scores: np.ndarray) -> np.ndarray:
    """Mann-Whitney AUROC; scores (..., n) share one label vector (n,). Ties count 1/2."""
    pos, neg = scores[..., labels == 1], scores[..., labels == 0]
    greater = (pos[..., :, None] > neg[..., None, :]).mean(axis=(-1, -2))
    ties = (pos[..., :, None] == neg[..., None, :]).mean(axis=(-1, -2))
    return greater + 0.5 * ties


def collect(roots):
    frames = []
    for root in roots:
        for f in Path(root).glob("*/*/shot*_seed*/scores.csv"):
            shots, seed = (int(x) for x in f.parent.name.replace("shot", "").split("_seed"))
            df = pd.read_csv(f)
            df["method"], df["category"], df["shots"], df["seed"] = f.parents[2].name, f.parents[1].name, shots, seed
            frames.append(df)
    if not frames:
        raise SystemExit(f"No scores.csv under {roots}")
    return pd.concat(frames, ignore_index=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--record", default="experiments/visa6_userplan_2026-11-04")
    ap.add_argument("--predictions", nargs="+", default=None,
                    help="per-image predictions file(s) (default: <record>/predictions.csv.gz)")
    ap.add_argument("--results", nargs="+", default=None,
                    help="<out>/<dataset> folders of scripts/run.py; scores.csv of every run is collected "
                         "(method = run folder name). Combined with --predictions if both are given")
    ap.add_argument("--pair", action="append", default=[], help="METHOD:BASELINE (method directory names)")
    ap.add_argument("--did", action="append", default=[], help="A:B:C:D = (A - B) - (C - D)")
    ap.add_argument("--categories", nargs="+", default=None, help="only these categories (names or a preset)")
    ap.add_argument("--rounds", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=None, help="default: <record>/summary/paired_bootstrap.{csv,md}")
    args = ap.parse_args()
    if not args.pair and not args.did:
        ap.error("give at least one --pair or --did")
    record = Path(args.record)
    # --results and --predictions can be combined, e.g. new runs vs. published round-1 predictions
    frames = []
    if args.predictions or not args.results:
        frames += [pd.read_csv(f) for f in (args.predictions or [record / "predictions.csv.gz"])]
    if args.results:
        frames.append(collect(args.results))
    pred = pd.concat(frames, ignore_index=True)
    if args.categories:
        pred = pred[pred.category.isin(resolve_categories(args.categories))]
    # pair images by label + file name: the defect folder is "bad" or "anomaly" depending on how
    # VisA was prepared, and absolute paths differ between machines
    # Avoid repeated pathlib parsing/native callbacks on the full prediction
    # frame under WSL. Inputs are image files: retain the same final filename.
    image_names = [p.replace("\\", "/").rsplit("/", 1)[-1] for p in pred["path"].tolist()]
    pred["image"] = pred["label"].astype(str) + "/" + pd.Series(image_names, index=pred.index)
    rng = np.random.default_rng(args.seed)

    # every comparison is a signed sum of image AUROCs: a pair is (+1, -1), a did (+1, -1, -1, +1)
    comparisons = []
    for pair in args.pair:
        method, base = pair.split(":")
        comparisons.append((pair, f"{method} vs {base}", [(method, 1.0), (base, -1.0)]))
    for did in args.did:
        a, b, c, d = did.split(":")
        comparisons.append((did, f"({a} vs {b}) - ({c} vs {d})", [(a, 1.0), (b, -1.0), (c, -1.0), (d, 1.0)]))

    rows = []
    for pair, label, terms in comparisons:
        methods = list(dict.fromkeys(m for m, _ in terms))
        weights = np.array([sum(w for m2, w in terms if m2 == m) for m in methods])
        sub = pred[pred.method.isin(methods)]
        if sub.method.nunique() != len(methods):
            missing = set(methods) - set(sub.method.unique())
            print(f"[skip] {pair}: no predictions for {sorted(missing)}")
            continue
        # only (category, shots, seed) runs that exist for every method
        common_keys = None
        for m in methods:
            keys = set(map(tuple, sub[sub.method == m][["category", "shots", "seed"]].drop_duplicates().values))
            common_keys = keys if common_keys is None else common_keys & keys
        if not common_keys:
            print(f"[skip] {pair}: no common (category, shots, seed)")
            continue
        sub = sub[[k in common_keys for k in map(tuple, sub[["category", "shots", "seed"]].values)]]
        cats = sorted({k[0] for k in common_keys})
        shots = sorted({k[1] for k in common_keys})
        seeds = sorted({k[2] for k in common_keys})
        if len(common_keys) != len(cats) * len(shots) * len(seeds):
            print(f"[skip] {pair}: incomplete grid of runs ({len(common_keys)} of {len(cats) * len(shots) * len(seeds)})")
            continue
        # scores[cat] : array (methods, shots, seeds, n_images), same image order everywhere
        data = {}
        mismatch = False
        for cat in cats:
            c = sub[sub.category == cat]
            images = sorted(c.image.unique())
            labels = c.drop_duplicates("image").set_index("image").loc[images, "label"].to_numpy()
            arr = np.full((len(methods), len(shots), len(seeds), len(images)), np.nan)
            for mi, m in enumerate(methods):
                for si, k in enumerate(shots):
                    for di, s in enumerate(seeds):
                        r = c[(c.method == m) & (c.shots == k) & (c.seed == s)].set_index("image")
                        if len(r) != len(images) or not set(images) <= set(r.index):
                            mismatch = True
                            break
                        arr[mi, si, di] = r.loc[images, "score"].to_numpy()
            data[cat] = (labels, arr)
        if mismatch:
            print(f"[skip] {pair}: the methods were not evaluated on the same test images")
            continue

        def macro_diff(index_by_cat):
            per_cat = []
            for cat in cats:
                labels, arr = data[cat]
                idx = index_by_cat[cat]
                a = auroc(labels[idx], arr[..., idx])          # (methods, shots, seeds)
                per_cat.append(a[0] - a[1] if len(methods) == 2 and weights.tolist() == [1.0, -1.0]
                               else np.tensordot(weights, a, axes=1))
            d = np.mean(per_cat, axis=0)                        # (shots, seeds), six-category mean
            return d.mean(axis=1), np.array([np.mean(per_cat, axis=(1, 2))])[0]

        full = {cat: np.arange(len(data[cat][0])) for cat in cats}
        point_shot, point_cat = macro_diff(full)
        boot_shot, boot_cat = [], []
        for _ in range(args.rounds):
            idx = {}
            for cat in cats:
                labels = data[cat][0]
                pos, neg = np.flatnonzero(labels == 1), np.flatnonzero(labels == 0)
                idx[cat] = np.concatenate([rng.choice(pos, len(pos)), rng.choice(neg, len(neg))])
            s, c = macro_diff(idx)
            boot_shot.append(s)
            boot_cat.append(c)
        boot_shot, boot_cat = np.array(boot_shot), np.array(boot_cat)

        def row(scope, point, samples):
            lo, hi = np.percentile(samples, [2.5, 97.5])
            p = 2 * min((samples <= 0).mean(), (samples >= 0).mean())
            return {"comparison": label, "scope": scope, "delta_pp": 100 * point,
                    "ci95_low_pp": 100 * lo, "ci95_high_pp": 100 * hi,
                    "p_two_sided": min(1.0, max(p, 1 / args.rounds))}

        for si, k in enumerate(shots):
            rows.append(row(f"{k}-shot, {len(cats)}-cat mean", point_shot[si], boot_shot[:, si]))
        rows.append(row(f"all shots, {len(cats)}-cat mean", point_shot.mean(), boot_shot.mean(axis=1)))
        for ci, cat in enumerate(cats):
            rows.append(row(f"{cat} (all shots)", point_cat[ci], boot_cat[:, ci]))

    out = pd.DataFrame(rows)
    target = Path(args.out) if args.out else record / "summary" / "paired_bootstrap"
    out.to_csv(target.with_suffix(".csv"), index=False)
    lines = [f"Image-AUROC difference (percentage points), paired bootstrap over test images "
             f"({args.rounds} rounds, stratified by label, same resample for both methods, all seeds "
             f"and shots). p = two-sided bootstrap p-value (floor 1/rounds).", "",
             "| comparison | scope | Δ (pp) | 95% CI | p |", "|---|---|---:|---|---:|"]
    for r in rows:
        lines.append(f"| {r['comparison']} | {r['scope']} | {r['delta_pp']:+.2f} | "
                     f"[{r['ci95_low_pp']:+.2f}, {r['ci95_high_pp']:+.2f}] | {r['p_two_sided']:.4f} |")
    target.with_suffix(".md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
