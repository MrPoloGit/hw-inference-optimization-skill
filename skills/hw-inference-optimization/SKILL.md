---
name: hw-inference-optimization
description: Hill-climb the performance of a hardware neural-network inference accelerator written in HLS (Vitis/Vivado HLS, Catapult, Intel HLS, Bambu), HDL (Verilog, SystemVerilog, VHDL) or Chisel. Compute the roofline/ceiling first, change one thing at a time, A/B against controls, keep a ledger, and qualify the winner (equivalence, timing closure) before publishing. Use for latency, throughput, initiation interval (II), Fmax, DSP/BRAM/LUT usage, quantization, systolic arrays, dataflow, pipelining, unrolling, array partitioning, memory bandwidth, timing closure, power.
---

# Hardware inference optimization (hill-climbing an accelerator)

Applies to FPGA/ASIC inference datapaths (MAC arrays, conv/GEMM engines, attention, LUT activations, softmax, layernorm) written in **HLS C/C++**, **Verilog/SystemVerilog/VHDL**, or **Chisel**.

The loop: measure the baseline → compute the ceiling → change **one** thing → measure against controls → keep or reject with a written reason → repeat until the remaining gap needs out-of-scope work → qualify and publish.

Tools mentioned are examples. Detect what the user has (`vitis_hls`, `vivado`, `yosys`, `nextpnr`, `verilator`, `iverilog`, `ghdl`, `sbt`/`mill`, `quartus`, `dc_shell`) and adapt. Never assume a vendor.

## 0. Before touching anything

1. Write down **targets and constraints** in priority order: latency/frame, throughput (inferences/s, GOPS), Fmax/clock period, resource caps (DSP, BRAM/URAM, LUT, FF), power, accuracy budget (bit-exact vs. tolerance), device/PDK.
2. Inventory: tool versions, target part, clock constraint, language/flow (HLS / RTL / Chisel→Verilog), existing testbench and golden model. Read any prior experiment log first.
3. Create the experiment directory: `PLAN.md` (targets, hypotheses, rejected ideas), `THEORY.md` (ceiling math), `ledger.jsonl` (one line per run), `configs/` (one JSON per candidate), `best-config.json`.
4. Establish the **golden reference** (software model, ideally bit-accurate for the chosen quantization) and a regression vector set. No optimization is accepted without equivalence. See `scripts/equiv.sh`.
5. Get a baseline from the **real flow stage the target is judged on**. C-sim/cosim latency is not post-route Fmax. Pick the stage (synth estimate, post-synth, post-route) and keep it constant for A/B.

## 1. Ceilings first

Compute what the design *could* do before tuning. Use `scripts/roofline.py` and `references/ceilings.md`.

- **Compute roof**: `MACs/cycle × Fmax`. MACs/cycle is bounded by DSPs (× packing, e.g. 2 INT8 MACs per DSP48E2) or LUT-based multipliers.
- **Memory roof**: bytes moved per inference / bandwidth (on-chip BRAM ports, DDR/HBM measured, not datasheet). Count weights, activations, and partial sums that spill.
- **Latency floor**: critical dependency chain + pipeline depth + `ceil(work / parallelism)` per layer.
- **Per-layer II**: achievable II = max(resource II, memory-port II, recurrence II). Name the binding one.
- The gap between measured and ceiling tells you which lever to pull. If you're at 90% of the ceiling, stop tuning and change the architecture or the numerics.

## 2. Ground rules

