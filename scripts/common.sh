# Shared setup of the shell scripts: machine-specific settings, interpreter, threads.
# Usage (from a script in scripts/):  source "$(dirname "$0")/common.sh"
# Settings: environment variables > configs/local.env > defaults below.
REPO_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
if [[ -f "$REPO_ROOT/configs/local.env" ]]; then
  # keep variables that are already set in the environment
  while IFS='=' read -r key value; do
    key=${key#export }; key=${key// /}
    [[ -z "$key" || "$key" == \#* ]] && continue
    if [[ -z "${!key:-}" ]]; then
      value=${value%% #*}; value=${value%\"}; value=${value#\"}; value=${value%\'}; value=${value#\'}
      eval "export $key=\"$value\""
    fi
  done < "$REPO_ROOT/configs/local.env"
fi
PY=${PYTHON:-python}
DEVICE=${FSAD_DEVICE:-auto}
RESULTS=${FSAD_RESULTS:-results}
HUB=${FSAD_DINOV2_HUB:-facebookresearch/dinov2}
if [[ -n "${FSAD_THREADS:-}" ]]; then
  export OMP_NUM_THREADS=$FSAD_THREADS MKL_NUM_THREADS=$FSAD_THREADS OPENBLAS_NUM_THREADS=$FSAD_THREADS
fi
export PYTHONDONTWRITEBYTECODE=1
# headless plotting: the default GUI backend crashed scripts/aggregate.py under WSL in round 2
export MPLBACKEND=${MPLBACKEND:-Agg}
cd "$REPO_ROOT"
