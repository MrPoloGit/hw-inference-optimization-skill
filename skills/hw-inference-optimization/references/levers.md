# Levers

Tags: **[G]** general, **[HLS]**, **[RTL]** (Verilog/SV/VHDL), **[CH]** Chisel, **[FPGA]**, **[ASIC]**.

## Numerics
- [G] Quantize: INT8 weights/activations typical; INT4/ternary for weights where accuracy allows; block floating point for attention/softmax. Calibrate per-channel scales.
- [G] Size accumulators from worst-case sums (`bits_a + bits_w + ceil(log2(K))`), not 32 by default. Narrow accumulators shorten carry chains.
- [G] Replace division/sqrt/exp with shifts, reciprocal LUT + Newton step, piecewise-linear or LUT activations; fold BatchNorm into conv weights; fold scales into requantization shifts.
- [G] Power-of-two scales turn requantize multiplies into shifts.
- [HLS] `ap_fixed<W,I,AP_RND,AP_SAT>` costs logic; use `AP_TRN, AP_WRAP` where range is proven.

## Dataflow and architecture
- [G] Choose stationarity: weight-stationary for small weight sets reused across many pixels; output-stationary to avoid partial-sum traffic; row-stationary for conv.
- [G] Tile so that dims divide evenly into PE array size; pad rather than leave lanes idle.
- [G] Fuse conv+bias+activation+requantize+pool in one stream; avoid materializing intermediate tensors.
- [G] Double-buffer tiles so load overlaps compute.
- [G] Systolic arrays give high Fmax (local wires only) at the cost of fill/drain latency; fine for large GEMM, poor for tiny batch-1 layers.
- [G] Sparsity: only worthwhile with structured sparsity (N:M) or skip logic whose overhead < savings.

## Parallelism
- [G] Scale lanes until the **memory** roof or resource cap binds; further PEs are waste.
- [G] Balance layers in a layer-pipelined design so no layer is far slower than the rest; size each layer's parallelism ∝ its MACs.
- [FPGA] Use DSP packing (2×INT8/DSP48E2) and cascade chains (PCIN/PCOUT) for adder chains.

## Pipelining
- [G] Break loop-carried accumulation: keep P partial accumulators (P ≥ adder latency) and reduce at the end, or use an adder tree.
- [G] Register after every multi-level adder tree segment (~3–4 logic levels at 300+ MHz FPGA).
- [HLS] `#pragma HLS PIPELINE II=1` on the *innermost* loop; flatten nests with `loop_flatten`; make bounds constant; use `#pragma HLS DEPENDENCE variable=x inter false` only when proven.
- [HLS] Avoid `for` loops with variable trip counts in the hot path; use max bound + `if`.
- [RTL] Enable-gated pipelines: propagate `valid` alongside data; use a global stall sparingly (high fanout) and prefer skid buffers / elastic FIFOs.
- [CH] Use `Pipe`/`ShiftRegister`/`RegNext` for fixed-latency stages; `Queue` with `pipe=true` for ready/valid decoupling.

## Memory
- [HLS] `ARRAY_PARTITION cyclic factor=P` for P parallel reads; `complete` for small register arrays; `ARRAY_RESHAPE` for wide words. Check actual BRAM count.
- [G] Match access pattern to banking: stride-1 reads → cyclic; blocked reads → block.
- [FPGA] Weights in ROM: initialize via `$readmemh`/`initial`/`.coe`/`.mem`; synchronous-read template so BRAM, not LUT-ROM, is inferred. Use `ram_style`/`rom_style` attributes only when the tool guessed wrong.
- [FPGA] URAM for large buffers (no byte-enable, same-clock constraints); LUTRAM for shallow (≤64) buffers.
- [G] AXI: 512-bit wide, burst length 64–256, 4 KB-aligned, outstanding transactions ≥ 8; `hls::burst_maxi`/`m_axi max_read_burst_length`. Separate read/write bundles.
- [G] Weight compression + on-chip decompress when memory-bound.

## Timing closure
- [FPGA] Enable DSP internal registers (AREG/BREG/MREG/PREG): infer by registering inputs and outputs of the multiply-add.
- [G] Pipeline high-fanout control (replicate registers; `max_fanout`); register BRAM outputs (output-register option adds a cycle, cheap Fmax).
- [FPGA] Multi-SLR: register at SLR crossings; floorplan layers per SLR.
- [G] Reset only what needs it; datapath regs usually don't. Synchronous resets map better than async on most FPGAs.
- [ASIC] Clock gating, multi-Vt, retiming in synthesis; check CTS skew impact on hold.

## Tool strategy (last)
- Synthesis: `-flatten_hierarchy rebuilt`, retiming, `-directive PerformanceOptimized`; HLS `config_compile -pipeline_loops`, `config_schedule -enable_dsp_full_reg`.
- P&R: strategy/directive sets (`Performance_ExplorePostRoutePhysOpt`, etc.) and seed sweeps. Report as tool-strategy gains, separate from design gains.

## Rejected-lever log
Keep a section in `PLAN.md`: lever, why it was expected to help, measured result, reason. Don't retry without a changed assumption.
