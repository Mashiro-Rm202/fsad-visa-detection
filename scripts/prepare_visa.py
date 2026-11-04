"""Convert VisA (Zou et al., ECCV 2022) to the MVTec layout using the official 1-class split.

Input : <visa_root>/split_csv/1cls.csv and <visa_root>/<category>/Data/...
        (the extracted VisA_20220922.tar)
Output: <out>/<category>/{train/good, test/good, test/anomaly, ground_truth/anomaly}

  python scripts/prepare_visa.py --visa-root data/VisA_20220922 --out data/visa
"""
import argparse
import csv
import shutil
from pathlib import Path

import numpy as np
from PIL import Image


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--visa-root", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    root, out = Path(args.visa_root), Path(args.out)

    counts = {}
    with open(root / "split_csv" / "1cls.csv") as f:
        for row in csv.DictReader(f):
            cat, split, label = row["object"], row["split"], row["label"]
            src = root / row["image"]
            if label == "normal":
                dst = out / cat / split / "good" / src.name
            else:
                dst = out / cat / "test" / "anomaly" / src.name
                mask = np.array(Image.open(root / row["mask"]).convert("L")) > 0
                mask_dst = out / cat / "ground_truth" / "anomaly" / f"{src.stem}_mask.png"
                mask_dst.parent.mkdir(parents=True, exist_ok=True)
                Image.fromarray(mask.astype(np.uint8) * 255).save(mask_dst)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            key = (cat, split, label)
            counts[key] = counts.get(key, 0) + 1

    for (cat, split, label), n in sorted(counts.items()):
        print(f"{cat:12s} {split:5s} {label:8s} {n}")


if __name__ == "__main__":
    main()
