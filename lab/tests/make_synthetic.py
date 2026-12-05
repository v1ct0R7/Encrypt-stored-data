#!/usr/bin/env python3
"""Generate a SYNTHETIC fixture to test analysis/analyze.py. These numbers come from a made-up random model.
They are NOT measurements, NOT results, and must never be used in the progress report or the paper.
Every row carries data_origin=synthetic; the analysis refuses such rows unless --allow-synthetic is set.
usage: make_synthetic.py <outdir>"""
import csv
import random
import sys
from pathlib import Path

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
rng = random.Random(1)
# invented slowdown factors per (dbms, config) - arbitrary, only to exercise the code paths
FACTOR = {("pg", "none"): 1.0, ("pg", "luks"): 0.93, ("pg", "pgcrypto_pgp"): 0.55,
          ("maria", "none"): 1.0, ("maria", "luks"): 0.91, ("maria", "native"): 0.89}
cols = ["run_id", "timestamp", "dbms", "config", "size", "read_pct", "rep", "tps", "lat_avg_ms", "lat_p50_ms",
        "lat_p95_ms", "lat_p99_ms", "lat_max_ms", "cpu_user", "cpu_sys", "cpu_iowait", "cpu_idle", "n_tx",
        "duration_s", "clients", "data_origin"]
with open(out / "runs.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(cols)
    for (dbms, cfg), f in FACTOR.items():
        for size in ("small", "large"):
            for rp in (90, 50):
                base = 8000 if size == "small" else 3000
                base *= 1.0 if rp == 90 else 0.8
                for rep in range(1, 6):
                    tps = base * f * rng.gauss(1, 0.02)
                    avg = 16000 / tps
                    w.writerow([f"{dbms}_{cfg}_{size}_r{rp}_rep{rep}", "2000-01-01T00:00:00", dbms, cfg, size, rp, rep,
                                round(tps, 2), round(avg, 3), round(avg * 0.9, 3), round(avg * 1.8, 3), round(avg * 2.6, 3),
                                round(avg * 8, 3), round(30 * rng.gauss(1, .03), 1), round(10 * rng.gauss(1, .05), 1),
                                round(5, 1), round(55, 1), int(tps * 120), 120, 16, "synthetic"])

with open(out / "storage.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["dbms", "config", "size", "rows", "db_bytes", "data_origin"])
    for (dbms, cfg) in FACTOR:
        for size, rows in (("small", 200000), ("large", 12000000)):
            w.writerow([dbms, cfg, size, rows, int(rows * 330 * (1.2 if cfg == "pgcrypto_pgp" else 1.0)), "synthetic"])

# copy of the predictions, with ONE deliberate mismatch to exercise the mismatch path
exp = list(csv.DictReader(open(Path(__file__).parent.parent / "threat" / "expected.csv")))
with open(out / "threat_canary.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["dbms", "config", "scenario", "canary", "found", "detail", "data_origin"])
    for r in exp:
        found = int(r["expected_found"])
        if (r["dbms"], r["config"], r["scenario"], r["canary"]) == ("maria", "native", "physical_backup", "pii"):
            found = 1  # deliberate mismatch
        w.writerow([r["dbms"], r["config"], r["scenario"], r["canary"], found, "synthetic", "synthetic"])
print(f"synthetic fixture written to {out}")
