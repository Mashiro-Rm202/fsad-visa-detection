# Shared setup of the shell scripts: machine-specific settings, interpreter, threads.
# Usage (from a script in scripts/):  source "$(dirname "$0")/common.sh"
# Settings: environment variables > configs/local.env > defaults below.
REPO_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)

# Expand $NAME and ${NAME} like Python's os.path.expandvars (unknown names stay as written),
# then a leading ~. No eval, so a value in local.env can never run a command.
_fsad_expand() {
  local rest=$1 out="" name
  local re='^([^$]*)[$](\{([A-Za-z_][A-Za-z0-9_]*)\}|([A-Za-z_][A-Za-z0-9_]*))(.*)$'
  while [[ $rest =~ $re ]]; do
    name=${BASH_REMATCH[3]:-${BASH_REMATCH[4]}}
    out+=${BASH_REMATCH[1]}
    if [[ -n "${!name+set}" ]]; then out+=${!name}; else out+="\$${BASH_REMATCH[2]}"; fi
    rest=${BASH_REMATCH[5]}
  done
  out+=$rest
  if [[ $out == "~" || $out == "~/"* ]]; then out=$HOME${out:1}; fi
  printf '%s' "$out"
}

if [[ -f "$REPO_ROOT/configs/local.env" ]]; then
  # same rules as fsad/settings.py; variables already set in the environment win
  while IFS='=' read -r key value || [[ -n "$key" ]]; do
    key=${key%$'\r'}; key=${key#export }; key=${key// /}
    [[ -z "$key" || "$key" == \#* ]] && continue
    if [[ ! $key =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]]; then
      echo "configs/local.env: ignoring invalid name '$key'" >&2
      continue
    fi
    if [[ -z "${!key:-}" ]]; then
      value=${value%$'\r'}; value=${value%% #*}
      value=${value#"${value%%[![:space:]]*}"}; value=${value%"${value##*[![:space:]]}"}  # trim
      value=${value%\"}; value=${value#\"}; value=${value%\'}; value=${value#\'}
      export "$key=$(_fsad_expand "$value")"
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
