#!/usr/bin/env bash
# Round 2: follow-ups of the weak points found in round 1 (plan: docs/round2_plan.md).
# Settings are fixed in advance; nothing here is tuned on test labels.
#
# Machine-specific values come from configs/local.env (see configs/local.env.example)
# or environment variables; nothing has to be edited in this file:
#   FSAD_DATA_ROOT, FSAD_DINOV2_HUB, FSAD_DEVICE, FSAD_THREADS, PYTHON,
#   FSAD_RESULTS (output root), FSAD_ROUND1_RESULTS (optional, see R0)
#
#   bash scripts/run_round2.sh                 # everything
#   FSAD_SHOTS=1 FSAD_SEEDS=0 FSAD_CATEGORIES=candle bash scripts/run_round2.sh Rbase R3b R6
#                                              # smoke test on a new machine (minutes)
#   bash scripts/run_round2.sh R1 R3 R5        # only some steps (R0 R1 R2 R3 R3b R4 R5 R6 R7)
#   bash scripts/run_round2.sh Rbase R2 R3 R6  # Rbase (optional): re-run the two baselines on
#                                              # this machine, so comparisons stay within one machine
#
# The round-1 results do NOT have to be on this machine: round-1 test scores are read
# from the published experiments/visa6_userplan_2026-11-04/predictions.csv.gz. Only R0
# needs the saved round-1 maps (FSAD_ROUND1_RESULTS, folder written by run_supplement.sh)
# and is skipped without them. Every step skips runs that already exist.
set -euo pipefail
source "$(dirname "$0")/common.sh"

: "${FSAD_DATA_ROOT:?Set FSAD_DATA_ROOT (configs/local.env) to the VisA 1cls folder}"
OUT=${FSAD_ROUND2_RESULTS:-$RESULTS/round2}
PUBLISHED=experiments/visa6_userplan_2026-11-04/predictions.csv.gz
STEPS=${*:-R0 R1 R2 R3 R3b R4 R5 R6 R7}
want() { [[ " $STEPS " == *" $1 "* ]]; }

# FSAD_SHOTS / FSAD_SEEDS / FSAD_CATEGORIES shrink the matrix for a quick smoke test on a new
# machine, e.g.  FSAD_SHOTS=1 FSAD_SEEDS=0 FSAD_CATEGORIES=candle bash scripts/run_round2.sh R3b
read -r -a SHOTS <<< "${FSAD_SHOTS:-1 2 4 8}"
read -r -a SEEDS <<< "${FSAD_SEEDS:-0 1 2}"
read -r -a CATS <<< "${FSAD_CATEGORIES:-course_subset}"
SPLITS=${FSAD_SPLITS:-splits/visa}   # reference / calibration lists (official rule)
common=(--data-root "$FSAD_DATA_ROOT" --refs-from "$SPLITS" --shots "${SHOTS[@]}" --seeds "${SEEDS[@]}"
        --categories "${CATS[@]}")
dino=(--method anomalydino --device "$DEVICE")
A=('resolutions=[448,672]' "hub_repo=$HUB")
echo "[round2] data=$FSAD_DATA_ROOT device=$DEVICE threads=${FSAD_THREADS:-default} out=$OUT steps: $STEPS"
mkdir -p "$OUT"

if want R0; then
  echo "== R0 (CPU, minutes): image-score aggregation from the saved round-1 maps =="
  if [[ -n "${FSAD_ROUND1_RESULTS:-}" && -d "$FSAD_ROUND1_RESULTS/visa" ]]; then
    $PY scripts/score_aggregation.py --results "$FSAD_ROUND1_RESULTS/visa" \
        --methods anomalydino anomalydino_A_res448_672 --out "$OUT/score_aggregation"
    $PY scripts/paired_bootstrap.py --predictions "$OUT/score_aggregation_predictions.csv.gz" \
        --pair anomalydino_A_res448_672__map_max:anomalydino_A_res448_672__current \
        --pair anomalydino__map_max:anomalydino__current \
        --pair anomalydino_A_res448_672__map_top01:anomalydino_A_res448_672__current \
        --out "$OUT/score_aggregation_bootstrap"
  else
    echo "[skip] R0 needs the round-1 maps: set FSAD_ROUND1_RESULTS (R2 tests the same idea exactly)"
  fi
fi

if want Rbase; then
  echo "== Rbase (GPU, optional): baselines on this machine (448 and Part 3) =="
  $PY scripts/run.py "${common[@]}" --out "$OUT" "${dino[@]}" --tag base448 --opt "hub_repo=$HUB"
  $PY scripts/run.py "${common[@]}" --out "$OUT" "${dino[@]}" --tag baseA --opt "${A[@]}"
fi

