// Builds the mid-term progress deck. Run: NODE_PATH=<dir with pptxgenjs>/node_modules node build_deck.js
const pptxgen = require("pptxgenjs");
const path = require("path");
const fs = require("fs");
const M = (f) => path.join(__dirname, "media", f);
const SRC = JSON.parse(fs.readFileSync(path.join(__dirname, "original_notes.json"), "utf8"))
  .map((n) => (n.split("Sources and interpretation:")[1] || "").trim());

const C = { navy: "13233F", ink: "1B2A41", mute: "5F6C7F", line: "D8DEE8", tint: "F2F5F9",
  p1: "B5531C", p1t: "FBEEE4", p2: "1B6CA8", p2t: "E6F0F8", white: "FFFFFF", red: "B3261E", redt: "FBE9E7",
  green: "2E7D32", navy2: "1F3558", ice: "C9D8EE" };
const F = "Calibri";
const W = 13.333, H = 7.5, MX = 0.6;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: F, bodyFontFace: F };
pres.title = "Few-Shot Industrial Visual Anomaly Detection: progress presentation";

const T = (s, text, o) => s.addText(text, Object.assign({ fontFace: F, color: C.ink, margin: 0, isTextBox: true, valign: "top" }, o));
const card = (s, x, y, w, h, fill, o = {}) => s.addShape(pres.shapes.ROUNDED_RECTANGLE,
  Object.assign({ x, y, w, h, fill: { color: fill || C.tint }, line: { color: o.lineColor || fill || C.tint, width: o.lineW || 0.75 }, rectRadius: o.r || 0.08 }, o.extra || {}));
const chip = (s, x, y, w, text, fill, color, fs = 11) => s.addText(text, { x, y, w, h: 0.3, shape: pres.shapes.ROUNDED_RECTANGLE,
  rectRadius: 0.15, fill: { color: fill }, line: { color: fill, width: 0.5 }, color, fontFace: F, fontSize: fs, bold: true, align: "center", valign: "middle", margin: 0 });
const arrow = (s, x, y, w, color) => s.addShape(pres.shapes.LINE, { x, y, w, h: 0, line: { color: color || C.mute, width: 1.75, endArrowType: "triangle" } });

let slideNo = 0;
function content(section, title, sub, notes, src) {
  const s = pres.addSlide();
  slideNo += 1;
  s.background = { color: C.white };
  T(s, section.toUpperCase(), { x: MX, y: 0.38, w: 9, h: 0.25, fontSize: 11, bold: true, color: C.mute, charSpacing: 1.5 });
  T(s, title, { x: MX, y: 0.66, w: 12.1, h: 0.6, fontSize: 30, bold: true, color: C.navy, valign: "middle" });
  if (sub) T(s, sub, { x: MX, y: 1.27, w: 12.1, h: 0.3, fontSize: 14, color: C.mute });
  if (src) T(s, src, { x: MX, y: 7.03, w: 11.4, h: 0.25, fontSize: 10, color: C.mute });
  T(s, String(slideNo), { x: W - MX - 0.5, y: 7.03, w: 0.5, h: 0.25, fontSize: 10, color: C.mute, align: "right" });
  s.addNotes(notes);
  return s;
}
const note = (spoken, i, extra) => spoken.join("\n") + "\n\nSources and interpretation:\n" + SRC[i] + (extra ? "\n" + extra : "");

// ---------------------------------------------------------------- 1 title
{
  const s = pres.addSlide(); slideNo += 1;
  s.background = { color: C.navy };
  T(s, "AIAA 3201 · TERM PROJECT 2 · PROGRESS PRESENTATION", { x: MX, y: 0.55, w: 9, h: 0.3, fontSize: 12, bold: true, color: C.ice, charSpacing: 1.5 });
  T(s, "Few-Shot Industrial Visual\nAnomaly Detection", { x: MX, y: 1.0, w: 7.6, h: 1.5, fontSize: 40, bold: true, color: C.white });
  T(s, "Detect defects using only a few defect-free product images.", { x: MX, y: 2.65, w: 7.4, h: 0.4, fontSize: 18, color: C.ice });

  const rows = [["PART 1", "Template difference", "Closest reference  →  ECC alignment  →  pixel differences", "F2A66E"],
                ["PART 2", "AnomalyDINO", "DINOv2 features  →  normal memory bank  →  patch distances", "7FC1EE"]];
  rows.forEach((r, i) => {
    const y = 3.45 + i * 1.3;
    card(s, MX, y, 7.5, 1.1, C.navy2);
    T(s, r[0], { x: MX + 0.3, y: y + 0.17, w: 1.2, h: 0.25, fontSize: 11, bold: true, color: r[3], charSpacing: 1.5 });
    T(s, r[1], { x: MX + 0.3, y: y + 0.42, w: 2.6, h: 0.45, fontSize: 19, bold: true, color: C.white });
    T(s, r[2], { x: MX + 2.95, y: y + 0.12, w: 4.4, h: 0.86, fontSize: 14, color: C.ice, valign: "middle" });
  });
  T(s, "Six VisA categories: candle, capsules, cashew, chewinggum, fryum, pipe_fryum  ·  1, 2, 4 or 8 normal references",
    { x: MX, y: 6.25, w: 7.6, h: 0.3, fontSize: 12, color: C.ice });
  T(s, "Zhixuan Xu  ·  Zichun Zhou", { x: MX, y: 6.75, w: 7.6, h: 0.3, fontSize: 14, bold: true, color: C.white });

  // right: the two outputs, shown on a real example
  const x0 = 8.75, w = 3.95, ih = 1.95, iw = ih * 504 / 448;
  card(s, x0, 0.95, w, 5.95, C.navy2);
  [["s6_2.png", "Image score", "How suspicious is the product?"], ["s6_4.png", "Pixel heatmap", "Where is the suspicious region?"]].forEach((r, i) => {
    const y = 1.2 + i * 2.85;
    s.addImage({ path: M(r[0]), x: x0 + (w - iw) / 2, y, w: iw, h: ih });
    T(s, r[1], { x: x0 + 0.2, y: y + ih + 0.1, w: w - 0.4, h: 0.3, fontSize: 15, bold: true, color: C.white, align: "center" });
    T(s, r[2], { x: x0 + 0.2, y: y + ih + 0.4, w: w - 0.4, h: 0.28, fontSize: 12, color: C.ice, align: "center" });
  });
  s.addNotes(note([
    "Our project detects industrial defects using only a few normal reference images.",
    "We compare template differences with AnomalyDINO, which uses pretrained patch features.",
    "Both methods produce an image anomaly score and a heatmap showing suspicious regions."], 0,
    "Example images on the right: pipe_fryum test image and its AnomalyDINO heatmap from slide 6."));
}