1. **One change per experiment.** Pragma, parameter, pipeline stage, or quantization, not several.
2. **Tools are noisy.** P&R is seed-dependent (±5–10% Fmax). Use ≥3 seeds (≥5 if cheap), report median and worst; interleave control / candidate / control. HLS estimates are deterministic but optimistic: confirm with post-synth/route.
3. **Fix the environment**: tool version, constraints file, target clock, strategy/directive set, same machine load.
4. **Serialize heavy jobs** (`scripts/sweep.sh` uses a lock). Parallel P&R skews runtimes and can exhaust RAM.
5. **Equivalence gate on every candidate** before its numbers count: bit-exact vs. golden where quantization is fixed; a stated tolerance and test set otherwise (top-1 agreement, max abs error).
6. **Check timing honestly**: WNS/TNS ≥ 0 post-route at the target clock; hold met; no unconstrained paths; CDC reviewed. A "faster" design that fails timing is a rejected design.
7. **Verify outputs, not just reports.** Cosim/RTL sim pass/fail, no X propagation, reset behavior, back-to-back and stalled-stream tests.
8. **Log failures** with the reason (`REJECT: II got worse 1→3 because of BRAM port conflict on `w_buf`).
9. **Don't kill tools mid-run** (corrupt project dbs); let them finish or use the tool's own abort.
10. **Never commit** license keys, server paths with credentials, or vendor-encrypted IP/netlists you can't redistribute.

## 3. The loop and lever order

Cheapest and highest-leverage first. Details per flow in `references/levers.md`.

1. **Numerics**: quantization (INT8/INT4/FP8/block-FP), fixed-point widths sized from measured ranges, saturation vs. wrap, removing needless dividers/FP ops. Biggest lever in resource and Fmax.
2. **Dataflow/architecture**: reuse pattern (weight/output/row stationary), tiling, layer fusion, streaming between layers (no round trips to DRAM), double buffering.
3. **Parallelism**: unroll / PE array size / SIMD lanes balanced to the *memory* roof, not beyond it.
4. **Pipelining**: reach II=1 in inner loops; remove loop-carried dependencies (accumulator reassociation, partial-sum trees); retime critical adders.
5. **Memory**: partition/bank/reshape arrays to meet port demands; BRAM vs. URAM vs. LUTRAM; ROM-initialized weights; burst, aligned AXI transfers with wide data.
6. **Timing closure**: pipeline high-fanout nets, register DSP in/out (A/M/P regs), floorplan/SLR crossing, cut long control paths, lower-fanout enable handling.
7. **Tool strategy** last: synthesis/P&R directives, seeds. Tuning flags before fixing the design just hides problems.

When a lever fails: write the reason, revert, and don't retry it unless the underlying assumption changed. **Plateau rule**: three levers in a row inside noise → write a STATUS section in `PLAN.md` (current vs. ceiling, binding constraint, what needs out-of-scope work) and stop.

## 4. Per-language notes (short; full detail in references)

- **HLS**: restructure the C++ before adding pragmas. Use `ap_fixed`/`ap_int` with explicit widths, `#pragma HLS PIPELINE II=1`, `ARRAY_PARTITION`, `DATAFLOW` with `hls::stream`, `INLINE`. Read the schedule/II-violation report, not just the summary. Cosim is the truth for latency.
- **Verilog/SystemVerilog/VHDL**: infer DSP/BRAM by writing the canonical template (registered inputs, synchronous-read RAM), not by instantiating primitives unless required. Keep modules parameterized (widths, lanes). Avoid latches, async resets in the datapath, and wide combinational reductions.
- **Chisel**: it's a generator. Optimize what **Chisel** generates (check what `emitVerilog` produced), parameterize with case classes, use `Vec`/`Reg`/`RegEnable`, `Decoupled` for flow control, and explicit `RegNext` pipeline stages. Beware `Mem` vs `SyncReadMem` inference and unintended wide muxes from `Vec` indexing. Test with ChiselTest/`svsim` against the golden model.

## 5. Qualify and publish

See `references/publishing.md`.

- Pin tool versions, device, constraints, seeds; rebuild from a **clean checkout** and prove it matches the best ledger entry.
- Acceptance gates: (1) lint clean, (2) unit sim, (3) golden equivalence on full vector set, (4) cosim/gate-level sim, (5) timing closed post-route, (6) resource/power under caps, ideally (7) on-board run.
- Land code with a results card; grep for secrets/licenses before pushing.

## 6. Reporting

Start with a metric table: baseline vs. best vs. ceiling for latency, throughput, Fmax, DSP/BRAM/LUT/FF, power, accuracy. Medians over seeds. Then: gains and why, limits (binding constraint), state changed on the machine, and **what was not verified** (e.g. no on-board test).

## Bundled files

- `scripts/roofline.py`: ceiling calculator from a JSON spec (`examples/roofline-example.json`).
- `scripts/ledger.py`: append and summarize runs (medians over seeds, deltas vs. control).
- `scripts/sweep.sh`: serialized, lock-protected runner for a list of configs.
- `scripts/equiv.sh`: runs a simulator (verilator / iverilog / ghdl) and diffs output vs. golden.
- `references/`: `ceilings.md`, `methodology.md`, `levers.md`, `gotchas.md`, `publishing.md`.
