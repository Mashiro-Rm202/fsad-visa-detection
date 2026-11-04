# Revised six-category VisA results

All main methods use the same sorted 20 calibration files, official reference selections,
448 px shorter-edge input and 256 x 256 shared metric maps. Normal test images are included.
Means are unweighted over categories, then mean/sample standard deviation over seeds 0/1/2.

Paired image AUROC change: -0.655 percentage points.
Paired pixel AUROC change: -0.090 percentage points.
Mean reference-bank reduction: 62.22%.

Foreground masking can remove legitimate normal details as well as unstable background;
negative deltas are retained. Settings were fixed before these new test results.

See overall.csv, per_category.csv, paired_improvement.csv, efficiency_cold.csv and difficult_examples/cases.csv.
Frozen-feature experiment caches accelerate the matrix. Only efficiency_cold.csv reports full uncached inference.
The optional AE (256px) and CLIP (518px) have different resolutions and are separate extensions.

Visual review: all five difficult-example comparison panels were inspected. Their FN labels are measured; causal explanations in cases.csv are visual hypotheses. Some defects are partly localized despite an image-level FN, so classification and localization errors must be distinguished.
The optional AE's cashew example assigns stronger reconstruction error to textured background than the marked defects. No test-driven parameter changes were made.
The foreground-bank variant uses an upstream-supported option. It reduced bank size, but its aggregate image AUROC is lower; this is a controlled negative result, not an accuracy improvement claim.

Uncached 4-shot benchmark: official DINO 164.27 ms/image; foreground-bank variant 103.09 ms/image (37.2% lower latency). Six categories, ten images/category, feature extraction included, disk decoding excluded.
The real API smoke input (candle anomaly/000.JPG) was classified OK: it is a false negative, retained as evidence. API functionality passing is not an accuracy guarantee.