// ---------------------------------------------------------------- 2 / 5 method summary
function methodSummary(focus, spoken, idx) {
  const s = content("2 · Baseline implementation", "Method Summary",
    focus === 1 ? "Part 1 settings · fixed before any test-label evaluation" : "Part 2 settings · official code and our re-implementation",
    note(spoken, idx), "Sources: README Method summary; official AnomalyDINO src/{utils,backbones,detection,post_eval}.py (b9d1c26)");
  const cols = [
    { part: 1, tag: "PART 1", name: "Template difference", rows: [
      ["Input", "448 px short edge"],
      ["Reference", "Closest by 32×32 grey thumbnail (L2), then ECC affine alignment"],
      ["Difference", "0.5 · mean|ΔRGB| + 0.5 · (1 − SSIM), opening and Gaussian smoothing"],
      ["Image score", "Mean of the top 1% of pixels"]] },
    { part: 2, tag: "PART 2", name: "Official AnomalyDINO", rows: [
      ["Code", "Commit b9d1c26 + course-protocol patch; our run uses CPU FAISS"],
      ["Features", "Frozen DINOv2 ViT-S/14, 448 px, 8 rotations per reference"],
      ["Matching", "PCA mask on the test image, 1-NN cosine distance"],
      ["Image score", "Mean of the top 1% of patches; map upsampled, Gaussian σ = 4"]] },
    { part: 2, tag: "PART 2", name: "Our re-implementation", rows: [
      ["Settings", "Same as the official code"],
      ["Search", "Chunked exact cosine search in PyTorch (CPU or CUDA)"],
      ["Why", "One pipeline for all methods, fewer dependencies, easier to extend"],
      ["Check", "Image AUROC identical in 72 of 72 configurations"]] }];
  const cw = 3.9, gap = 0.215, y = 1.8, h = 4.2;
  cols.forEach((c, i) => {
    const on = c.part === focus, x = MX + i * (cw + gap);
    const acc = c.part === 1 ? C.p1 : C.p2, tint = c.part === 1 ? C.p1t : C.p2t;
    card(s, x, y, cw, h, on ? tint : C.tint, { lineColor: on ? acc : C.tint, lineW: on ? 1.5 : 0.75 });
    chip(s, x + 0.25, y + 0.25, 0.85, c.tag, on ? acc : C.mute, C.white, 10);
    T(s, c.name, { x: x + 0.25, y: y + 0.65, w: cw - 0.5, h: 0.4, fontSize: 20, bold: true, color: on ? C.navy : C.mute });
    c.rows.forEach((r, j) => {
      const yy = y + 1.25 + j * 0.72;
      T(s, r[0].toUpperCase(), { x: x + 0.25, y: yy, w: cw - 0.5, h: 0.2, fontSize: 10, bold: true, color: on ? acc : C.mute, charSpacing: 1 });
      T(s, r[1], { x: x + 0.25, y: yy + 0.2, w: cw - 0.45, h: 0.48, fontSize: 13, color: on ? C.ink : C.mute });
    });
  });
  card(s, MX, 6.2, W - 2 * MX, 0.62, C.navy);
  T(s, [{ text: "Shared protocol   ", options: { bold: true, color: C.white } },
        { text: "20 calibration normals per category, never used as references  ·  threshold = 95th percentile of their scores  ·  identical reference lists  ·  one evaluation code", options: { color: C.ice } }],
    { x: MX + 0.25, y: 6.2, w: W - 2 * MX - 0.5, h: 0.62, fontSize: 13, valign: "middle" });
  return s;
}
methodSummary(1, ["The first row summarizes our template baseline.",
  "Twenty normal images per category are reserved for calibration and excluded from references."], 1);

