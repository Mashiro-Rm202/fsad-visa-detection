#!/usr/bin/env bash
# Reproduce AnomalyDINO with the OFFICIAL code (required by the project brief) and
# compare its numbers with our re-implementation in fsad/methods/anomalydino.py.
#   bash scripts/run_official_anomalydino.sh data/visa
set -euo pipefail
cd "$(dirname "$0")/.."
DATA_ROOT=$(cd "${1:-data/visa}" && pwd)
if [ "$#" -gt 0 ]; then shift; fi
mkdir -p third_party
PIN=b9d1c2648e3a5247437d4d953d907a8f3d994457
if [ ! -d third_party/AnomalyDINO ]; then
  git clone https://github.com/dammsi/AnomalyDINO.git third_party/AnomalyDINO
  git -C third_party/AnomalyDINO checkout "$PIN"
  printf '%s\n' "$PIN" > third_party/AnomalyDINO/SOURCE_COMMIT
fi
test "$(cat third_party/AnomalyDINO/SOURCE_COMMIT)" = "$PIN"
# Wrapper calls upstream src.detection.run_anomaly_detection unchanged, while
# excluding fixed calibration images and sharing evaluation/reference manifests.
python scripts/run.py --dataset visa --method official_anomalydino \
    --data-root "$DATA_ROOT" --shots 1 2 4 8 --seeds 0 1 2 --save-maps "$@"
