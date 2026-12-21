# Gotchas

## General
- HLS estimate ≠ post-route. Fmax from HLS reports is optimistic; always confirm.
- A design that meets timing at one seed may fail at another; margin ≥ 0.1–0.2 ns for claims.
- `pkill -f vivado` can match your own shell command line. Use PIDs.
- Killing a tool mid-write corrupts project databases; clear `.Xil/` and reopen from sources.
- Out-of-memory during P&R looks like a crash: check `dmesg`/`free`; serialize jobs.
- Simulators differ in X-handling and race behavior; confirm with a second simulator for suspicious results.

## HLS (Vitis/Vivado HLS, Catapult, Intel HLS)
- Pragmas on the wrong loop level silently do nothing; read the schedule.
- Floating-point accumulation can't reach II=1 without reassociation (`-ffast-math`-like config or manual partial sums); changes results bit-wise.
- `hls::stream` depth defaults can deadlock DATAFLOW cosim; set depths explicitly, check for "stream is empty/full" hangs.
- Static/global arrays in dataflow regions create shared-state violations; pass by argument.
- Pointer arguments default to AXI-master bundles with poor bursts; use `m_axi` with explicit offsets and local buffers.
- `ap_int` arithmetic widens: assigning to a narrower type truncates silently, which is correct only if that's intended.
- C-sim passes ≠ RTL passes (uninitialized vars, out-of-bounds, undefined behavior). Always cosim.

## Verilog / SystemVerilog / VHDL
- Inferred latches from incomplete `case`/`if` in combinational blocks (use `always_comb` and defaults; VHDL: assign all outputs).
- Blocking vs. non-blocking mix in clocked blocks causes sim/synth mismatch.
- Signed/unsigned: a single unsigned operand makes the whole expression unsigned in Verilog; use `$signed` / VHDL `signed`. Sign-extension errors are the #1 quantized-datapath bug.
- Width mismatches truncate silently; enable lint (`verilator -Wall`, `ghdl --std=08 -frelaxed`, vendor lint) and treat width warnings as errors.
- BRAM inference needs the exact template (sync read, no reset on data output, one write port per clock in some families); read-first/write-first/no-change affects mapping.
- Async reset on DSP/BRAM-adjacent regs prevents absorption into primitives.
- VHDL: `numeric_std` not `std_logic_arith`; resize explicitly; `integer` ranges synthesize to 32 bits unless constrained.
- `generate` loops with large fan-in reductions unrolled combinationally create deep logic; build tree stages explicitly.

## Chisel
- Review the emitted Verilog: `Vec` dynamic indexing becomes big muxes; `Mem` read latency differs from `SyncReadMem`.
- Width inference can yield surprising widths; use explicit `.asUInt`, `.asSInt`, `+&` (expanding add) vs `+` (wrapping).
- `RegInit` adds reset to datapath regs; use `Reg` without init where possible.
- Generator parameters that make elaboration time explode (nested for-loops generating thousands of modules): measure `sbt run` time.
- Verilog naming changes between Chisel versions break constraint files; pin versions and use `suggestName`/stable module names for anything referenced by XDC/SDC.
- ChiselTest/svsim `poke`/`expect` ordering and clock stepping semantics differ from RTL testbenches; avoid assuming zero-delay races.

## Quantization
- Requantize rounding (round-half-up vs. half-even vs. truncate) must match the golden model exactly for bit-exactness.
- Saturation at the activation stage but not the accumulator: check intermediate overflow in long reductions.

## Hardware / flow
- FPGA: URAM and BRAM have different behaviors on reset and cascade; clock-domain crossings of weight-load interfaces need CDC handling.
- Board runs: thermal throttling and PCIe/DDR training may change measured throughput; record conditions.
- ASIC: SRAM macros replace BRAM inference; behavioral memories won't synthesize to macros. Use the PDK's memory compiler wrappers.