// ---------------------------------------------------------------- 3 part 1 pipeline
{
  const s = content("2 · Baseline implementation", "Part 1: Processing Pipeline",
    "Actual local output · pipe_fryum test/bad/027.JPG · 4-shot, seed 0",
    note(["A grayscale thumbnail selects the closest reference, then ECC aligns it to the test image.",
      "We initially combined RGB and SSIM differences equally to capture appearance and structure without tuning on defect labels.",
      "We clean and smooth the difference map.",
      "The highest one percent of pixel scores are averaged, and normal calibration scores set the decision threshold."], 2),
    "Source: fsad/methods/template_diff.py · assets/pipeline/provenance.json · both difference maps share one colour scale");
  const r = 504 / 448;
  // row A: retrieval
  card(s, MX, 1.75, W - 2 * MX, 1.95, C.tint);
  chip(s, MX + 0.25, 1.9, 1.55, "1  RETRIEVE", C.p1, C.white, 10);
  const ah = 1.3, aw = ah * r, ay = 2.28;
  s.addImage({ path: M("s3_1.png"), x: MX + 0.25, y: ay, w: aw, h: ah });
  T(s, "Test image", { x: MX + 0.25 + aw + 0.15, y: ay + 0.1, w: 1.1, h: 0.3, fontSize: 13, bold: true });
  T(s, "32×32 grey thumbnail, L2 distance", { x: MX + 0.25 + aw + 0.15, y: ay + 0.42, w: 1.25, h: 0.8, fontSize: 11, color: C.mute });
  arrow(s, 3.75, ay + ah / 2, 0.55, C.p1);
  const names = ["024.JPG", "025.JPG", "026.JPG", "027.JPG"];
  const rh = 1.02, rw = rh * r, rx0 = 4.55;
  names.forEach((n, i) => {
    const x = rx0 + i * (rw + 0.22);
    if (i === 3) s.addShape(pres.shapes.RECTANGLE, { x: x - 0.05, y: ay - 0.05, w: rw + 0.1, h: rh + 0.1, fill: { color: C.p1 }, line: { color: C.p1, width: 0.5 } });
    s.addImage({ path: M(`s3_${i + 2}.png`), x, y: ay, w: rw, h: rh });
    T(s, n, { x, y: ay + rh + 0.08, w: rw, h: 0.22, fontSize: 10, color: i === 3 ? C.p1 : C.mute, bold: i === 3, align: "center" });
  });
  T(s, "Four normal references", { x: rx0, y: 1.92, w: 3, h: 0.28, fontSize: 13, bold: true });
  T(s, [{ text: "Closest reference: train/good/027.JPG", options: { bold: true, color: C.p1, breakLine: true } },
        { text: "Thumbnails are used for retrieval only. Detection runs at 448 px short edge.", options: { color: C.mute } }],
    { x: 10.05, y: ay + 0.05, w: 2.5, h: 1.3, fontSize: 12 });
  // row B: align, difference, clean
  const bh = 1.75, bw = bh * r, by = 4.3, gapx = (W - 2 * MX - 4 * bw) / 3;
  [["2  SELECTED REFERENCE", "s3_6.png"], ["3  ECC-ALIGNED", "s3_7.png"], ["4  RGB + SSIM DIFFERENCE", "s3_8.png"], ["5  CLEANED + SMOOTHED", "s3_9.png"]].forEach((c, i) => {
    const x = MX + i * (bw + gapx);
    T(s, c[0], { x: x - 0.3, y: by - 0.32, w: bw + 0.6, h: 0.25, fontSize: 11, bold: true, color: C.p1, align: "center", charSpacing: 0.5 });
    s.addImage({ path: M(c[1]), x, y: by, w: bw, h: bh });
    if (i < 3) arrow(s, x + bw + 0.35, by + bh / 2, gapx - 0.7, C.p1);
  });
  card(s, MX, 6.25, W - 2 * MX, 0.6, C.p1t);
  T(s, [{ text: "D = 0.5 · mean|ΔRGB| + 0.5 · (1 − SSIM)", options: { bold: true, color: C.p1 } },
        { text: "      Equal weights are the initial design  ·  top 1% of pixels → image score  ·  normal calibration → OK/NG threshold", options: { color: C.ink } }],
    { x: MX + 0.25, y: 6.25, w: W - 2 * MX - 0.5, h: 0.6, fontSize: 13, valign: "middle" });
}

