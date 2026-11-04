"""Common interface for every anomaly detector in this project."""
from typing import Dict, List, Optional, Tuple

import numpy as np

from fsad.utils import PeakMemory, StageTimer, get_device


def mean_top1p(values: np.ndarray) -> float:
    """Mean of the top 1% values (max when there are fewer than 100 values)."""
    flat = np.sort(values.ravel())[::-1]
    k = int(len(flat) * 0.01)
    return float(flat[0]) if k == 0 else float(flat[:k].mean())


class AnomalyDetector:
    """fit() sees only normal reference images; predict() returns
    (image score, anomaly map at the input image's H x W)."""

    name = "base"
    zero_shot = False  # True: ignores references, evaluated once with shots = 0

    def __init__(self, device: str = "auto"):
        self.device = get_device(device)
        self.memory = PeakMemory(self.device)
        self.timer = StageTimer(self.device, self.memory)

    def fit(self, ref_images: List[np.ndarray], category: str = "", dataset: str = "",
            ref_keys: Optional[List[str]] = None) -> None:
        raise NotImplementedError

    def predict(self, image: np.ndarray, key: Optional[str] = None) -> Tuple[float, np.ndarray]:
        raise NotImplementedError

    def model_info(self) -> Dict:
        """Memory-bank size, parameter count, etc. Reported in metrics.json."""
        return {}

    def reset_stats(self) -> None:
        self.timer.reset()
        self.memory.reset()

    def clear_cache(self) -> None:
        """Called between categories; methods that cache features override this."""
