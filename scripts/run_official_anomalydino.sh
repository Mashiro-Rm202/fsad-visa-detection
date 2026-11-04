#!/usr/bin/env bash
# Reproduce AnomalyDINO with the OFFICIAL code (required by the project brief) and
# compare its numbers with our re-implementation in fsad/methods/anomalydino.py.
#   bash scripts/run_official_anomalydino.sh data/mvtec_anomaly_detection
set -euo pipefail
cd "$(dirname "$0")/.."
DATA_ROOT=$(cd "${1:-data/mvtec_anomaly_detection}" && pwd)
mkdir -p third_party
if [ ! -d third_party/AnomalyDINO ]; then
  git clone --depth 1 https://github.com/dammsi/AnomalyDINO.git third_party/AnomalyDINO
fi
cd third_party/AnomalyDINO
# Needs faiss (pip install faiss-cpu, or faiss-gpu on the 4060); see their README.
python run_anomalydino.py --dataset MVTec --shots 1 2 4 8 --num_seeds 3 \
    --preprocess agnostic --data_root "$DATA_ROOT"