// ---------------------------------------------------------------- 4 design-choice experiment
{
  const s = content("2 · Baseline implementation", "Part 1: Design-Choice Experiment",
    "Fixed comparison: 6 categories · 4-shot · seed 0 · identical references and test images",
    note(["We checked these choices across six categories, using four-shot, seed zero and identical references.",
      "Thumbnail sizes gave similar image AUROC.",
      "RGB-only improved image AUROC from 61.93 to 63.87 percent, and pixel AUROC from 64.02 to 79.89 percent.",
      "This is a single seed, so its baseline differs from the three-seed mean shown later.",
      "Equal weights were a simple starting point, not an optimized choice.",
      "We keep the previously fixed baseline rather than select a new configuration using these test labels, and report this result as its limitation."], 3,
      "Seed-0 baseline here: 61.93%. The archived first-round run (visa6_userplan_2026-11-04, template_diff, 4-shot, seed 0) gives 61.88%; the 0.05 pp gap comes from the separate rerun. The 3-seed mean on slide 7 is 66.2%. TODO before submission: push experiments/visa6_template_sensitivity_2026-11-13 to the repository."),
    "Source: visa6_template_sensitivity_2026-11-13 · paired exploratory intervals in the hidden appendix");
  const chartOpts = (title) => ({ barDir: "bar", showTitle: true, title, titleFontSize: 13, titleFontFace: "+mn-lt", titleColor: C.ink,
    showLegend: false, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", dataLabelFontSize: 11, dataLabelColor: C.ink, dataLabelFontFace: "+mn-lt",
    valAxisMinVal: 60, valAxisMaxVal: 65, valAxisMajorUnit: 1, valAxisLabelFormatCode: "0", valAxisLabelFontSize: 10, valAxisLabelColor: C.mute, valAxisLabelFontFace: "+mn-lt",
    catAxisLabelFontSize: 11, catAxisLabelColor: C.ink, catAxisLabelFontFace: "+mn-lt", catAxisOrientation: "maxMin", valAxisLabelPos: "high",
    valGridLine: { color: C.line, size: 0.5 }, catGridLine: { style: "none" }, barGapWidthPct: 55 });
  s.addChart(pres.charts.BAR, [{ name: "Image AUROC (%)", labels: ["16 × 16", "32 × 32 (baseline)", "64 × 64"], values: [61.55, 61.93, 61.63] }],
    Object.assign({ x: MX, y: 1.8, w: 4.2, h: 3.6, chartColors: [C.p2, C.p1, C.p2] }, chartOpts("Thumbnail size (weights 0.5 / 0.5)")));
  s.addChart(pres.charts.BAR, [{ name: "Image AUROC (%)", labels: ["1 / 0  (RGB only)", "0.75 / 0.25", "0.5 / 0.5 (baseline)", "0.25 / 0.75", "0 / 1  (SSIM only)"], values: [63.87, 61.95, 61.93, 63.01, 61.76] }],
    Object.assign({ x: 4.95, y: 1.8, w: 4.3, h: 3.6, chartColors: [C.p2, C.p2, C.p1, C.p2, C.p2] }, chartOpts("RGB / SSIM weights (32 × 32 thumbnail)")));
  T(s, "Image AUROC (%), axes start at 60", { x: MX, y: 5.42, w: 8.6, h: 0.25, fontSize: 11, color: C.mute });
  // stat cards
  const x = 9.55, w = W - MX - x;
  card(s, x, 1.8, w, 1.85, C.p2t);
  T(s, "PIXEL AUROC, RGB ONLY", { x: x + 0.25, y: 1.95, w: w - 0.5, h: 0.22, fontSize: 10, bold: true, color: C.p2, charSpacing: 1 });
  T(s, "64.0 → 79.9%", { x: x + 0.25, y: 2.2, w: w - 0.5, h: 0.7, fontSize: 32, bold: true, color: C.navy, valign: "middle" });
  T(s, "Image AUROC 61.93 → 63.87% (+1.94 pp)", { x: x + 0.25, y: 2.98, w: w - 0.5, h: 0.5, fontSize: 12, color: C.ink });
  card(s, x, 3.85, w, 1.8, C.tint);
  T(s, "SINGLE SEED", { x: x + 0.25, y: 4.0, w: w - 0.5, h: 0.22, fontSize: 10, bold: true, color: C.mute, charSpacing: 1 });
  T(s, "Seed 0 only. The baseline’s 3-seed mean is 66.2% (results slide). Intervals are exploratory.", { x: x + 0.25, y: 4.27, w: w - 0.5, h: 1.3, fontSize: 13, color: C.ink });
  card(s, MX, 5.95, W - 2 * MX, 0.85, C.p1t);
  T(s, [{ text: "RGB-only wins in this setting. ", options: { bold: true, color: C.p1 } },
        { text: "Equal weights were a fixed starting point chosen without defect labels. We keep the pre-specified baseline and report this as its limitation, instead of selecting a new configuration on test labels.", options: { color: C.ink } }],
    { x: MX + 0.25, y: 5.95, w: W - 2 * MX - 0.5, h: 0.85, fontSize: 13, valign: "middle" });
}

// ---------------------------------------------------------------- 5
methodSummary(2, ["We ran official AnomalyDINO and reproduced its core pipeline using the official settings shown here.",
  "Our version uses chunked PyTorch search for easier integration and fewer deployment dependencies, while preserving the same nearest-neighbor rule.",
  "The official code uses FAISS, which also supports GPUs.",
  "Image AUROC matches across seventy-two tested configurations under the shared protocol."], 4);

