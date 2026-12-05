#!/usr/bin/env python3
"""Unit test of the output parsers in scripts/record_run.py. The text below is a hand-written FIXTURE in the format of
sysbench 1.0.20 (it is not a measurement and is never written to results/).  usage: python3 tests/test_parsers.py"""
import math, sys, tempfile, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import record_run as rr

SB_WITH_TRX = """SQL statistics:
    queries performed:
        read:                            900
        write:                           100
        other:                           0
        total:                           1000
    transactions:                        1000   (99.90 per sec.)
    queries:                             1000   (99.90 per sec.)

General statistics:
    total time:                          10.0100s
    total number of events:              1000

Latency (ms):
         min:                                    0.40
         avg:                                    1.60
         max:                                   14.00
         95th percentile:                        2.50
         sum:                                 1600.00

Latency histogram (values are in milliseconds)
       value  ------------- distribution ------------- count
       1.00 |******************************           500
       2.00 |*************************                 450
       9.00 |**                                         50
"""
SB_NO_TRX = SB_WITH_TRX.replace("transactions:                        1000   (99.90 per sec.)", "transactions:                        0      (0.00 per sec.)")

def parse(text):
    with tempfile.NamedTemporaryFile("w", suffix=".out", delete=False) as fh:
        fh.write(text); name = fh.name
    try: return rr.parse_sysbench(name)
    finally: os.unlink(name)

a = parse(SB_WITH_TRX); b = parse(SB_NO_TRX)
assert abs(a["tps"] - 99.90) < 1e-9 and a["n_tx"] == 1000, a
assert abs(b["tps"] - 1000 / 10.01) < 1e-6 and b["n_tx"] == 1000, b           # fallback to events / time
assert a["lat_avg_ms"] == 1.6 and a["lat_p95_ms"] == 2.5 and a["lat_max_ms"] == 14.0, a
assert a["lat_p50_ms"] == 1.0 and a["lat_p99_ms"] == 9.0, a                    # histogram percentiles
assert not any(math.isnan(v) for v in a.values())
print("parser tests OK")