if want R1; then
  echo "== R1 (GPU, ~20 min): calibration gap — training normals only =="
  if [[ -d "$OUT/visa/anomalydino_base448" && -d "$OUT/visa/anomalydino_baseA" ]]; then
    # same machine: attach calibration scores to the local baseline runs (their scores.csv is used,
    # and the recomputed threshold is checked against the stored one)
    $PY scripts/run.py "${common[@]}" --out "$OUT" "${dino[@]}" --tag base448 \
        --calib-only --extra-normals 100 --opt "hub_repo=$HUB"
    $PY scripts/run.py "${common[@]}" --out "$OUT" "${dino[@]}" --tag baseA \
        --calib-only --extra-normals 100 --opt "${A[@]}"
    $PY scripts/calibration_gap.py --results "$OUT/visa" --categories "${CATS[@]}" \
        --methods anomalydino_base448 anomalydino_baseA --out "$OUT/calibration_gap"
  else
    # round-1 machine (or no Rbase): test scores come from the published round-1 predictions
    $PY scripts/run.py "${common[@]}" --out "$OUT/calib" "${dino[@]}" \
        --calib-only --extra-normals 100 --opt "hub_repo=$HUB"
    $PY scripts/run.py "${common[@]}" --out "$OUT/calib" "${dino[@]}" --tag A_res448_672 \
        --calib-only --extra-normals 100 --opt "${A[@]}"
    $PY scripts/calibration_gap.py --results "$OUT/calib/visa" --predictions "$PUBLISHED" \
        --categories "${CATS[@]}" --methods anomalydino anomalydino_A_res448_672 --out "$OUT/calibration_gap"
  fi
fi

if want R2; then
  echo "== R2 (GPU): exact patch-level max aggregation, 448 and Part 3 =="
  $PY scripts/run.py "${common[@]}" --out "$OUT" "${dino[@]}" --tag max448 --opt score_agg=max "hub_repo=$HUB"
  $PY scripts/run.py "${common[@]}" --out "$OUT" "${dino[@]}" --tag A_max --opt "${A[@]}" score_agg=max
fi

if want R3; then
  echo "== R3 (GPU): cheaper Part 3 (accuracy side; timing in R5) =="
  $PY scripts/run.py "${common[@]}" --out "$OUT" "${dino[@]}" --tag A_norot672 --opt "${A[@]}" extra_res_rotation=false
  $PY scripts/run.py "${common[@]}" --out "$OUT" "${dino[@]}" --tag A_half --opt "${A[@]}" half=true
  $PY scripts/run.py "${common[@]}" --out "$OUT" "${dino[@]}" --tag A_coreset10 --opt "${A[@]}" coreset=0.1
fi

if want R3b; then
  echo "== R3b (GPU): the other half of direction A — multi-layer features at 448 =="
  $PY scripts/run.py "${common[@]}" --out "$OUT" "${dino[@]}" --tag layers8_11 --opt 'layers=[8,11]' "hub_repo=$HUB"
fi

if want R4; then
  echo "== R4 (CPU, long): template baseline — ECC acceptance check and ORB alignment =="
  $PY scripts/run.py "${common[@]}" --out "$OUT" --method template_diff --device cpu \
      --tag ecc_check --opt align_check=true
  $PY scripts/run.py "${common[@]}" --out "$OUT" --method template_diff --device cpu \
      --tag orb --opt align=orb motion=homography
fi

if want R5; then
  echo "== R5 (GPU, nothing else running): cache-disabled timing =="
  # round-1 variants are re-timed here so that every number in the table comes from this machine
  $PY scripts/benchmark_supplement.py --data-root "$FSAD_DATA_ROOT" --results "$OUT" \
      --hub-repo "$HUB" --device "$DEVICE" \
      --only anomalydino anomalydino_A_res448_672 anomalydino_A_norot672 anomalydino_A_half \
             anomalydino_A_norot672_half anomalydino_A_coreset10
fi

if want R6; then
  echo "== R6: paired bootstrap of the round-2 runs against round 1 (published predictions) =="
  $PY scripts/paired_bootstrap.py --predictions "$PUBLISHED" --results "$OUT/visa" \
      --out "$OUT/round2_bootstrap" \
      --pair anomalydino_A_max:anomalydino_A_res448_672 \
      --pair anomalydino_max448:anomalydino \
      --pair anomalydino_A_norot672:anomalydino_A_res448_672 \
      --pair anomalydino_A_norot672:anomalydino \
      --pair anomalydino_A_half:anomalydino_A_res448_672 \
      --pair anomalydino_A_coreset10:anomalydino_A_res448_672 \
      --pair anomalydino_A_coreset10:anomalydino \
      --pair anomalydino_layers8_11:anomalydino \
      --pair anomalydino_layers8_11:anomalydino_A_res448_672 \
      --pair template_diff_ecc_check:template_diff \
      --pair template_diff_ecc_check:template_diff_noalign_open3 \
      --pair template_diff_orb:template_diff \
      --pair anomalydino_base448:anomalydino \
      --pair anomalydino_baseA:anomalydino_A_res448_672 \
      --pair anomalydino_A_max:anomalydino_baseA \
      --pair anomalydino_max448:anomalydino_base448 \
      --pair anomalydino_A_norot672:anomalydino_baseA \
      --pair anomalydino_A_coreset10:anomalydino_baseA \
      --pair anomalydino_A_half:anomalydino_baseA \
      --pair anomalydino_layers8_11:anomalydino_base448
  # pairs whose runs do not exist are skipped; base448/baseA vs. round 1 measure the
  # machine-to-machine difference (expected ~0)
  $PY scripts/aggregate.py --results "$OUT" --baseline anomalydino --out "$OUT/summary_tables"
fi
if want R7; then
  echo "== R7: package compact evidence into experiments/ (commit this folder, not $OUT) =="
  $PY scripts/package_round2.py --results "$OUT" --dest "${FSAD_PACKAGE_DEST:-experiments/visa6_round2_$(date +%Y-%m-%d)}"
fi
echo "Round 2 done: $OUT (see docs/round2_plan.md for what each result decides)"
