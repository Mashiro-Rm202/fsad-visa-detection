"""Copy compact, machine-independent evidence of a round (2, 3, ...) into the repository.

Result folders contain large maps and absolute paths of the machine that produced
them. This script writes only what is needed to check and report the results:

  <dest>/runs.jsonl                every metrics.json (paths reduced to file names)
  <dest>/predictions.csv.gz        every scores.csv (paths relative to the data root)
  <dest>/calibration_scores.jsonl  every calibration_scores.json (R1)
  <dest>/summary/                  *.md / *.csv of the round-2 analyses, tables, benchmark
  <dest>/environment.json          git commit, platform, Python / PyTorch, device, settings
  <dest>/manifest.json             SHA-256 of every packaged file
  <dest>/README.md                 file list + a section for the conclusions (fill in by hand)

Maps (maps.npz), panels, data and weights are not copied.

  python scripts/package_round2.py --results results/round2 --dest experiments/visa6_round2_2026-11-10
  python scripts/package_round2.py --results results/round3 --dest experiments/visa6_round3_<date> \
      --title "Round 3" --plan docs/round3_plan.md
"""
import argparse
import gzip
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fsad import settings  # noqa: E402


def rel_image(path: str, data_root: str) -> str:
    """<category>/<split>/<type>/<file>, independent of the machine."""
    parts = Path(str(path).replace("\\", "/")).parts
    for i in range(len(parts) - 1, 0, -1):
        if parts[i] in ("test", "train", "ground_truth"):
            return "/".join(parts[i - 1:])
    return Path(path).name


def scrub(obj, data_root):
    """Replaces absolute paths in nested metadata by relative ones."""
    if isinstance(obj, dict):
        return {k: scrub(v, data_root) for k, v in obj.items()}
    if isinstance(obj, list):
        return [scrub(v, data_root) for v in obj]
    if isinstance(obj, str):
        prefix, rest = ("file:", obj[5:]) if obj.startswith("file:") else ("", obj)
        if rest.startswith("/") or (len(rest) > 2 and rest[1] == ":"):
            unix = rest.replace("\\", "/")
            if "/test/" in unix or "/train/" in unix:
                return prefix + rel_image(rest, data_root)
            try:  # inside the repository (e.g. splits/visa): keep it, relative
                return prefix + str(Path(rest).resolve().relative_to(ROOT))
            except ValueError:
                return prefix + "<local path>"
    return obj


def git_commit():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                              check=True).stdout.strip()
    except Exception:
        return "unknown"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True, help="round-2 output folder (FSAD_RESULTS/round2)")
    ap.add_argument("--dest", default=f"experiments/visa6_round2_{time.strftime('%Y-%m-%d')}")
    ap.add_argument("--data-root", default=settings.DATA_ROOT)
    ap.add_argument("--title", default="Round 2", help="README heading")
    ap.add_argument("--plan", default="docs/round2_plan.md", help="plan with the decision rules")
    args = ap.parse_args()
    res, dest = Path(args.results), ROOT / args.dest if not Path(args.dest).is_absolute() else Path(args.dest)
    (dest / "summary").mkdir(parents=True, exist_ok=True)

    runs, preds, calib = [], [], []
    for mfile in sorted(res.glob("**/visa/*/*/shot*_seed*/metrics.json")):
        run = mfile.parent
        meta = json.loads(mfile.read_text())
        meta["run_folder"] = str(run.relative_to(res))
        runs.append(scrub(meta, args.data_root))
        if (run / "scores.csv").exists():
            df = pd.read_csv(run / "scores.csv")
            df["path"] = df["path"].map(lambda p: rel_image(p, args.data_root))
            df.insert(0, "seed", meta["seed"])
            df.insert(0, "shots", meta["shots"])
            df.insert(0, "category", meta["category"])
            df.insert(0, "method", run.parents[1].name)
            preds.append(df)
    for cfile in sorted(res.glob("**/calibration_scores.json")):
        c = json.loads(cfile.read_text())
        c["run_folder"] = str(cfile.parent.relative_to(res))
        calib.append(c)

    # UTF-8 and LF on every OS, so the manifest hashes do not depend on the machine
    with open(dest / "runs.jsonl", "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(r) + "\n" for r in runs)
    if preds:
        with gzip.open(dest / "predictions.csv.gz", "wt", encoding="utf-8", newline="") as f:
            pd.concat(preds, ignore_index=True).to_csv(f, index=False, lineterminator="\n")
    if calib:
        with open(dest / "calibration_scores.jsonl", "w", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(c) + "\n" for c in calib)
    copied = []
    for pattern in ("*.md", "*.csv", "summary_tables/*.md", "summary_tables/*.csv", "summary_tables/*.png",
                    "summary/*.md", "summary/*.csv", "summary/*.png", "benchmark/*.csv", "benchmark/*.json"):
        for f in sorted(res.glob(pattern)):
            target = dest / "summary" / (f.parent.name + "_" + f.name if f.parent != res else f.name)
            shutil.copy2(f, target)
            copied.append(target.name)

    env = {"git_commit": git_commit(), "packaged": time.strftime("%Y-%m-%d %H:%M:%S"),
           "platform": platform.platform(), "python": sys.version.split()[0],
           "settings": {"device": settings.DEVICE, "threads": settings.THREADS,
                        "dinov2_hub": "local" if Path(settings.DINOV2_HUB).expanduser().is_dir() else settings.DINOV2_HUB}}
    try:
        import torch
        env["torch"] = torch.__version__
        if torch.cuda.is_available():
            env["cuda_device"] = torch.cuda.get_device_name(0)
            env["cuda"] = torch.version.cuda
    except ImportError:
        pass
    (dest / "environment.json").write_text(json.dumps(env, indent=2))

    methods = sorted({r["method"] + (f"_{r['tag']}" if r.get("tag") else "") for r in runs})
    readme = dest / "README.md"
    if not readme.exists():
        readme.write_text(
            f"# {args.title} results ({time.strftime('%Y-%m-%d')})\n\n"
            f"Plan and decision rules: [{args.plan}](../../{args.plan}). "
            f"Code: `{env['git_commit'][:7]}`. Machine: see [environment.json](environment.json).\n\n"
            f"- {len(runs)} runs ({', '.join(methods)})\n"
            f"- {sum(len(p) for p in preds)} per-image predictions, {len(calib)} calibration re-scorings\n"
            f"- summaries: {', '.join(copied) if copied else '-'}\n\n"
            "## Conclusions\n\n"
            f"_Fill in per item of {args.plan}: result, paired bootstrap CI, decision._\n")
    manifest = {str(f.relative_to(dest)): hashlib.sha256(f.read_bytes()).hexdigest()
                for f in sorted(dest.rglob("*")) if f.is_file() and f.name != "manifest.json"}
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"Packaged {len(runs)} runs, {len(calib)} calibration files, {len(copied)} summaries -> {dest}")


if __name__ == "__main__":
    main()
