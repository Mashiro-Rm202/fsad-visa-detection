#!/usr/bin/env bash
# Every round-1 experiment of the project in one go (needs a CUDA GPU for the official
# AnomalyDINO step). Each step skips runs that already exist, so the script can be
# restarted after an interruption. Machine-specific settings: configs/local.env.
# The published round-1 results already exist in experiments/; on a new machine you
# normally only need scripts/run_round2.sh.
#
#   bash scripts/run_all.sh [VISA_1CLS_FOLDER]       # default: FSAD_DATA_ROOT
#   WITH_ANOMALYCLIP=1 bash scripts/run_all.sh
#
# Order: official AnomalyDINO (defines the references) -> reference check ->
# template difference -> our unchanged AnomalyDINO -> Part 3 candidates A and B ->
# optional AnomalyCLIP -> tables -> failure cases / figures / demo outputs.
set -euo pipefail
source "$(dirname "$0")/common.sh"
DATA_ROOT=${1:-${FSAD_DATA_ROOT:?pass the VisA folder or set FSAD_DATA_ROOT}}
REFS=splits/visa
RUN="$PY scripts/run.py --data-root $DATA_ROOT --refs-from $REFS --shots 1 2 4 8 --seeds 0 1 2 --out $RESULTS --device $DEVICE"

echo "== 1. Official AnomalyDINO (required reproduction) =="
bash scripts/run_official_anomalydino.sh "$DATA_ROOT"
$PY scripts/import_official_anomalydino.py --data-root "$DATA_ROOT" --refs-from "$REFS" --save-maps --save-panels 2

echo "== 2. Reference lists: official run vs. our rule (must be identical) =="
$PY scripts/make_splits.py --data-root "$DATA_ROOT" --out splits/visa_rule
diff -r "$REFS" splits/visa_rule && echo "references identical"

echo "== 3. Part 1: template difference (same references) =="
$RUN --method template_diff --save-maps --save-panels 2

echo "== 4. Our AnomalyDINO, unchanged (must match the official numbers) =="
$RUN --method anomalydino --save-maps --save-panels 2

echo "== 5. Part 3 candidates (one switch per run; report ONE direction) =="
# Direction A: multi-scale features
$RUN --method anomalydino --tag A_layers8_11  --save-maps --opt "layers=[8,11]" "hub_repo=$HUB"
$RUN --method anomalydino --tag A_res448_672  --save-maps --opt "resolutions=[448,672]"
# Direction B: background suppression
$RUN --method anomalydino --tag B_nomask      --opt masking=false                 # how much masking matters
$RUN --method anomalydino --tag B_refpca      --save-maps --opt mask_source=reference
$RUN --method anomalydino --tag B_refpca_otsu --opt mask_source=reference mask_threshold=otsu
$RUN --method anomalydino --tag B_maskbank    --opt mask_ref_images=true
$RUN --method anomalydino --tag B_minfg10     --opt mask_min_fg=0.1
$RUN --method anomalydino --tag B_refpca_maskbank --save-maps --opt mask_source=reference mask_ref_images=true

if [ "${WITH_ANOMALYCLIP:-0}" = "1" ]; then
  echo "== Optional: AnomalyCLIP (zero-shot, MVTec-trained prompts) =="
  bash scripts/setup_anomalyclip.sh
  $PY scripts/run.py --data-root "$DATA_ROOT" --out "$RESULTS" --device "$DEVICE" --method anomalyclip --save-maps --save-panels 2
fi

echo "== 6. Tables =="
$PY scripts/aggregate.py --results "$RESULTS"

echo "== 7. Failure cases, qualitative figure, demo outputs =="
# FP / FN need the calibrated OK/NG threshold, which only our runs have (the official code does not
# score the calibration images); our unchanged AnomalyDINO gives the official scores (check step 4).
$PY scripts/failure_cases.py --runs "$RESULTS"/visa/anomalydino/*/shot4_seed0 --top 3 --out failure_analysis/anomalydino
$PY scripts/make_figures.py --results "$RESULTS"/visa --shots 4 --seed 0 \
    --methods template_diff anomalydino_official anomalydino_A_res448_672 anomalydino_B_refpca \
    --out figures/difficult_examples_shot4.png
$PY demo/export_examples.py --results "$RESULTS"/visa --method anomalydino --shots 4 --seed 0 --out anomaly_demo
echo "Done. See results/summary/, failure_analysis/, figures/, anomaly_demo/."