// ---------------------------------------------------------------- 6 part 2 pipeline
{
  const s = content("2 · Baseline implementation", "Part 2: Frozen Features and Patch Distances",
    "Official AnomalyDINO settings · feature matching uses cosine distance",
    note(["Frozen DINOv2 turns reference patches into a normal feature bank.",
      "Each test patch finds its nearest normal patch using cosine distance, rather than RGB and SSIM.",
      "Background masking suppresses irrelevant patches.",
      "The mean of the top one percent of patch distances gives the image score, while upsampling and smoothing produce the heatmap.",
      "Pretraining provides transferable visual patterns and context, so unseen defects can differ from normal references without defect-specific training.",
      "Patch positions preserve localization.",
      "However, a small defect can be diluted within a patch and its context.",
      "Upsampling cannot recover details missing from the features."], 5),
    "Sources: official AnomalyDINO (b9d1c26); fsad/methods/anomalydino.py · actual local grids: assets/pipeline/provenance.json · example grid 32×36");
  const r = 504 / 448, ih = 1.45, iw = ih * r;
  const box = (x, y, w, h, t1, t2, fill, col) => {
    card(s, x, y, w, h, fill);
    T(s, [{ text: t1, options: { bold: true, color: col, fontSize: 14, breakLine: true } }, { text: t2, options: { color: C.ink, fontSize: 11 } }],
      { x: x + 0.12, y, w: w - 0.24, h, align: "center", valign: "middle" });
  };
  // row 1: reference -> backbone -> bank
  const y1 = 1.85, y2 = 3.85;
  T(s, "NORMAL REFERENCE", { x: MX, y: y1 - 0.02, w: 2, h: 0.22, fontSize: 10, bold: true, color: C.p2, charSpacing: 1 });
  s.addImage({ path: M("s6_1.png"), x: MX, y: y1 + 0.25, w: iw, h: ih });
  arrow(s, MX + iw + 0.15, y1 + 0.25 + ih / 2, 0.5, C.p2);
  box(2.75, y1 + 0.45, 1.95, 1.05, "DINOv2 ViT-S/14", "frozen, no weight updates", C.p2t, C.p2);
  arrow(s, 4.8, y1 + 0.25 + ih / 2, 0.4, C.p2);
  box(5.3, y1 + 0.45, 2.75, 1.05, "Normal memory bank", "[ f₁, f₂, …, fₙ ]  ·  8 rotations per reference", C.p2t, C.p2);
  s.addShape(pres.shapes.LINE, { x: 6.675, y: y1 + 1.5, w: 0, h: y2 + 0.45 - (y1 + 1.5), line: { color: C.p2, width: 1.75, endArrowType: "triangle" } });
  // row 2: test image
  T(s, "TEST IMAGE", { x: MX, y: y2 - 0.02, w: 2, h: 0.22, fontSize: 10, bold: true, color: C.p2, charSpacing: 1 });
  s.addImage({ path: M("s6_2.png"), x: MX, y: y2 + 0.25, w: iw, h: ih });
  arrow(s, MX + iw + 0.15, y2 + 0.25 + ih / 2, 0.5, C.p2);
  box(2.75, y2 + 0.45, 1.95, 1.05, "Patch features", "same backbone, PCA foreground mask", C.p2t, C.p2);
  arrow(s, 4.8, y2 + 0.25 + ih / 2, 0.4, C.p2);
  box(5.3, y2 + 0.45, 2.75, 1.05, "Nearest normal patch", "d = min (1 − cos), any reference position", C.p2t, C.p2);
  arrow(s, 8.15, y2 + 0.25 + ih / 2, 0.35, C.p2);
  const gx = 8.6;
  T(s, "PATCH DISTANCES", { x: gx - 0.1, y: y2 - 0.02, w: iw + 0.2, h: 0.22, fontSize: 10, bold: true, color: C.p2, charSpacing: 0.5, align: "center" });
  s.addImage({ path: M("s6_3.png"), x: gx, y: y2 + 0.25, w: iw, h: ih });
  const hx = W - MX - iw;
  T(s, "HEATMAP", { x: hx - 0.1, y: y2 - 0.02, w: iw + 0.2, h: 0.22, fontSize: 10, bold: true, color: C.p2, charSpacing: 0.5, align: "center" });
  s.addImage({ path: M("s6_4.png"), x: hx, y: y2 + 0.25, w: iw, h: ih });
  arrow(s, gx + iw + 0.12, y2 + 0.25 + ih / 2, hx - gx - iw - 0.24, C.p2);
  // score box, top right
  card(s, 8.6, y1 + 0.25, W - MX - 8.6, 1.3, C.tint);
  T(s, [{ text: "Image score", options: { bold: true, color: C.navy, fontSize: 14, breakLine: true } },
        { text: "Mean of the top 1% of patch distances. Map: upsampling + Gaussian σ = 4.", options: { color: C.ink, fontSize: 13 } }],
    { x: 8.85, y: y1 + 0.25, w: W - MX - 9.1, h: 1.3, valign: "middle" });
  // why / limit
  const cw = (W - 2 * MX - 0.3) / 2, cy = 5.85;
  card(s, MX, cy, cw, 0.95, C.p2t);
  T(s, [{ text: "Why it works  ", options: { bold: true, color: C.p2 } }, { text: "Pretrained visual patterns can reveal unseen defects; patch positions retain localization.", options: { color: C.ink } }],
    { x: MX + 0.25, y: cy, w: cw - 0.5, h: 0.95, fontSize: 13, valign: "middle" });
  card(s, MX + cw + 0.3, cy, cw, 0.95, C.redt);
  T(s, [{ text: "Where it is limited  ", options: { bold: true, color: C.red } }, { text: "14×14 px patches can dilute tiny defects; upsampling cannot restore missing detail.", options: { color: C.ink } }],
    { x: MX + cw + 0.55, y: cy, w: cw - 0.5, h: 0.95, fontSize: 13, valign: "middle" });
}

