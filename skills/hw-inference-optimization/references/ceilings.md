# Ceilings: what the hardware could do

Compute these before tuning (`scripts/roofline.py`). Write them in `THEORY.md`.

## Compute roof
`GMAC/s = MACs_per_cycle × Fmax`.
- FPGA DSP: DSP48E2 = 1 INT16×INT16, or 2 INT8 MACs with packing (shared operand). Versal DSP58 / Intel DSP / Gowin differ: check the datasheet and the *inferred* mode in the utilization report.
- LUT multipliers cost roughly (a·b)/2 LUTs; fine for ≤4-bit operands, expensive above.
- ASIC: MACs/cycle bounded by area budget; Fmax by the critical path of one pipelined MAC stage.
- Use the *post-route* Fmax you can actually close, not the target.

## Memory roof
`bytes per inference / sustained bandwidth`.
- Count: weights (if not resident), input and output activations, spilled partial sums, and KV-cache for attention models.
- On-chip: BRAM36 = 36 Kb, true dual port, up to 72-bit wide; URAM = 288 Kb, 72-bit. Ports/cycle = banks × 2 (BRAM). Port demand of an unrolled loop must fit.
- Off-chip: **measure** DDR/HBM with a streaming kernel; AXI at 512-bit wide with long aligned bursts reaches 70–90% of peak, narrow or unaligned bursts reach far less.
- Arithmetic intensity `MAC / byte` vs. machine balance `MAC/s ÷ B/s`: below balance → memory bound, adding PEs is useless.

## Latency floor
`Σ_layers max(compute_cycles, memory_cycles) + pipeline fill/drain`, assuming perfect double buffering. With layer-streaming dataflow, throughput = slowest layer; latency = sum of per-layer depths.

## Initiation interval (II) bounds
`II ≥ max(ResII, MemII, RecII)`
- ResII: operations of a type / units available.
- MemII: accesses per array per iteration / ports per cycle.
- RecII: loop-carried dependency latency / distance (e.g. floating-point accumulate: adder latency of 4–8 cycles → II 4–8 unless reassociated).

## Resource estimates
- INT8 MAC array of N lanes: ≈ N/2 DSP (packed) + adder tree LUTs ≈ N·(acc_width) LUTs.
- Weight storage: params × bits / 36 Kb per BRAM (width/depth quantization wastes capacity: check actual BRAM count).
- Activation line buffers for k×k conv: (k−1) × W × C × bits.

## Worked example (see examples/roofline-example.json)
300 MHz, 512 MACs/cycle = 153.6 GMAC/s. conv2 at 115.6 MMAC → 225.8k cycles = 0.75 ms compute floor; its memory need (≈0.84 MB at 12 GB/s) ≈ 70 µs, so conv2 is compute-bound. The FC layer streams 4 MB weights: ≈ 340 µs at 12 GB/s versus 8k compute cycles: memory-bound → batch, compress weights (INT4), or keep resident, don't add PEs.
