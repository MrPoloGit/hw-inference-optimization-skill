#!/usr/bin/env python3
"""Roofline / ceiling calculator for a hardware inference accelerator.

Usage: roofline.py spec.json

Spec fields (see ../examples/roofline-example.json):
  fmax_mhz            achievable clock (use post-route estimate, not target)
  macs_per_cycle      physical MAC units * packing (e.g. 2 INT8 per DSP48E2)
  mem_bw_gbs          MEASURED external bandwidth, GB/s
  onchip_bytes        usable on-chip buffer bytes (BRAM+URAM budget)
  layers: [{name, macs, weight_bytes, act_in_bytes, act_out_bytes,
            parallelism (optional, MACs/cycle actually usable),
            weights_onchip (bool, default false)}]
"""
import json
import math
import sys


def main(path):
    s = json.load(open(path))
    f = s["fmax_mhz"] * 1e6
    peak = s["macs_per_cycle"]
    bw = s["mem_bw_gbs"] * 1e9
    tot_cycles_c = tot_cycles_m = tot_cycles = 0
    print(f"{'layer':<16}{'comp cyc':>12}{'mem cyc':>12}{'bound':>9}{'cyc':>12}")
    for l in s["layers"]:
        par = min(l.get("parallelism", peak), peak)
        c = math.ceil(l["macs"] / par)
        bytes_ = l["act_in_bytes"] + l["act_out_bytes"]
        if not l.get("weights_onchip", False):
            bytes_ += l["weight_bytes"]
        m = math.ceil(bytes_ / bw * f)
        tot_cycles_c += c
        tot_cycles_m += m
        cyc = max(c, m)  # assumes perfect overlap (double buffering)
        tot_cycles += cyc
        print(f"{l['name']:<16}{c:>12}{m:>12}{'compute' if c >= m else 'memory':>9}{cyc:>12}")
    lat = tot_cycles / f
    print()
    print(f"latency floor (layers serialized, overlap within layer): {tot_cycles} cyc = {lat*1e6:.2f} us")
    print(f"compute-only floor: {tot_cycles_c} cyc | memory-only floor: {tot_cycles_m} cyc")
    print(f"peak throughput if layer-pipelined: bottleneck layer limits; "
          f"serialized = {1/lat:.1f} inf/s")
    total_macs = sum(l["macs"] for l in s["layers"])
    print(f"effective utilization at floor: {total_macs / (tot_cycles * peak):.1%} of peak MACs")
    wb = sum(l["weight_bytes"] for l in s["layers"])
    if wb > s.get("onchip_bytes", 0):
        print(f"NOTE: weights {wb/1e6:.2f} MB exceed on-chip {s.get('onchip_bytes',0)/1e6:.2f} MB -> weight streaming required")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
