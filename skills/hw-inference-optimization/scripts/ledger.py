#!/usr/bin/env python3
"""Experiment ledger (JSON lines).

  ledger.py add NAME key=value [key=value ...]   # e.g. seed=1 fmax_mhz=312.5 wns_ns=0.05 dsp=480 lat_cyc=9120 equiv=pass
  ledger.py show [ledger.jsonl]                  # medians per NAME, delta vs first NAME marked as control
  ledger.py show --control NAME                  # choose control explicitly

Rejected-by-gate runs (equiv!=pass or wns_ns<0) are flagged and excluded from medians.
"""
import json
import statistics as st
import sys
import time

LEDGER = "ledger.jsonl"


def parse(v):
    try:
        return float(v)
    except ValueError:
        return v


def add(argv):
    name, kvs = argv[0], argv[1:]
    rec = {"name": name, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    for kv in kvs:
        k, _, v = kv.partition("=")
        rec[k] = parse(v)
    with open(LEDGER, "a") as f:
        f.write(json.dumps(rec) + "\n")
    print("ok", rec)


def show(argv):
    control = None
    path = LEDGER
    i = 0
    while i < len(argv):
        if argv[i] == "--control":
            control = argv[i + 1]
            i += 2
        else:
            path = argv[i]
            i += 1
    rows = [json.loads(l) for l in open(path) if l.strip()]
    order = []
    groups = {}
    for r in rows:
        if r["name"] not in groups:
            order.append(r["name"])
        groups.setdefault(r["name"], []).append(r)
    control = control or (order[0] if order else None)
    metrics = sorted({k for r in rows for k, v in r.items()
                      if isinstance(v, float) and k not in ("seed",)})
    base = {}
    for name in order:
        rs = groups[name]
        good = [r for r in rs if r.get("equiv", "pass") == "pass" and r.get("wns_ns", 0) >= 0]
        flag = "" if len(good) == len(rs) else f"  [{len(rs)-len(good)} gated out]"
        print(f"== {name}{' (control)' if name == control else ''}  n={len(good)}{flag}")
        for m in metrics:
            vals = [r[m] for r in good if m in r]
            if not vals:
                continue
            med = st.median(vals)
            if name == control:
                base[m] = med
            d = f"  ({(med-base[m])/base[m]:+.1%} vs ctl)" if m in base and base[m] and name != control else ""
            spread = f" range {min(vals):g}..{max(vals):g}" if len(vals) > 1 else ""
            print(f"   {m:<12} median {med:g}{spread}{d}")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("add", "show"):
        sys.exit(__doc__)
    (add if sys.argv[1] == "add" else show)(sys.argv[2:])
