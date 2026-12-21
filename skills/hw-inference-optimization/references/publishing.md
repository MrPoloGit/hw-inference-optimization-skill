# Publishing the winner

## 1. Land the code
Commit the design changes only: sources, constraints, testbenches, scripts, and `best-config.json`. Keep generated outputs (bitstreams, checkpoints, reports >1 MB) out of git; attach as release artifacts if needed. Branch from current main.

## 2. Pin and build cleanly
Record: tool name+version (e.g. Vitis HLS 2024.2), device/PDK, constraint files, strategy/directives, seeds, Chisel/sbt/Scala versions, simulator versions, git commit. Rebuild from a **clean checkout** in a fresh directory with no cached state.

## 3. Run exactly as benchmarked
Use the same script that produced the ledger entry (`best-config.json`). No hand-tuned steps that aren't in the repo.

## 4. Acceptance gates
1. **Lint** clean (verilator `-Wall`, vendor lint, no inferred latches, width warnings reviewed).
2. **Unit simulation** of leaf modules (MAC, adder tree, requantizer, buffers).
3. **Golden equivalence** on the full vector set (bit-exact or within the declared tolerance).
4. **Cosim / gate-level or post-route timing sim** for latency and stall behavior (backpressure, reset, back-to-back frames).
5. **Timing closed post-route**: WNS ≥ 0, TNS = 0, WHS ≥ 0, no unconstrained or failing-CDC paths.
6. **Resources and power** under the stated caps.
7. (Where possible) **On-board** run with real data; record measured throughput and any thermal conditions.

## 5. Prove the build equals the best
Rebuild and compare against the best ledger entry: resources identical (deterministic), Fmax/WNS within seed noise (state the seeds), latency cycles identical.

## 6. Publish
- Grep for secrets and licenses: `grep -rniE "license|key|token|password|hostname" .` and review hits. No vendor encrypted IP or generated licensed netlists in the repo.
- Add/refresh the README table and attach the results card.
- Open a PR (or push the branch) only when asked.

## 7. Results card
| Metric | Baseline | Best | Ceiling |
|---|---|---|---|
| Latency (cycles / µs) | | | |
| Throughput | | | |
| Fmax, WNS | | | |
| DSP / BRAM / URAM / LUT / FF | | | |
| Power (est./meas.) | | | |
| Accuracy vs. golden | | | |

Include: tool/device/seed info, what changed (ordered by contribution), binding constraint, rejected levers, and **not verified** items.
