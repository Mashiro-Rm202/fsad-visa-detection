#!/usr/bin/env bash
# Round 2: follow-ups of the weak points found in round 1 (plan: docs/round2_plan.md).
# Settings are fixed in advance; nothing here is tuned on test labels.
#
#   bash scripts/run_round2.sh DATA_ROOT ROUND1_RESULTS LOCAL_DINOV2_HUB [OUT]
#   e.g. bash scripts/run_round2.sh ~/fsad_resources/data/visa results_supplement \
#            ~/.cache/torch/hub/facebookresearch_dinov2_main results_round2
#
# ROUND1_RESULTS is the output of scripts/run_supplement.sh (with maps.npz); it is read,
# and only calibration_scores.json files are added to it (metrics.json is not modified).
set -euo pipefail
cd "$(dirname "$0")/.."
data_root=${1:?Usage: run_round2.sh DATA_ROOT ROUND1_RESULTS LOCAL_DINOV2_HUB [OUT]}
round1=${2:?}
hub=${3:?}
out=${4:-results_round2}
py=${PYTHON:-python}
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-4} MKL_NUM_THREADS=${MKL_NUM_THREADS:-4}
common=(--data-root "$data_root" --refs-from splits/visa --shots 1 2 4 8 --seeds 0 1 2)
A=('resolutions=[448,672]' "hub_repo=$hub")

echo "== R0 (CPU, minutes): image-score aggregation from the saved round-1 maps =="
$py scripts/score_aggregation.py --results "$round1/visa" \
    --methods anomalydino anomalydino_A_res448_672 --out "$out/score_aggregation"
$py scripts/paired_bootstrap.py --predictions "$out/score_aggregation_predictions.csv.gz" \
    --pair anomalydino_A_res448_672__map_max:anomalydino_A_res448_672__current \
    --pair anomalydino__map_max:anomalydino__current \
    --pair anomalydino_A_res448_672__map_top01:anomalydino_A_res448_672__current \
    --out "$out/score_aggregation_bootstrap"

echo "== R1 (GPU, short): calibration gap — score training normals only, existing runs =="
for spec in "anomalydino|" "anomalydino_A_res448_672|A_res448_672"; do
  tag=${spec#*|}
  opts=("hub_repo=$hub"); [[ -n "$tag" ]] && opts=("${A[@]}")
  $py scripts/run.py "${common[@]}" --out "$round1" --method anomalydino --device cuda \
      ${tag:+--tag "$tag"} --calib-only --extra-normals 100 --opt "${opts[@]}"
done
$py scripts/calibration_gap.py --results "$round1/visa" \
    --methods anomalydino anomalydino_A_res448_672 --out "$out/calibration_gap"

echo "== R2 (GPU): exact patch-level max aggregation, 448 and Part 3 =="
$py scripts/run.py "${common[@]}" --out "$out" --method anomalydino --device cuda \
    --tag max448 --opt score_agg=max "hub_repo=$hub"
$py scripts/run.py "${common[@]}" --out "$out" --method anomalydino --device cuda \
    --tag A_max --opt "${A[@]}" score_agg=max

echo "== R3 (GPU): cheaper Part 3 (accuracy side; timing in R5) =="
$py scripts/run.py "${common[@]}" --out "$out" --method anomalydino --device cuda \
    --tag A_norot672 --opt "${A[@]}" extra_res_rotation=false
$py scripts/run.py "${common[@]}" --out "$out" --method anomalydino --device cuda \
    --tag A_half --opt "${A[@]}" half=true
$py scripts/run.py "${common[@]}" --out "$out" --method anomalydino --device cuda \
    --tag A_coreset10 --opt "${A[@]}" coreset=0.1

echo "== R3b (GPU): the other half of direction A — multi-layer features at 448 =="
$py scripts/run.py "${common[@]}" --out "$out" --method anomalydino --device cuda \
    --tag layers8_11 --opt 'layers=[8,11]' "hub_repo=$hub"

echo "== R4 (CPU, long): template baseline with the ECC acceptance check =="
$py scripts/run.py "${common[@]}" --out "$out" --method template_diff --device cpu \
    --tag ecc_check --opt align_check=true
$py scripts/run.py "${common[@]}" --out "$out" --method template_diff --device cpu \
    --tag orb --opt align=orb motion=homography

echo "== R5 (GPU, nothing else running): cache-disabled timing of the cheaper variants =="
$py scripts/benchmark_supplement.py --data-root "$data_root" --results "$out" --hub-repo "$hub" \
    --only anomalydino anomalydino_A_res448_672 anomalydino_A_norot672 anomalydino_A_half \
           anomalydino_A_norot672_half anomalydino_A_coreset10

echo "== R6: paired bootstrap of every round-2 run against its round-1 counterpart =="
$py scripts/paired_bootstrap.py --results "$round1/visa" "$out/visa" --out "$out/round2_bootstrap" \
    --pair anomalydino_A_max:anomalydino_A_res448_672 \
    --pair anomalydino_max448:anomalydino \
    --pair anomalydino_A_norot672:anomalydino_A_res448_672 \
    --pair anomalydino_A_norot672:anomalydino \
    --pair anomalydino_A_half:anomalydino_A_res448_672 \
    --pair anomalydino_A_coreset10:anomalydino_A_res448_672 \
    --pair anomalydino_A_coreset10:anomalydino \
    --pair anomalydino_layers8_11:anomalydino \
    --pair anomalydino_layers8_11:anomalydino_A_res448_672 \
    --pair template_diff_orb:template_diff \
    --pair template_diff_ecc_check:template_diff \
    --pair template_diff_ecc_check:template_diff_noalign_open3
$py scripts/aggregate.py --results "$out" --baseline anomalydino --out "$out/summary_tables"
echo "Round 2 done: $out (see docs/round2_plan.md for what each result decides)"
