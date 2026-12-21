# Methodology

## Which numbers to trust
| Stage | Fast | Accurate | Use for |
|---|---|---|---|
| HLS C-sim | ✔ | functional only | correctness |
| HLS synth report | ✔ | latency/II/resources estimated, Fmax optimistic | directional A/B |
| HLS cosim / RTL sim | slow | cycle-accurate latency | latency truth |
| Post-synthesis | medium | resources accurate, timing approximate | resource A/B |
| Post-route | slow | timing, power estimate | final claims |
| On-board | slowest | real | publishing |
Keep the stage constant within an A/B.

## Noise
- P&R varies by seed/strategy: ±5–10% Fmax. ≥3 seeds, medians, control–candidate–control interleaving. A change is real only if its median beats the control spread.
- Synthesis resource counts are near-deterministic; still run the control twice to confirm.
- Machine load affects runtime, not QoR, but can trigger timeouts.

## Equivalence
- **Bit-exact** when quantization and rounding are specified: compare every output word on a fixed vector set that includes corner cases (zeros, max/min, overflow/saturation, sign boundaries).
- **Tolerance** when numerics change deliberately: report max abs error, mean error, and task metric (top-1) on a held-out set; set the budget in `PLAN.md` before experimenting.
- Test with stalls: random `valid`/`ready` backpressure, back-to-back frames, reset mid-stream.
- Watch for X's and uninitialized memories; run with 4-state simulation at least once.

## Counting
- Latency: cycles from first input valid to last output valid, from cosim/RTL sim, not the HLS estimate. Report first-output latency and frame interval separately.
- Throughput: steady-state frame interval over ≥10 frames.
- Resources: from the utilization report of the same stage; list DSP, BRAM36-equivalents, URAM, LUT, FF; note LUTRAM and carry chains if relevant.
- Power: vendor estimate with a real switching activity file (SAIF/VCD) from simulation, not vectorless defaults. Label it estimated.

## Reading reports
- HLS: look for `II violation`, `loop not pipelined`, `dependence`, port-conflict messages in the schedule viewer; the summary alone hides them.
- Timing: read the worst 10 paths; classify: logic-levels, high fanout, routing, DSP/BRAM unregistered. Fix the class, not the single path.
- Utilization: check what was *inferred* (DSP as LUT mult? BRAM as LUTRAM? ROM as logic?).

## Profiling the design
- Add cycle counters per stage in simulation to find stalls (starved vs. blocked).
- Compare achieved MAC utilization against the roofline: a gap to the compute roof means stalls or underfilled arrays (tile sizes not dividing layer dims).

## Decision record
Every experiment ends in `KEEP` or `REJECT: reason` in `PLAN.md` with the ledger line referenced.
