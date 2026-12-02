#!/usr/bin/env bash
# Round 3: the optional scope kept by the team (plan and decision rules: docs/round3_plan.md)
#   E  direction E completed: equal-budget random control and budget curve of the coreset
#   T  twelve VisA categories: Part 1/2/3 on the six categories not used so far
#   R  robustness: fixed test-image perturbations, clean references and threshold
# Settings are fixed in advance; nothing here is tuned on test labels.
#
# Machine-specific values come from configs/local.env (see configs/local.env.example);
# read docs/RUNBOOK_zh.md first. Every step skips runs that already exist.
#
#   bash scripts/run_round3.sh                    # everything, in this order:
#        C0 E1 E2 T0 T1 T1t R0 R1 R1t E5 S P
#   bash scripts/run_round3.sh C0 E1              # only some steps
#   bash scripts/run_round3.sh T1t R1t            # the CPU-only template runs (can run beside GPU steps)
#   FSAD_ROUND3_RESULTS=results/round3_smoke FSAD_SHOTS=1 FSAD_SEEDS=0 FSAD_CATEGORIES=candle \
#   FSAD_EXTRA_CATEGORIES=pcb1 FSAD_PERTURB="blur rotate" \
#   FSAD_EXTRA_SPLITS=results/round3_smoke/splits_extra bash scripts/run_round3.sh E1 T0 T1 R1 S   # smoke test
#
# Steps
#   C0  (GPU+CPU, ~30 min) current code reproduces published round-1 scores on candle, seed 0
#       (448, A with coreset=1.0 = "100 % passes through", template). Stops the script on a
#       difference unless FSAD_CHECK_WARN_ONLY=1 (expected only on another machine).
#   E1  (GPU) A + random 10 % bank (the equal-budget control of A + k-centre 10 %, round 2)
#   E2  (GPU) budget curve: k-centre and random at 50 % and 25 %
#   T0  (CPU, seconds) reference / calibration lists of the six other categories -> splits/visa_extra
#   T1  (GPU) AnomalyDINO 448 and A on the six other categories;  T1t (CPU) template on them
#   R0  (CPU, minutes) strength of each perturbation on normal development images (descriptive)
#   R1  (GPU) 448 and A on perturbed test images;  R1t (CPU) template on them
#   E5  (GPU, nothing else running) cache-disabled timing of the coreset variants
#   S   paired bootstrap and summary tables;  P  package evidence into experiments/
set -euo pipefail
source "$(dirname "$0")/common.sh"

: "${FSAD_DATA_ROOT:?Set FSAD_DATA_ROOT (configs/local.env) to the VisA 1cls folder}"
OUT=${FSAD_ROUND3_RESULTS:-$RESULTS/round3}
R1_REC=experiments/visa6_userplan_2026-11-04
R2_REC=experiments/visa6_round2_2026-11-06
PUBLISHED=("$R1_REC/predictions.csv.gz" "$R2_REC/predictions.csv.gz")
STEPS=${*:-C0 E1 E2 T0 T1 T1t R0 R1 R1t E5 S P}
want() { [[ " $STEPS " == *" $1 "* ]]; }

read -r -a SHOTS <<< "${FSAD_SHOTS:-1 2 4 8}"
read -r -a SEEDS <<< "${FSAD_SEEDS:-0 1 2}"
read -r -a CATS <<< "${FSAD_CATEGORIES:-course_subset}"
read -r -a EXTRA <<< "${FSAD_EXTRA_CATEGORIES:-visa_extra}"
read -r -a PERTS <<< "${FSAD_PERTURB:-brightness blur noise jpeg rotate}"
CHECK_CAT=${FSAD_CHECK_CATEGORY:-candle}
SPLITS=${FSAD_SPLITS:-splits/visa}
EXTRA_SPLITS=${FSAD_EXTRA_SPLITS:-splits/visa_extra}
grid=(--shots "${SHOTS[@]}" --seeds "${SEEDS[@]}")
course=(--data-root "$FSAD_DATA_ROOT" --refs-from "$SPLITS" "${grid[@]}" --categories "${CATS[@]}" --out "$OUT")
extra=(--data-root "$FSAD_DATA_ROOT" --refs-from "$EXTRA_SPLITS" "${grid[@]}" --categories "${EXTRA[@]}" --out "$OUT")
dino=(--method anomalydino --device "$DEVICE")
td=(--method template_diff --device cpu)
A=('resolutions=[448,672]' "hub_repo=$HUB")
echo "[round3] data=$FSAD_DATA_ROOT device=$DEVICE threads=${FSAD_THREADS:-default} out=$OUT steps: $STEPS"
mkdir -p "$OUT/summary"

