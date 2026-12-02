"""Run the OFFICIAL AnomalyCLIP test.py on selected categories (reproduction table).

Applies runtime patches only, without editing third_party/AnomalyCLIP:
  * torch.load(..., map_location="cpu")  (checkpoints were saved on CUDA)
  * CLIP download_root -> ~/.cache/clip  (hard-coded to the authors' server)
  * pkg_resources shim                   (removed in setuptools >= 81)
  * restrict the hard-coded class list to --categories
It also writes the meta.json the official loader expects.

Optional extension of the brief. For VisA the checkpoint trained on MVTec AD
(9_12_4_multiscale_visa) is used, so no VisA label is seen during training:

  python scripts/run_official_anomalyclip.py --data-root data/VisA_pytorch/1cls --dataset visa \
      --categories candle capsules cashew chewinggum fryum pipe_fryum --save-path results_official/anomalyclip
"""
import argparse
import functools
import json
import os
import runpy
import sys
import types
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fsad import settings  # noqa: E402
from fsad.data import find_mask  # noqa: E402

REPO = ROOT / "third_party" / "AnomalyCLIP"
CHECKPOINTS = {"mvtec": "9_12_4_multiscale", "visa": "9_12_4_multiscale_visa"}


def write_meta(data_root: Path, categories):
    """Same format as the official generate_dataset_json scripts, for the chosen categories only."""
    info = {"train": {}, "test": {}}
    for cls in categories:
        for phase in ("train", "test"):
            items = []
            for specie in sorted(os.listdir(data_root / cls / phase)):
                abnormal = specie != "good"
                for name in sorted(os.listdir(data_root / cls / phase / specie)):
                    mask = ""
                    if abnormal:  # MVTec: <stem>_mask.png, VisA (1cls): <stem>.png
                        found = find_mask(str(data_root / cls / phase / specie / name))
                        mask = str(Path(found).relative_to(data_root)) if found else ""
                    items.append({"img_path": f"{cls}/{phase}/{specie}/{name}", "mask_path": mask,
                                  "cls_name": cls, "specie_name": specie, "anomaly": int(abnormal)})
            info[phase][cls] = items
    (data_root / "meta.json").write_text(json.dumps(info, indent=4))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", default=settings.DATA_ROOT)
    ap.add_argument("--dataset", default="visa", choices=list(CHECKPOINTS))
    ap.add_argument("--categories", nargs="+", required=True)
    ap.add_argument("--save-path", default="results_official/anomalyclip")
    args = ap.parse_args()
    args.data_root = settings.require_data_root(args.data_root)
    data_root, save_path = Path(args.data_root).resolve(), Path(args.save_path).resolve()
    write_meta(data_root, args.categories)

    os.chdir(REPO)
    sys.path.insert(0, str(REPO))
    _load = torch.load
    torch.load = lambda *a, **k: _load(*a, **{**k, "map_location": "cpu"})
    try:
        import pkg_resources  # noqa: F401
    except ImportError:
        import packaging.version
        shim = types.ModuleType("pkg_resources")
        shim.packaging = packaging
        sys.modules["pkg_resources"] = shim
    import AnomalyCLIP_lib
    import dataset
    AnomalyCLIP_lib.load = functools.partial(AnomalyCLIP_lib.load,
                                             download_root=str(Path(settings.CLIP_CACHE).expanduser()))
    original_init = dataset.Dataset.__init__

    def init(self, *a, **k):
        original_init(self, *a, **k)
        self.obj_list = list(args.categories)

    dataset.Dataset.__init__ = init

    sys.argv = ["test.py", "--dataset", args.dataset, "--data_path", str(data_root),
                "--save_path", str(save_path),
                "--checkpoint_path", f"checkpoints/{CHECKPOINTS[args.dataset]}/epoch_15.pth",
                "--features_list", "6", "12", "18", "24", "--image_size", "518",
                "--depth", "9", "--n_ctx", "12", "--t_n_ctx", "4"]
    runpy.run_path("test.py", run_name="__main__")


if __name__ == "__main__":
    main()
