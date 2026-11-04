"""The revised split must exactly match upstream sorted seed*k selection."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fsad.data import sample_references


def test_fixed_calibration_and_official_references():
    files = [f"/data/train/good/{i:04d}.JPG" for i in range(100)][::-1]
    for k in (1, 2, 4, 8):
        for seed in (0, 1, 2):
            refs, calibration = sample_references(files, k, seed, 20)
            assert calibration == sorted(files)[:20]
            assert refs == sorted(files)[20:][seed*k:(seed+1)*k]
            assert len(refs) == k and not set(refs) & set(calibration)
    refs, calibration = sample_references(files, -1, 0, 20)
    assert len(refs) == 80 and len(calibration) == 20
    refs, calibration = sample_references(files, 0, 0, 20)
    assert refs == [] and len(calibration) == 20


if __name__ == "__main__":
    test_fixed_calibration_and_official_references()
    print("revised protocol tests passed")
