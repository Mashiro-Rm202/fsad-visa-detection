"""Shared helpers: device selection, seeding, timing and peak-memory tracking."""
import contextlib
import random
import sys
import time
from collections import defaultdict

import numpy as np
import torch


def get_device(name: str = "auto") -> torch.device:
    if name != "auto":
        return torch.device(name)
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def synchronize(device: torch.device) -> None:
    if device.type == "cuda":
        torch.cuda.synchronize(device)
    elif device.type == "mps":
        torch.mps.synchronize()


class PeakMemory:
    """Peak accelerator memory in MB.

    CUDA reports the true allocator peak. MPS has no peak counter, so we keep the
    maximum of sampled driver allocations. CPU falls back to process max RSS
    (not resettable, so it is an upper bound for the whole process).
    """

    def __init__(self, device: torch.device):
        self.device = device
        self._mps_peak = 0

    def reset(self) -> None:
        if self.device.type == "cuda":
            torch.cuda.reset_peak_memory_stats(self.device)
        self._mps_peak = 0

    def sample(self) -> None:
        if self.device.type == "mps":
            self._mps_peak = max(self._mps_peak, torch.mps.driver_allocated_memory())

    def peak_mb(self) -> float:
        if self.device.type == "cuda":
            return torch.cuda.max_memory_allocated(self.device) / 2**20
        if self.device.type == "mps":
            return self._mps_peak / 2**20
        try:
            import resource  # not available on Windows
        except ImportError:
            return float("nan")
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return rss / 2**20 if sys.platform == "darwin" else rss / 2**10


class StageTimer:
    """Accumulates wall-clock time per named stage, synchronising the device."""

    def __init__(self, device: torch.device, memory: PeakMemory = None):
        self.device = device
        self.memory = memory
        self.records = defaultdict(list)

    @contextlib.contextmanager
    def __call__(self, stage: str):
        synchronize(self.device)
        t0 = time.perf_counter()
        yield
        synchronize(self.device)
        self.records[stage].append(time.perf_counter() - t0)
        if self.memory is not None:
            self.memory.sample()

    def add(self, stage: str, seconds: float) -> None:
        """Records a duration measured earlier (e.g. replayed for a cached feature)."""
        self.records[stage].append(seconds)

    def merge_last(self, stage: str, n: int) -> None:
        """Replaces the last n records of a stage by their sum (one record per image)."""
        if n > 1:
            records = self.records[stage]
            records[-n:] = [sum(records[-n:])]

    def last(self, stage: str) -> float:
        return self.records[stage][-1]

    def reset(self) -> None:
        self.records.clear()

    def summary_ms(self) -> dict:
        return {f"{k}_ms": 1000 * float(np.mean(v)) for k, v in self.records.items() if v}