// ---------------------------------------------------------------- 7 results
{
  const s = content("3 · Visualization and preliminary results", "Preliminary Results: Part 1 and Part 2",
    "Unweighted mean across 6 categories · mean ± SD over 3 seeds · shared evaluation",
    note(["Across six categories and three seeds, four-shot image AUROC rises from 66.2 percent for template difference to 96.1 percent for official AnomalyDINO.",
      "Pixel AUROC rises from 63.8 to 98.1 percent.",
      "AUROC measures ranking, not classification accuracy.",
      "At the calibrated threshold, four-shot AnomalyDINO still rejects 14.2 percent of normal images, above the 5 percent target, and misses 11.7 percent of defective ones."], 6,
      "Decision rates: same overall.csv, columns test_fpr / test_fnr, 4-shot. Template: FPR 11.7 ± 4.6, FNR 74.6 ± 2.7. AnomalyDINO (our re-implementation, image AUROC identical to the official run; the imported official run has no thresholded decisions): FPR 14.2 ± 3.8, FNR 11.7 ± 2.0. Nominal FPR is 5% (95th percentile of 20 calibration scores)."),
    "Source: visa6_userplan_2026-11-04/summary/overall.csv · pixel evaluation: 256×256 maps, including normal images");
  const tw = 7.55;
  const hdr = (t, hi) => ({ text: t, options: { bold: true, color: C.white, fill: { color: hi ? C.p1 : C.navy }, align: t === "Method" ? "left" : "center" } });
  const mk = (rows) => [["Method", "1-shot", "2-shot", "4-shot", "8-shot"].map((t) => hdr(t, t === "4-shot"))].concat(
    rows.map((r, ri) => r.map((t, i) => ({ text: t, options: { bold: i === 0 || i === 3, color: i === 0 ? (ri === 0 ? C.p1 : C.p2) : C.ink, fill: { color: i === 3 ? C.p1t : C.white }, align: i === 0 ? "left" : "center" } }))));
  const tOpts = (y) => ({ x: MX, y, w: tw, colW: [2.75, 1.2, 1.2, 1.2, 1.2], rowH: 0.55, fontFace: F, fontSize: 15, valign: "middle", border: { type: "solid", color: C.line, pt: 0.75 }, margin: 0.08 });
  T(s, "Image AUROC (%)", { x: MX, y: 1.8, w: 4, h: 0.3, fontSize: 15, bold: true, color: C.navy });
  s.addTable(mk([["Part 1 · Template", "58.9 ± 2.6", "63.7 ± 4.6", "66.2 ± 3.9", "65.0 ± 3.1"], ["Part 2 · Official DINO", "94.6 ± 1.0", "95.3 ± 0.6", "96.1 ± 0.5", "96.6 ± 0.7"]]), tOpts(2.15));
  T(s, "Pixel AUROC (%)", { x: MX, y: 4.1, w: 4, h: 0.3, fontSize: 15, bold: true, color: C.navy });
  s.addTable(mk([["Part 1 · Template", "64.4 ± 0.6", "64.1 ± 0.3", "63.8 ± 0.3", "63.5 ± 0.3"], ["Part 2 · Official DINO", "97.8 ± 0.1", "97.9 ± 0.1", "98.1 ± 0.0", "98.2 ± 0.0"]]), tOpts(4.45));
  T(s, "AUROC measures ranking quality, not classification accuracy.", { x: MX, y: 6.3, w: tw, h: 0.3, fontSize: 13, italic: true, color: C.mute });
  // right column
  const x = 8.5, w = W - MX - x;
  card(s, x, 1.8, w, 2.0, C.p2t);
  T(s, "4-SHOT IMAGE AUROC", { x: x + 0.25, y: 1.95, w: w - 0.5, h: 0.22, fontSize: 10, bold: true, color: C.p2, charSpacing: 1 });
  T(s, "+29.9 pp", { x: x + 0.25, y: 2.2, w: w - 0.5, h: 0.85, fontSize: 44, bold: true, color: C.navy, valign: "middle" });
  T(s, "66.2% (template)  →  96.1% (AnomalyDINO)", { x: x + 0.25, y: 3.15, w: w - 0.5, h: 0.4, fontSize: 13, color: C.ink });
  card(s, x, 4.0, w, 2.6, C.tint);
  T(s, "DECISIONS AT THE CALIBRATED THRESHOLD, 4-SHOT", { x: x + 0.25, y: 4.15, w: w - 0.5, h: 0.22, fontSize: 10, bold: true, color: C.mute, charSpacing: 0.5 });
  const cell = (t, o = {}) => ({ text: t, options: Object.assign({ color: C.ink, align: "center", fill: { color: C.tint } }, o) });
  s.addTable([
    [cell("", {}), cell("False alarms", { bold: true, color: C.mute, fontSize: 11 }), cell("Missed defects", { bold: true, color: C.mute, fontSize: 11 })],
    [cell("Template", { align: "left", bold: true, color: C.p1 }), cell("11.7%"), cell("74.6%")],
    [cell("AnomalyDINO", { align: "left", bold: true, color: C.p2 }), cell("14.2%", { bold: true, color: C.red }), cell("11.7%", { bold: true })]],
    { x: x + 0.2, y: 4.5, w: w - 0.4, colW: [1.55, 1.14, 1.14], rowH: 0.42, fontFace: F, fontSize: 15, valign: "middle",
      border: [{ type: "none" }, { type: "none" }, { type: "solid", color: C.line, pt: 0.75 }, { type: "none" }], margin: 0.04 });
  T(s, "Target false-alarm rate: 5%. Strong ranking does not yet give reliable OK/NG decisions.", { x: x + 0.25, y: 5.9, w: w - 0.5, h: 0.6, fontSize: 12, color: C.ink });
}