if want C0; then
  echo "== C0: the current code reproduces the published round-1 scores ($CHECK_CAT, seed 0) =="
  chk=(--data-root "$FSAD_DATA_ROOT" --refs-from "$SPLITS" --shots 1 2 4 8 --seeds 0 --categories "$CHECK_CAT" --out "$OUT")
  $PY scripts/run.py "${chk[@]}" "${dino[@]}" --tag check448 --opt "hub_repo=$HUB"
  $PY scripts/run.py "${chk[@]}" "${dino[@]}" --tag checkA_coreset100 --opt "${A[@]}" coreset=1.0
  $PY scripts/run.py "${chk[@]}" "${td[@]}" --tag checkTD
  warn=(); [[ "${FSAD_CHECK_WARN_ONLY:-0}" == 1 ]] && warn=(--warn-only)
  $PY scripts/check_consistency.py --results "$OUT/visa" --out "$OUT/summary/consistency_check" "${warn[@]}" \
      --pair anomalydino_check448=anomalydino \
      --pair anomalydino_checkA_coreset100=anomalydino_A_res448_672 \
      --pair template_diff_checkTD=template_diff
fi

if want E1; then
  echo "== E1 (GPU): A + random 10 % bank, the equal-budget control of the k-centre coreset =="
  $PY scripts/run.py "${course[@]}" "${dino[@]}" --tag A_random10 --opt "${A[@]}" coreset=0.1 coreset_method=random
fi

if want E2; then
  echo "== E2 (GPU): coreset budget curve, k-centre and random at 50 % and 25 % =="
  for b in 50 25; do
    f=$(awk "BEGIN{print $b/100}")
    $PY scripts/run.py "${course[@]}" "${dino[@]}" --tag "A_coreset$b" --opt "${A[@]}" "coreset=$f"
    $PY scripts/run.py "${course[@]}" "${dino[@]}" --tag "A_random$b" --opt "${A[@]}" "coreset=$f" coreset_method=random
  done
fi

if want T0; then
  echo "== T0: reference / calibration lists of the six other categories (official rule) =="
  if [[ -d "$EXTRA_SPLITS" ]]; then
    $PY scripts/make_splits.py --data-root "$FSAD_DATA_ROOT" --categories "${EXTRA[@]}" --out "$OUT/splits_check"
    diff -r "$EXTRA_SPLITS" "$OUT/splits_check" && echo "$EXTRA_SPLITS matches the data"
  else
    $PY scripts/make_splits.py --data-root "$FSAD_DATA_ROOT" --categories "${EXTRA[@]}" --out "$EXTRA_SPLITS"
    echo "Commit $EXTRA_SPLITS with the results (P)."
  fi
fi

if want T1; then
  echo "== T1 (GPU): Part 2 (AnomalyDINO 448) and Part 3 (A) on the six other categories =="
  $PY scripts/run.py "${extra[@]}" "${dino[@]}" --opt "hub_repo=$HUB"
  $PY scripts/run.py "${extra[@]}" "${dino[@]}" --tag A_res448_672 --opt "${A[@]}"
fi
if want T1t; then
  echo "== T1t (CPU): Part 1 (template, ECC) on the six other categories =="
  $PY scripts/run.py "${extra[@]}" "${td[@]}"
fi

