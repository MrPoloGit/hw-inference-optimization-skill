# Task prompt: optimize a hardware inference accelerator

Paste into a coding agent with shell access to the machine that has the EDA tools. Fill every `<…>` field. Requires the `hw-inference-optimization` skill (`skills/hw-inference-optimization/`).

---

Use the `hw-inference-optimization` skill. Hill-climb my accelerator and report back.

**Design**: `<repo path / top module or function name>`
**Language/flow**: `<HLS C++ (Vitis HLS x.y) | Verilog | SystemVerilog | VHDL | Chisel (sbt/mill)>`
**Model / workload**: `<network, layer shapes, batch size, quantization>`
**Target device / PDK**: `<e.g. xczu7ev-ffvc1156-2-e | ASAP7 | sky130>`
**Tools available**: `<vivado, yosys, verilator, ghdl, ...>`
**Metrics, in priority order**: `<e.g. 1. latency/frame, 2. Fmax, 3. DSP count, 4. power>`
**Hard constraints**: `<clock period, resource caps, accuracy budget (bit-exact | top-1 ≥ x%), no changes to external interface, ...>`
**Stretch goal**: `<e.g. 2x throughput at same DSPs>`

## How to manage the work

1. Create an experiment directory with `PLAN.md`, `THEORY.md`, `ledger.jsonl`, `configs/`, `best-config.json`. If one exists, read it first and **never rerun something `PLAN.md` already rejected**.
2. Build or locate the golden model and test vectors. Prove the unmodified design passes equivalence (`scripts/equiv.sh`) before changing anything.
3. Measure the baseline at the flow stage I named (synth estimate, post-synth, or post-route). Record tool versions.
4. Compute ceilings with `scripts/roofline.py` (compute roof, memory roof, latency floor, per-layer II). Write them into `THEORY.md`.
5. Loop: one change → equivalence → serialized run via `scripts/sweep.sh ctl cand ctl` with ≥3 seeds → `scripts/ledger.py` → keep/reject with a one-line reason in `PLAN.md`. Follow the lever order in the skill.
6. Stop on the plateau rule (three levers in a row within noise) or when the stretch goal is met.

## Safety rules

- One heavy tool job at a time; use the lock in `sweep.sh`. Run long jobs detached (`setsid nohup …`).
- Do not kill a running synthesis/P&R process; let it finish or abort through the tool.
- Do not modify files outside the design repo and experiment directory. Do not install system packages without asking.
- Keep tool license info, server hostnames, and credentials out of logs and commits (mode-600 file if needed).
- A candidate that fails equivalence or timing is rejected regardless of its other numbers.

## Report format

| Metric | Baseline | Best | Ceiling |
|---|---|---|---|
| Latency / inference (cycles, µs) | | | |
| Throughput | | | |
| Fmax / WNS (post-route) | | | |
| DSP / BRAM / URAM / LUT / FF | | | |
| Power (est./measured) | | | |
| Accuracy vs. golden | | | |

Medians over seeds. Then: what produced the gains, the binding constraint, system state changed, and what was **not** verified.

## Publishing

Only when asked: pin tool/device/constraints/seeds, rebuild from a clean checkout, prove it equals the best ledger entry, run all acceptance gates in `references/publishing.md`, grep for secrets, branch from current main.

## Teardown ("take it down")

Let running jobs finish, remove temp build dirs and background processes you started, confirm no tool processes remain, and list anything left on disk.
