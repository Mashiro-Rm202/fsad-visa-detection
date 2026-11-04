"""Offline equivalent of spot-diff's utils/prepare_data.py --split-type 1cls.

The brief prescribes the official command (run inside github.com/amazon-science/spot-diff):

  python utils/prepare_data.py --split-type 1cls --data-folder ./VisA \
      --save-folder ./VisA_pytorch --split-file ./split_csv/1cls.csv

This script writes the same layout from the extracted archive (which also ships
split_csv/1cls.csv), so either can be used:

  <save>/1cls/<category>/train/good/*.JPG
  <save>/1cls/<category>/test/{good,bad}/*.JPG
  <save>/1cls/<category>/ground_truth/bad/<stem>.png     (binarised to 0/255)

  python scripts/prepare_visa.py --visa-root data/VisA --save-folder data/VisA_pytorch
"""
import argparse
import csv
import shutil
from pathlib import Path

import numpy as np
from PIL import Image


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--visa-root", required=True, help="extracted VisA archive (contains split_csv/)")
    ap.add_argument("--save-folder", required=True, help="output; data goes to <save-folder>/1cls")
    ap.add_argument("--split-file", default=None, help="default: <visa-root>/split_csv/1cls.csv")
    ap.add_argument("--categories", nargs="*", default=None, help="default: all 12")
    args = ap.parse_args()
    root, out = Path(args.visa_root), Path(args.save_folder) / "1cls"
    split_file = Path(args.split_file) if args.split_file else root / "split_csv" / "1cls.csv"

    counts = {}
    with open(split_file) as f:
        for row in csv.DictReader(f):
            cat, split = row["object"], row["split"]
            if args.categories and cat not in args.categories:
                continue
            label = "good" if row["label"] == "normal" else "bad"
            src = root / row["image"]
            dst = out / cat / split / label / src.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            if split == "test" and label == "bad":
                mask = np.array(Image.open(root / row["mask"]))
                mask[mask != 0] = 255
                mask_dst = out / cat / "ground_truth" / "bad" / Path(row["mask"]).name
                mask_dst.parent.mkdir(parents=True, exist_ok=True)
                Image.fromarray(mask).save(mask_dst)
            counts[(cat, split, label)] = counts.get((cat, split, label), 0) + 1

    for (cat, split, label), n in sorted(counts.items()):
        print(f"{cat:12s} {split:5s} {label:4s} {n}")


if __name__ == "__main__":
    main()
