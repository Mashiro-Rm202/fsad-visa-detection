#!/usr/bin/env bash
# Clone the official AnomalyCLIP repository (code + released prompt checkpoints).
# The CLIP ViT-L/14@336px backbone (~890 MB) is downloaded automatically on first use.
#
# Zero-shot protocol: test MVTec AD with the checkpoint trained on VisA and vice versa.
# Check the folder names under third_party/AnomalyCLIP/checkpoints/ after cloning.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p third_party
if [ ! -d third_party/AnomalyCLIP ]; then
  git clone --depth 1 https://github.com/zqhang/AnomalyCLIP.git third_party/AnomalyCLIP
fi
echo "Available checkpoints:"
find third_party/AnomalyCLIP/checkpoints -name "*.pth" | sort
cat <<'MSG'

Example (MVTec AD, zero-shot, VisA-trained prompts):
  python scripts/run.py --data-root data/mvtec_anomaly_detection --dataset mvtec \
      --categories course_subset --method anomalyclip \
      --opt checkpoint=third_party/AnomalyCLIP/checkpoints/<visa-trained-folder>/epoch_15.pth
MSG
