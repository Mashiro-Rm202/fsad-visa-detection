"""report/make_assets.py runs offline from committed files only, reproduces the committed
tables exactly, and draws readable axes (regression tests for two review findings)."""
import importlib.util
import shutil
import subprocess
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]


def load_make_assets():
    spec = importlib.util.spec_from_file_location("make_assets", ROOT / "report/make_assets.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_report_inputs_are_tracked_by_git():
    # A root-level "data/" pattern in .gitignore once hid report/data/ from git, so
    # make_assets.py failed on a clean clone.
    if shutil.which("git") is None or not (ROOT / ".git").exists():
        return
    tracked = subprocess.run(["git", "ls-files", "report/data"], cwd=ROOT, capture_output=True, text=True).stdout
    assert "report/data/bootstrap_672_vs_448.csv" in tracked.split()


def test_make_assets_reproduces_committed_tables(tmp_path, monkeypatch):
    ma = load_make_assets()
    monkeypatch.setattr(ma, "TAB", tmp_path / "tab")
    monkeypatch.setattr(ma, "FIG", tmp_path / "fig")
    figures = {}
    real_close = plt.close

    def keep(fig=None):  # keep the figures open long enough to inspect them
        if fig is not None and hasattr(fig, "axes"):
            figures[len(figures)] = fig
        else:
            real_close(fig)

    monkeypatch.setattr(ma.plt, "close", keep)
    ma.main()

    committed = sorted(p.name for p in (ROOT / "report/tab").glob("*.tex"))
    generated = sorted(p.name for p in (tmp_path / "tab").glob("*.tex"))
    assert generated == committed
    for name in committed:
        generated_text = (tmp_path / "tab" / name).read_text(encoding="utf-8")
        assert generated_text == (ROOT / "report/tab" / name).read_text(encoding="utf-8"), name
    for name in ("fewshot.pdf", "coreset.pdf", "pipeline.pdf", "difficult.png"):
        assert (tmp_path / "fig" / name).stat().st_size > 0, name

    # Every data axis that shows y ticks must also show their numbers (Figure 3 once lost them).
    for fig in figures.values():
        fig.canvas.draw()
        for ax in fig.axes:
            if not ax.axison or not ax.get_yticks().size or not ax.yaxis.get_tick_params()["labelleft"]:
                continue
            labels = [t.get_text() for t in ax.get_yticklabels() if t.get_visible()]
            assert any(labels), f"empty y tick labels on '{ax.get_ylabel()}'"
        real_close(fig)
