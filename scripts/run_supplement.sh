#!/usr/bin/env bash
# Corrective matrix on the user's aa9b546 implementation. Sequential by default
# to fit the 8 GB GPU. Progress display is deliberately kept outside this repo.
set -euo pipefail
cd "$(dirname "$0")/.."
data_root=${1:?Usage: run_supplement.sh DATA_ROOT [OUTPUT] [LOCAL_DINOV2_HUB] [OFFICIAL_RAW_VIEW]}
output=${2:-results_supplement}
hub_repo=${3:-facebookresearch/dinov2}
official_raw=${4:-}
python_bin=${PYTHON:-python}
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-4}
export OPENBLAS_NUM_THREADS=${OPENBLAS_NUM_THREADS:-4}
export MKL_NUM_THREADS=${MKL_NUM_THREADS:-4}
export PYTHONDONTWRITEBYTECODE=1

"$python_bin" scripts/make_splits.py --data-root "$data_root" --out splits/visa
common=(--data-root "$data_root" --out "$output" --refs-from splits/visa
        --shots 1 2 4 8 --seeds 0 1 2 --save-maps --save-panels 1)
"$python_bin" scripts/run.py "${common[@]}" --method anomalydino --device cuda \
    --opt "hub_repo=$hub_repo"
"$python_bin" scripts/run.py "${common[@]}" --method anomalydino --device cuda \
    --tag A_res448_672 --opt 'resolutions=[448,672]' "hub_repo=$hub_repo"
"$python_bin" scripts/run.py "${common[@]}" --method anomalydino --device cuda \
    --tag A_res672 --opt resolution=672 "hub_repo=$hub_repo"
"$python_bin" scripts/run.py "${common[@]}" --method anomalydino --device cuda \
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
