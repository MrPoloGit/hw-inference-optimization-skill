#!/usr/bin/env bash
# Serialize heavy EDA runs. Usage: sweep.sh RUNNER NAME [NAME ...]
#   RUNNER is an executable you provide; it's called as: RUNNER configs/NAME.json
#   (it should run the flow, run equivalence, and call ledger.py add ...).
# Example (control, candidate, control): sweep.sh ./run_flow.sh ctl-a cand ctl-b
# Detach for long sweeps: setsid nohup scripts/sweep.sh ./run_flow.sh ctl cand ctl >/dev/null 2>&1 &
set -u
RUNNER="${1:?runner}"; shift
LOCK="${SWEEP_LOCK:-/tmp/hw-hillclimb.lock}"
run_one() {
  for n in "$@"; do
    echo "[$(date +%T)] start $n"
    "$RUNNER" "configs/$n.json" > "runs-$n.log" 2>&1
    echo "[$(date +%T)] done  $n (exit $?)"
  done
  echo SWEEP_DONE
}
if command -v flock >/dev/null; then
  ( flock 9; run_one "$@" ) 9>"$LOCK"
else
  # macOS: no flock; use mkdir lock
  until mkdir "$LOCK.d" 2>/dev/null; do sleep 5; done
  trap 'rmdir "$LOCK.d"' EXIT
  run_one "$@"
fi
