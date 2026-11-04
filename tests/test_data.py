"""Checks the calibration / reference protocol of the brief on a temporary folder."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fsad.data import load_references, sample_references, split_calibration, write_split_files  # noqa: E402


def make_category(root: Path, n_train: int = 50):
    good = root / "cat" / "train" / "good"
    good.mkdir(parents=True)
    for i in reversed(range(n_train)):  # creation order must not matter
        (good / f"{i:04d}.JPG").write_bytes(b"")
    (root / "cat" / "test" / "good").mkdir(parents=True)
    return sorted(str(p) for p in good.iterdir())


def test_calibration_and_official_rule():
    with tempfile.TemporaryDirectory() as tmp:
        files = make_category(Path(tmp))
        calib, pool = split_calibration(files)
        assert [Path(p).name for p in calib] == [f"{i:04d}.JPG" for i in range(20)]
        seen = set()
        for seed in (0, 1, 2):
            refs, c = sample_references(files, 8, seed)
            assert c == calib and not set(refs) & set(calib)
            assert refs == pool[seed * 8:(seed + 1) * 8]  # official AnomalyDINO rule
            assert not seen & set(refs)                   # seeds use disjoint references
            seen |= set(refs)
        refs, _ = sample_references(files, -1, 0)
        assert refs == pool


def test_split_files_roundtrip():
    with tempfile.TemporaryDirectory() as tmp:
        files = make_category(Path(tmp))
        write_split_files(Path(tmp) / "splits", tmp, ["cat"], [1, 4], [0, 2])
        refs, calib = load_references(str(Path(tmp) / "splits"), tmp, "cat", 4, 2)
        assert refs == sample_references(files, 4, 2)[0]
        (Path(tmp) / "splits" / "shot1_seed0" / "cat.txt").write_text("0003.JPG\n")  # a calibration file
        try:
            load_references(str(Path(tmp) / "splits"), tmp, "cat", 1, 0)
        except ValueError:
            pass
        else:
            raise AssertionError("overlap with calibration was not detected")


if __name__ == "__main__":
    test_calibration_and_official_rule()
    test_split_files_roundtrip()
    print("data tests passed")
