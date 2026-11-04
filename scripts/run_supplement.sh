#!/usr/bin/env bash
# Round-1 corrective matrix (the published experiments/visa6_userplan_2026-11-04 results).
# Sequential to fit an 8 GB GPU. Machine-specific settings come from configs/local.env
# (FSAD_DATA_ROOT, FSAD_DINOV2_HUB, FSAD_DEVICE, FSAD_THREADS, PYTHON); positional
# arguments, kept for compatibility, override them:
#   bash scripts/run_supplement.sh [DATA_ROOT] [OUTPUT] [LOCAL_DINOV2_HUB] [OFFICIAL_RAW_VIEW]
set -euo pipefail
source "$(dirname "$0")/common.sh"
data_root=${1:-${FSAD_DATA_ROOT:?pass DATA_ROOT or set FSAD_DATA_ROOT}}
output=${2:-results_supplement}
hub_repo=${3:-$HUB}
official_raw=${4:-}
python_bin=$PY

"$python_bin" scripts/make_splits.py --data-root "$data_root" --out splits/visa
common=(--data-root "$data_root" --out "$output" --refs-from splits/visa
        --shots 1 2 4 8 --seeds 0 1 2 --save-maps --save-panels 1)
"$python_bin" scripts/run.py "${common[@]}" --method anomalydino --device "$DEVICE" \
    --opt "hub_repo=$hub_repo"
"$python_bin" scripts/run.py "${common[@]}" --method anomalydino --device "$DEVICE" \
    --tag A_res448_672 --opt 'resolutions=[448,672]' "hub_repo=$hub_repo"
"$python_bin" scripts/run.py "${common[@]}" --method anomalydino --device "$DEVICE" \
    --tag A_res672 --opt resolution=672 "hub_repo=$hub_repo"
"$python_bin" scripts/run.py "${common[@]}" --method anomalydino --device "$DEVICE" \
    --tag B_refpca --opt mask_source=reference "hub_repo=$hub_repo"
"$python_bin" scripts/run.py "${common[@]}" --method template_diff --device cpu
"$python_bin" scripts/run.py "${common[@]}" --method template_diff --device cpu \
    --tag noalign_open3 --opt align=none open_size=3
if [[ -n "$official_raw" ]]; then
    "$python_bin" scripts/import_official_anomalydino.py --data-root "$data_root" \
        --out "$output" --refs-from splits/visa --official-dir "$official_raw" \
        --official-tag reuse --save-maps --save-panels 1
fi
"$python_bin" scripts/aggregate.py --results "$output"
