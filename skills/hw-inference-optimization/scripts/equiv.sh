#!/usr/bin/env bash
# Run an RTL simulation and diff its output against golden vectors.
# Usage: equiv.sh SIM TOP GOLDEN_OUT FILES...
#   SIM: verilator | iverilog | ghdl
#   TOP: testbench top module/entity (must write results to sim_out.txt, one value per line)
#   GOLDEN_OUT: expected output from the software golden model
# Exit 0 = bit-exact match. Prints "equiv=pass" / "equiv=fail" for ledger.py.
# Tolerance-based checks (non-bit-exact): compare in your own script instead.
set -eu
SIM="${1:?sim}"; TOP="${2:?top}"; GOLD="${3:?golden}"; shift 3
W="$(mktemp -d "${TMPDIR:-/tmp}/equiv.XXXXXX")"
case "$SIM" in
  verilator)
    verilator --binary --timing -Wno-fatal --top-module "$TOP" -Mdir "$W/obj" "$@" >"$W/build.log" 2>&1
    (cd "$W" && ./obj/V"$TOP" >"$W/run.log" 2>&1) ;;
  iverilog)
    iverilog -g2012 -s "$TOP" -o "$W/a.out" "$@" >"$W/build.log" 2>&1
    (cd "$W" && vvp a.out >"$W/run.log" 2>&1) ;;
  ghdl)
    ABS=(); for f in "$@"; do ABS+=("$(cd "$(dirname "$f")" && pwd)/$(basename "$f")"); done
    (cd "$W" && ghdl -a --std=08 "${ABS[@]}" && ghdl -e --std=08 "$TOP" && ghdl -r --std=08 "$TOP" >"$W/run.log" 2>&1) ;;
  *) echo "unknown sim $SIM" >&2; exit 2 ;;
esac
if [ -f "$W/sim_out.txt" ] && diff -q "$W/sim_out.txt" "$GOLD" >/dev/null; then
  echo "equiv=pass"; rm -rf "$W"
else
  echo "equiv=fail (artifacts in $W)"; exit 1
fi
