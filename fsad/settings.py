"""Machine-specific settings, so that no script hard-codes paths, devices or thread counts.

Values come from environment variables; `configs/local.env` (git-ignored, copy it from
`configs/local.env.example`) is loaded first if it exists, and never overrides a
variable that is already set. Command-line options of the scripts override both.
The same file is sourced by the shell scripts.

  FSAD_DATA_ROOT    VisA in the 1cls layout (<root>/<category>/train/good, ...)
  FSAD_DINOV2_HUB   local torch.hub directory of facebookresearch/dinov2 (offline use);
                    default: download from GitHub ("facebookresearch/dinov2")
  FSAD_DEVICE       auto | cuda | cuda:1 | mps | cpu   (default: auto)
  FSAD_THREADS      CPU threads for PyTorch / OpenCV / BLAS (default: library default)
  FSAD_CLIP_CACHE   download folder of the CLIP weights (optional AnomalyCLIP)
"""
import os
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
LOCAL_ENV = ROOT / "configs" / "local.env"


def _load_local_env(path: Path = LOCAL_ENV) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key.startswith("export "):
            key = key[len("export "):].strip()
        value = value.split(" #", 1)[0].strip().strip('"').strip("'")
        os.environ.setdefault(key, os.path.expanduser(os.path.expandvars(value)))


_load_local_env()


def _get(name: str) -> Optional[str]:
    value = os.environ.get(name, "").strip()
    return os.path.expanduser(value) if value else None


DATA_ROOT = _get("FSAD_DATA_ROOT")
DINOV2_HUB = _get("FSAD_DINOV2_HUB") or "facebookresearch/dinov2"
DEVICE = _get("FSAD_DEVICE") or "auto"
THREADS = int(_get("FSAD_THREADS")) if _get("FSAD_THREADS") else None
CLIP_CACHE = _get("FSAD_CLIP_CACHE") or "~/.cache/clip"


def apply_threads(n: Optional[int] = None) -> Optional[int]:
    """Caps CPU threads of PyTorch and OpenCV (n=None: FSAD_THREADS, else leave defaults)."""
    n = n or THREADS
    if n:
        import cv2
        import torch
        torch.set_num_threads(int(n))
        cv2.setNumThreads(int(n))
    return n


def require_data_root(value: Optional[str]) -> str:
    root = value or DATA_ROOT
    if not root:
        raise SystemExit("No data root: pass --data-root or set FSAD_DATA_ROOT (see configs/local.env.example)")
    return root
