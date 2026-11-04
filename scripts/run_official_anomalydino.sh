#!/usr/bin/env bash
# Required reproduction (brief, Sections 5.2 and 6.1): the OFFICIAL AnomalyDINO code on
# the six VisA categories, dinov2_vits14, resolution 448, agnostic preprocessing,
# 1/2/4/8 shots x seeds 0/1/2, with the first 20 sorted normal training images held
# out for calibration.
#
#   bash scripts/run_official_anomalydino.sh [VISA_1CLS_FOLDER]   (default: FSAD_DATA_ROOT)
#
# The official repository is pinned to commit $COMMIT and patched with
# scripts/patches/anomalydino_visa_course.patch, which
#   * restricts the VisA object list (get_dataset_info and the evaluation) to the six categories,
#   * excludes the first --n_calib sorted train/good files before sampling references,
#   * writes the calibration and reference file names to splits/visa/ (reused by
#     scripts/run.py --refs-from splits/visa for the baseline and the improvement).
# Needs CUDA (the official code calls torch.cuda.synchronize) and faiss
# (pip install faiss-cpu; neighbour search runs on the CPU with --faiss_on_cpu).
# Afterwards, evaluate the saved maps with our metric code:
#   python scripts/import_official_anomalydino.py --data-root data/VisA_pytorch/1cls
set -euo pipefail
source "$(dirname "$0")/common.sh"     # FSAD_DATA_ROOT, PYTHON, FSAD_DEVICE from configs/local.env
DATA_ROOT=$(cd "${1:-${FSAD_DATA_ROOT:?pass the VisA folder or set FSAD_DATA_ROOT}}" && pwd)
GPU_ARGS=()
[[ "$DEVICE" == cuda:* ]] && GPU_ARGS=(--device "$DEVICE")   # official default: cuda:0
N_CALIB=${N_CALIB:-20}
COMMIT=b9d1c2648e3a5247437d4d953d907a8f3d994457
PATCH="$REPO_ROOT/scripts/patches/anomalydino_visa_course.patch"
OFFICIAL=third_party/AnomalyDINO

mkdir -p third_party
if [ ! -d "$OFFICIAL" ]; then
  git clone https://github.com/dammsi/AnomalyDINO.git "$OFFICIAL"
fi
if ! grep -q "n_calib" "$OFFICIAL/run_anomalydino.py"; then
  git -C "$OFFICIAL" fetch -q origin "$COMMIT" 2>/dev/null || true
  git -C "$OFFICIAL" checkout -q "$COMMIT"
  git -C "$OFFICIAL" apply "$PATCH"
  echo "Patched $OFFICIAL at ${COMMIT:0:7}"
fi

cd "$OFFICIAL"
$PY run_anomalydino.py --dataset VisA --data_root "$DATA_ROOT" "${GPU_ARGS[@]}" \
    --model_name dinov2_vits14 --resolution 448 --preprocess agnostic \
    --shots 1 2 4 8 --num_seeds 3 --eval_segm --faiss_on_cpu \
    --n_calib "$N_CALIB" --ref_list_dir "$REPO_ROOT/splits/visa" --tag "calib$N_CALIB"
echo "Official results: $OFFICIAL/results_VisA/dinov2_vits14_448/<k>-shot_preprocess=agnostic_calib$N_CALIB"
echo "Reference lists : splits/visa/"
