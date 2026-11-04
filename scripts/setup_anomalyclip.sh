#!/usr/bin/env bash
# Clone the official AnomalyCLIP repository (code + released prompt checkpoints).
# The CLIP ViT-L/14@336px backbone (~890 MB) is downloaded automatically on first use.
#
# Optional extension of the brief. Zero-shot protocol: VisA is tested with the
# checkpoint trained on MVTec AD (checkpoints/9_12_4_multiscale_visa); state this
# training source in the report. No VisA test label is used.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p third_party
if [ ! -d third_party/AnomalyCLIP ]; then
  git clone --depth 1 https://github.com/zqhang/AnomalyCLIP.git third_party/AnomalyCLIP
fi
echo "Available checkpoints:"
find third_party/AnomalyCLIP/checkpoints -name "*.pth" | sort
cat <<'MSG'

Example (VisA, zero-shot, MVTec-trained prompts picked automatically from --dataset visa):
  python scripts/run.py --data-root data/VisA_pytorch/1cls --method anomalyclip --save-maps
MSG
