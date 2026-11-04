"""Write the calibration / reference file lists without running the official code.

Same rule and same file format as the patched official AnomalyDINO
(scripts/patches/anomalydino_visa_course.patch): the first 20 sorted train/good files
are the calibration set, references are pool[seed*k:(seed+1)*k] of the rest.
Use it to inspect the split early, or to check the official lists:

  python scripts/make_splits.py --data-root data/VisA_pytorch/1cls --out splits/visa_rule
  diff -r splits/visa splits/visa_rule     # after scripts/run_official_anomalydino.sh
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fsad import settings  # noqa: E402
from fsad.data import N_CALIB, resolve_categories, write_split_files  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-root", default=settings.DATA_ROOT)
    ap.add_argument("--out", default="splits/visa_rule")
    ap.add_argument("--categories", nargs="+", default=["course_subset"])
    ap.add_argument("--shots", nargs="+", type=int, default=[1, 2, 4, 8])
    ap.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    ap.add_argument("--n-calib", type=int, default=N_CALIB)
    args = ap.parse_args()
    args.data_root = settings.require_data_root(args.data_root)
    categories = resolve_categories(args.categories, args.data_root)
    counts = write_split_files(args.out, args.data_root, categories, args.shots, args.seeds, args.n_calib)
    for category, n in counts.items():
        print(f"{category:12s} train/good={n:4d}  calibration={args.n_calib}  pool={n - args.n_calib}")
    print(f"Split files written to {args.out}")


if __name__ == "__main__":
    main()
