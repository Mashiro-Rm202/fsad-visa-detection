"""Record the demo video for anomaly_demo.zip by driving the running Gradio app.

Start the app first (python demo/app.py), then:

    python demo/record_demo.py --out demo.mp4 --check     # data root from configs/local.env

For every case the script uploads one VisA test image, selects the Part 3 model,
4 references (seed 0) from the image's category, presses Detect and holds the result
(anomaly score, threshold, OK/NG decision, heatmap, predicted region) on screen. A
caption bar explains each case. The cases are the fixed 4-shot / seed-0 examples of the
report, so the scores shown must equal the archived round-1 scores (`--check`).
While a case is being scored the page stays scrolled to the top, so the recording
shows the new test image and the panels filling in instead of a blank half-screen.

Needs:  pip install playwright && python -m playwright install chromium
        ffmpeg on PATH (or pip install imageio-ffmpeg) to write MP4.
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fsad import settings  # noqa: E402  (reads configs/local.env, like the app)

PART3 = "Part 3: AnomalyDINO + 448/672 fusion"
# category, test file, defect folder kind, caption, archived Part 3 score and threshold
# (experiments/visa6_userplan_2026-11-04, anomalydino_A_res448_672, 4-shot, seed 0)
CASES = [
    ("chewinggum", "035.JPG", "defect",
     "Defective chewing gum: high anomaly score, NG, and the heatmap marks the defect", 0.3069, 0.1480),
    ("candle", "0869.JPG", "good",
     "Normal candle: score below the calibrated threshold, OK", 0.1325, 0.1617),
    ("pipe_fryum", "027.JPG", "defect",
     "Failure case: chipped corner is highlighted, but the image score stays below the threshold (missed)",
     0.1450, 0.1833),
    ("candle", "0400.JPG", "good",
     "Failure case: normal candle with an unusual surface mark is flagged NG (false alarm)", 0.2469, 0.1617),
]


def find_test_image(root, category, filename, kind):
    folders = {"good": ["good"], "defect": ["anomaly", "bad"]}.get(kind, [kind])  # or a folder name
    for folder in folders:
        path = Path(root) / category / "test" / folder / filename
        if path.exists():
            return path
    raise FileNotFoundError(f"{category}/test/{'|'.join(folders)}/{filename} not found under {root}")


def ffmpeg_exe():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit("ffmpeg not found: install it (apt install ffmpeg) or pip install imageio-ffmpeg")


CAPTION_JS = """(text) => {
  let bar = document.getElementById('demo-caption');
  if (!bar) {
    bar = document.createElement('div');
    bar.id = 'demo-caption';
    bar.style.cssText = 'position:fixed;left:0;right:0;bottom:0;z-index:99999;pointer-events:none;padding:14px 24px;' +
      'background:rgba(19,35,63,0.92);color:#fff;font:600 22px/1.35 Arial,sans-serif;';
    document.body.appendChild(bar);
  }
  bar.textContent = text;
}"""


def choose(page, label, option):
    page.get_by_label(label, exact=True).click()
    page.get_by_role("option", name=option, exact=True).click()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default="http://127.0.0.1:7860/")
    ap.add_argument("--data-root", default=settings.DATA_ROOT,
                    help="VisA 1cls folder, the same one the app uses (default: FSAD_DATA_ROOT)")
    ap.add_argument("--out", default="demo.mp4")
    ap.add_argument("--method", default=PART3, help="method label in the app (default: Part 3)")
    ap.add_argument("--hold", type=float, default=6.0, help="seconds each result stays on screen")
    ap.add_argument("--timeout", type=float, default=600, help="seconds to wait for one detection")
    ap.add_argument("--cases", default=None,
                    help="JSON list of [category, file, 'good'|'defect', caption] to replace the default cases")
    ap.add_argument("--check", action="store_true",
                    help="fail if a shown score/threshold differs from the archived value by more than 1e-3")
    ap.add_argument("--chromium", default=None, help="path of a Chromium binary (optional)")
    args = ap.parse_args()
    if not args.data_root:
        sys.exit("No data root: pass --data-root or set FSAD_DATA_ROOT in configs/local.env")
    cases = [tuple(c) + (None, None) for c in json.loads(args.cases)] if args.cases else CASES

    from playwright.sync_api import sync_playwright
    shown, failures = [], []
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium)
        context = browser.new_context(viewport={"width": 1440, "height": 900}, record_video_dir=tmp,
                                      record_video_size={"width": 1440, "height": 900})
        page = context.new_page()
        page.goto(args.url, wait_until="networkidle")
        page.evaluate(CAPTION_JS, "Few-shot anomaly detection demo: 4 normal references per product, "
                                  "threshold from 20 calibration normals")
        page.wait_for_timeout(3000)
        for category, filename, kind, caption, score_ref, thr_ref in cases:
            image = find_test_image(args.data_root, category, filename, kind)
            page.evaluate(CAPTION_JS, f"{category}: {caption}")
            page.locator("input[type=file]").first.set_input_files(str(image))
            choose(page, "Method", args.method)
            choose(page, "Category", category)
            page.wait_for_timeout(800)
            # Show the freshly uploaded test image at the top before triggering Detect.
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(600)
            # Trigger the button click via DOM so Playwright does not scroll the viewport
            # down to the below-the-fold Detect button and flash a blank half-screen.
            page.get_by_role("button", name="Detect").evaluate("el => el.click()")
            page.evaluate("window.scrollTo(0, 0)")
            page.evaluate(CAPTION_JS, f"{category}: {caption} \u2014 scoring the test image with "
                                      "20 calibration normals at 448+672 px \u2026")
            heading = page.locator("h3").filter(has_text="OK (normal)").or_(
                page.locator("h3").filter(has_text="NG (anomalous)"))
            # wait until the result belongs to this image (the summary table changes)
            start = time.time()
            previous = shown[-1]["summary"] if shown else None
            while True:
                page.evaluate("window.scrollTo(0, 0)")
                heading.first.wait_for(timeout=args.timeout * 1000)
                summary = page.locator("table").filter(has_text="anomaly score").first.inner_text()
                if summary != previous or time.time() - start > args.timeout:
                    break
                page.wait_for_timeout(500)
            cells = dict(line.split("\t")[:2] for line in summary.splitlines() if "\t" in line)
            score, thr = float(cells["anomaly score"]), float(cells["image threshold"])
            decision = heading.first.inner_text().split()[0]
            shown.append({"category": category, "image": f"{category}/test/{image.parent.name}/{filename}",
                          "score": score, "threshold": thr, "decision": decision,
                          "archived_score": score_ref, "archived_threshold": thr_ref, "summary": summary})
            print(f"{category}/{filename}: score {score:.4f} thr {thr:.4f} -> {decision}")
            if args.check and score_ref is not None and (abs(score - score_ref) > 1e-3 or abs(thr - thr_ref) > 1e-3):
                failures.append(f"{category}/{filename}: shown {score:.4f}/{thr:.4f}, archived {score_ref}/{thr_ref}")
            page.evaluate(CAPTION_JS, f"{category}: {caption}")
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(int(args.hold * 1000))
        if not args.cases:
            page.evaluate(CAPTION_JS, "Same scores and decisions as the reported 4-shot, seed-0 results")
            page.wait_for_timeout(3000)
        video = Path(page.video.path())
        context.close()
        browser.close()
        out = Path(args.out)
        subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(video), "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], check=True)
    for s in shown:
        s.pop("summary")
    Path(args.out).with_suffix(".json").write_text(json.dumps(shown, indent=2))
    print(f"wrote {args.out} and {Path(args.out).with_suffix('.json')}")
    if failures:
        sys.exit("Scores differ from the archive:\n  " + "\n  ".join(failures))


if __name__ == "__main__":
    main()