if want R0; then
  echo "== R0 (CPU): strength of the fixed perturbations on development normals (descriptive) =="
  $PY scripts/robustness_devcheck.py --data-root "$FSAD_DATA_ROOT" --categories "${CATS[@]}" \
      --out "$OUT/summary/robustness_devcheck"
fi

if want R1; then
  echo "== R1 (GPU): 448 and A on perturbed test images (${PERTS[*]}) =="
  for p in "${PERTS[@]}"; do
    $PY scripts/run.py "${course[@]}" "${dino[@]}" --tag "rob_$p" --perturb "$p" --opt "hub_repo=$HUB"
    $PY scripts/run.py "${course[@]}" "${dino[@]}" --tag "A_rob_$p" --perturb "$p" --opt "${A[@]}"
  done
fi
if want R1t; then
  echo "== R1t (CPU): template on perturbed test images (${PERTS[*]}) =="
  for p in "${PERTS[@]}"; do
    $PY scripts/run.py "${course[@]}" "${td[@]}" --tag "rob_$p" --perturb "$p"
  done
fi

if want E5; then
  echo "== E5 (GPU, nothing else running): cache-disabled timing of the coreset variants =="
  $PY scripts/benchmark_supplement.py --data-root "$FSAD_DATA_ROOT" --results "$OUT" \
      --hub-repo "$HUB" --device "$DEVICE" \
      --only anomalydino_A_res448_672 anomalydino_A_coreset10 anomalydino_A_coreset25 anomalydino_A_coreset50 \
             anomalydino_A_random10 anomalydino_A_random25 anomalydino_A_random50
fi

if want S; then
  echo "== S: paired bootstrap and summary tables =="
  boot=($PY scripts/paired_bootstrap.py --predictions "${PUBLISHED[@]}" --results "$OUT/visa")
  "${boot[@]}" --out "$OUT/summary/round3_bootstrap_E" \
      --pair anomalydino_A_coreset10:anomalydino_A_random10 \
      --pair anomalydino_A_random10:anomalydino_A_res448_672 \
      --pair anomalydino_A_coreset25:anomalydino_A_random25 \
      --pair anomalydino_A_coreset50:anomalydino_A_random50 \
      --pair anomalydino_A_coreset50:anomalydino_A_res448_672 \
      --pair anomalydino_A_coreset25:anomalydino_A_res448_672 \
      --pair anomalydino_A_random50:anomalydino_A_res448_672 \
      --pair anomalydino_A_random25:anomalydino_A_res448_672
  for scope in "${EXTRA[*]}:other6" "visa_all:all12"; do
    read -r -a cats <<< "${scope%%:*}"   # space-separated category list -> array
    "${boot[@]}" --categories "${cats[@]}" --out "$OUT/summary/round3_bootstrap_twelve_${scope##*:}" \
        --pair anomalydino_A_res448_672:anomalydino \
        --pair anomalydino:template_diff \
        --pair anomalydino_A_res448_672:template_diff
  done
  rob=()
  for p in "${PERTS[@]}"; do
    rob+=(--pair "anomalydino_rob_$p:anomalydino" --pair "anomalydino_A_rob_$p:anomalydino_A_res448_672"
          --pair "template_diff_rob_$p:template_diff" --pair "anomalydino_A_rob_$p:anomalydino_rob_$p"
          --did "anomalydino_A_rob_$p:anomalydino_A_res448_672:anomalydino_rob_$p:anomalydino")
  done
  "${boot[@]}" --categories "${CATS[@]}" --out "$OUT/summary/round3_bootstrap_robustness" "${rob[@]}"
  $PY scripts/round3_summary.py --results "$OUT" --out "$OUT/summary"
fi

if want P; then
  echo "== P: package compact evidence into experiments/ (commit it together with $EXTRA_SPLITS) =="
  $PY scripts/package_round2.py --results "$OUT" --title "Round 3" --plan docs/round3_plan.md \
      --dest "${FSAD_PACKAGE_DEST:-experiments/visa6_round3_$(date +%Y-%m-%d)}"
fi
echo "Round 3 done: $OUT (see docs/round3_plan.md for what each result decides)"
