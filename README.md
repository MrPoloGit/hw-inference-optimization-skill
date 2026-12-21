# hw-inference-optimization-skill

Agent skill for hill-climbing the performance of hardware inference accelerators (latency, throughput, Fmax, DSP/BRAM/LUT usage, power) written in:

- **High-level synthesis**: Vitis/Vivado HLS, Catapult, Intel HLS, Bambu
- **HDLs**: Verilog, SystemVerilog, VHDL
- **Chisel**: the Scala-embedded hardware generator language

The method: compute the ceiling first, change one thing at a time, A/B against controls over multiple P&R seeds, gate every candidate on equivalence and timing closure, keep a ledger, then qualify and publish the winner.

## Layout

```
PROMPT.md                              # paste-ready task prompt for an agent with EDA tool access
skills/hw-inference-optimization/
  SKILL.md                             # the skill: loop, ground rules, lever order
  scripts/
    roofline.py                        # compute/memory/latency ceilings from a JSON spec
    ledger.py                          # append runs, medians over seeds, deltas vs. control
    sweep.sh                           # lock-protected serialized runner (control/candidate/control)
    equiv.sh                           # verilator / iverilog / ghdl run + diff vs. golden output
  references/                          # ceilings, methodology, levers, gotchas, publishing
  examples/roofline-example.json
```

## Usage

Install by copying or symlinking `skills/hw-inference-optimization/` into your agent's skills directory (for Claude Code: `~/.claude/skills/` or `.claude/skills/`). Then fill in the fields in `PROMPT.md` and paste it to an agent running on the machine that has your EDA tools.

Quick check of the ceiling calculator:

```
python3 skills/hw-inference-optimization/scripts/roofline.py skills/hw-inference-optimization/examples/roofline-example.json
```

## Status

`roofline.py` and `ledger.py` have been run on example input. `sweep.sh` and `equiv.sh` are syntax-checked only and have not been exercised against real EDA tools or simulators. Expect to adapt them to your flow.

## Reference

The structure and methodology of this skill are modeled on [sybil-solutions/inference-optimisation-skill](https://github.com/sybil-solutions/inference-optimisation-skill), which applies the same ceiling-first, one-change-at-a-time, ledger-driven loop to LLM model-server tuning (MIT licensed). This repository adapts that approach to hardware design flows; the content here is original and is not a copy of the reference.

## License

MIT, see [LICENSE](LICENSE).