// ---------------------------------------------------------------- 8 / 9 difficult examples
function example(title, sub, pre, caps, badges, takeaway, spoken, idx) {
  const s = content("3 · Visualization and preliminary results", title, sub, note(spoken, idx),
    "Source: archived difficult_examples.png / .csv · 4-shot, seed 0 · green = ground truth, not prediction · colour ranges differ by method");
  const dim = pre === "s8" ? [420, 375] : [420, 382];
  const heads = ["Input + annotation", "Ground-truth mask", "Template difference", "AnomalyDINO (ours)"];
  const cw = 2.86, gap = (W - 2 * MX - 4 * cw) / 3, y = 1.75, h = 0.5 + 2.4 * dim[1] / dim[0] + 0.08 + 0.4 + 1.5 * 0.83 + 0.15;
    const iw = 2.4, ih = iw * dim[1] / dim[0], zw = 1.5;
  heads.forEach((hd, i) => {
    const x = MX + i * (cw + gap), acc = i === 2 ? C.p1 : i === 3 ? C.p2 : C.navy;
    card(s, x, y, cw, h, C.tint);
    T(s, hd, { x, y: y + 0.12, w: cw, h: 0.3, fontSize: 14, bold: true, color: acc, align: "center" });
    s.addImage({ path: M(`${pre}_${2 * i + 1}.png`), x: x + (cw - iw) / 2, y: y + 0.5, w: iw, h: ih });
    const cy = y + 0.5 + ih + 0.08;
    if (badges[i]) {
      T(s, caps[i], { x: x + 0.18, y: cy, w: 1.2, h: 0.3, fontSize: 12, color: C.ink, valign: "middle" });
      chip(s, x + cw - 0.18 - 1.45, cy, 1.45, badges[i][0], badges[i][1] ? C.red : C.mute, C.white, 10);
    } else T(s, caps[i], { x, y: cy, w: cw, h: 0.3, fontSize: 12, color: C.mute, align: "center", valign: "middle" });
    s.addImage({ path: M(`${pre}_${2 * i + 2}.png`), x: x + 0.18, y: cy + 0.4, w: zw * 0.83, h: zw * 0.83 });
    T(s, "Zoomed region", { x: x + 0.18 + zw * 0.83 + 0.12, y: cy + 0.4, w: 1, h: 0.25, fontSize: 10, color: C.mute });
  });
  card(s, MX, 6.42, W - 2 * MX, 0.5, C.navy);
  T(s, takeaway, { x: MX + 0.25, y: 6.42, w: W - 2 * MX - 0.5, h: 0.5, fontSize: 14, bold: true, color: C.white, valign: "middle" });
}
example("Difficult Example: Missed Defect", "pipe_fryum · defective test image 027.JPG · a local response can remain below the image threshold", "s8",
  ["Full image", "White = annotated defect", "Score 0.3891", "Score 0.1620"], [null, null, ["OK · MISS", true], ["OK · MISS", true]],
  "A corner response is present, but both calibrated image decisions are OK.",
  ["Now consider two difficult cases.", "Green outlines indicate ground truth.",
   "AnomalyDINO responds near this damaged corner, yet its image score stays below the threshold.",
   "This missed decision alone does not establish a resolution failure."], 7);
example("Difficult Example: False Alarm", "candle · normal test image 0400.JPG · the ground-truth mask is empty", "s9",
  ["Full image", "White = annotated defect", "Score 0.3003", "Score 0.2528"], [null, null, ["OK", false], ["NG · FALSE ALARM", true]],
  "A strong AnomalyDINO response on this normal surface triggers an alarm.",
  ["Here, a normal candle triggers an alarm.",
   "These cases motivate better localization and more reliable decisions despite strong aggregate rankings."], 8);

// ---------------------------------------------------------------- 10 future
{
  const s = content("4 · Future improvements", "Future Improvements",
    "Part 3 direction: multi-resolution AnomalyDINO",
    note(["Our Part 3 direction is multi-resolution AnomalyDINO, combining standard-resolution context with finer coverage.",
      "Initial experiments are already in our repository.",
      "The final report will present them together with score aggregation and calibration for missed defects and false alarms, and with latency and memory alongside detection quality."], 9,
      "Wording changed from 'we will' to reflect that Part 3 runs (448 + 672 fusion and controls) are already archived on main; no Part 3 number is shown in this video."),
    "Part 3 experiments are archived under experiments/ in the repository; they are not shown in this progress video");
  T(s, "Combine standard-resolution context with finer coverage of small defects.", { x: MX, y: 1.8, w: 12.1, h: 0.45, fontSize: 20, bold: true, color: C.p2 });
  const rows = [["Small defects can be missed", "Compare 448 px, 672 px and their fusion; inspect small-defect cases."],
    ["Missed decisions and false alarms", "Analyse patch-score aggregation and threshold calibration; check reference coverage and foreground masking."],
    ["More detail costs computation", "Measure latency and peak memory alongside image and pixel metrics; study memory-bank compression."]];
  const lw = 4.3, rx = MX + lw + 0.9, rw = W - MX - rx, rh = 0.95;
  T(s, "OBSERVED LIMITATION", { x: MX, y: 2.55, w: lw, h: 0.22, fontSize: 10, bold: true, color: C.mute, charSpacing: 1 });
  T(s, "ANALYSIS AND VALIDATION", { x: rx, y: 2.55, w: rw, h: 0.22, fontSize: 10, bold: true, color: C.mute, charSpacing: 1 });
  rows.forEach((r, i) => {
    const y = 2.85 + i * (rh + 0.17);
    card(s, MX, y, lw, rh, C.redt);
    s.addText(String(i + 1), { x: MX + 0.2, y: y + (rh - 0.5) / 2, w: 0.5, h: 0.5, shape: pres.shapes.OVAL, fill: { color: C.red }, line: { color: C.red, width: 0.5 },
      color: C.white, fontFace: F, fontSize: 16, bold: true, align: "center", valign: "middle", margin: 0 });
    T(s, r[0], { x: MX + 0.9, y, w: lw - 1.05, h: rh, fontSize: 16, bold: true, color: C.navy, valign: "middle" });
    arrow(s, MX + lw + 0.15, y + rh / 2, 0.6, C.p2);
    card(s, rx, y, rw, rh, C.p2t);
    T(s, r[1], { x: rx + 0.25, y, w: rw - 0.5, h: rh, fontSize: 15, color: C.ink, valign: "middle" });
  });
  card(s, MX, 6.3, W - 2 * MX, 0.55, C.navy);
  T(s, [{ text: "Status  ", options: { bold: true, color: C.white } },
        { text: "Initial Part 3 experiments are already in the repository; the final report evaluates failure cases as well as aggregate metrics.", options: { color: C.ice } }],
    { x: MX + 0.25, y: 6.3, w: W - 2 * MX - 0.5, h: 0.55, fontSize: 13, valign: "middle" });
}

// ---------------------------------------------------------------- 11 hidden appendix
{
  const s = content("Appendix · not narrated", "Appendix: Sensitivity Results", "6 categories · 4-shot · seed 0 · all other settings fixed",
    "Hidden backup slide, not narrated.\n\nSources and interpretation:\n" + SRC[10],
    "Source: visa6_template_sensitivity_2026-11-13/{summary_by_category.csv,paired_bootstrap.csv} · exploratory, unadjusted intervals");
  s.hidden = true;
  const data = [["16 px · 0.5 / 0.5", "61.55", "63.98", "46.21", "−0.38 [−1.44, 0.67]"], ["32 px · 0.5 / 0.5 (baseline)", "61.93", "64.02", "45.95", "0 (reference)"],
    ["64 px · 0.5 / 0.5", "61.63", "63.98", "46.04", "−0.30 [−0.74, 0.16]"], ["32 px · 1 / 0", "63.87", "79.89", "52.26", "+1.94 [0.29, 3.69]"],
    ["32 px · 0.75 / 0.25", "61.95", "67.38", "47.82", "+0.02 [−0.91, 0.94]"], ["32 px · 0.25 / 0.75", "63.01", "62.13", "44.24", "+1.09 [−0.05, 2.31]"],
    ["32 px · 0 / 1", "61.76", "60.46", "42.54", "−0.17 [−3.31, 2.94]"]];
  const head = ["Thumbnail · RGB / SSIM", "Image AUROC (%)", "Pixel AUROC (%)", "AUPRO@0.30 (%)", "Δ image, pp [95% CI]"].map((t, i) => ({ text: t, options: { bold: true, color: C.white, fill: { color: C.navy }, align: i ? "center" : "left" } }));
  const body = data.map((r, ri) => r.map((t, i) => ({ text: t, options: { align: i ? "center" : "left", bold: ri === 1 || i === 0, color: C.ink, fill: { color: ri === 1 ? C.p1t : C.white } } })));
  s.addTable([head].concat(body), { x: MX, y: 1.85, w: W - 2 * MX, colW: [3.6, 2.0, 2.0, 2.0, 2.53], rowH: 0.48, fontFace: F, fontSize: 14, valign: "middle", border: { type: "solid", color: C.line, pt: 0.75 }, margin: 0.08 });
  T(s, "Single-seed exploration. Category-level effects vary; no replacement baseline was selected from test labels.", { x: MX, y: 6.0, w: 12.1, h: 0.4, fontSize: 13, italic: true, color: C.mute });
}

pres.writeFile({ fileName: path.join(__dirname, "..", "Project2_progress_v2.pptx") }).then((f) => console.log("wrote", f));
