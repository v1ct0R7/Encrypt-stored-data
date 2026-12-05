#!/usr/bin/env python3
"""Turn the raw output of ONE benchmark run into ONE row of results/runs.csv.

PostgreSQL: throughput/latency summary from `pgbench` output; exact p50/p95/p99 from the per-transaction log (-l).
MariaDB   : throughput/avg/p95/max from `sysbench` output; p50/p99 approximated from sysbench's latency histogram.
Both      : CPU (user/system/iowait/idle, host-wide) from `vmstat -n 1` sampled during the measured interval.

Nothing is invented here: a missing value stays NaN and the analysis reports it.
"""
import argparse
import csv
import glob
import math
import os
import re
import sys

try:
    import numpy as np
except ImportError:   # stdlib-only fallback: same definitions (arithmetic mean, linear-interpolation percentiles)
    np = None

COLUMNS = ["run_id", "timestamp", "dbms", "config", "size", "read_pct", "rep",
           "tps", "lat_avg_ms", "lat_p50_ms", "lat_p95_ms", "lat_p99_ms", "lat_max_ms",
           "cpu_user", "cpu_sys", "cpu_iowait", "cpu_idle",
           "n_tx", "duration_s", "clients", "data_origin"]
NAN = float("nan")


def _mean(xs):
    return float(np.mean(xs)) if np is not None else math.fsum(xs) / len(xs)


def _percentiles(xs, qs):
    """q-th percentiles (q in 0..100), linear interpolation between closest ranks (numpy's default)."""
    if np is not None:
        return [float(v) for v in np.percentile(xs, qs)]
    s = sorted(xs)
    n = len(s)
    out = []
    for q in qs:
        pos = (n - 1) * q / 100.0
        lo = int(math.floor(pos))
        hi = min(lo + 1, n - 1)
        out.append(s[lo] + (s[hi] - s[lo]) * (pos - lo))
    return out


def parse_vmstat(path):
    header, rows = None, []
    with open(path) as fh:
        for line in fh:
            parts = line.split()
            if not parts:
                continue
            if "us" in parts and "sy" in parts and "id" in parts:
                header = parts
                continue
            if header and len(parts) == len(header) and all(re.fullmatch(r"-?\d+", p) for p in parts):
                rows.append(dict(zip(header, map(int, parts))))
    rows = rows[1:]  # first sample is the average since boot
    if not rows:
        return dict(cpu_user=NAN, cpu_sys=NAN, cpu_iowait=NAN, cpu_idle=NAN)
    m = lambda k: _mean([r[k] for r in rows])
    return dict(cpu_user=m("us"), cpu_sys=m("sy"), cpu_iowait=m("wa"), cpu_idle=m("id"))


def parse_pgbench(out_path, txlog_glob, duration):
    text = open(out_path).read()
    tps = re.search(r"^tps = ([\d.]+)", text, re.M)
    avg = re.search(r"^latency average = ([\d.]+) ms", text, re.M)
    ntx = re.search(r"number of transactions actually processed: (\d+)", text)
    files = sorted(glob.glob(txlog_glob))
    if not files:
        sys.exit(f"no pgbench transaction logs match {txlog_glob}")
    lat = []
    for f in files:
        with open(f) as fh:
            lat.extend(float(line.split()[2]) for line in fh if line.strip())
    if not lat:
        sys.exit(f"transaction logs match {txlog_glob} but contain no transactions")
    lat_ms = [x / 1000.0 for x in lat]  # log column 3 = transaction latency in microseconds
    n_tx = int(ntx.group(1)) if ntx else len(lat_ms)
    p50, p95, p99 = _percentiles(lat_ms, [50, 95, 99])
    return dict(
        tps=float(tps.group(1)) if tps else n_tx / duration,
        lat_avg_ms=float(avg.group(1)) if avg else _mean(lat_ms),
        lat_p50_ms=p50, lat_p95_ms=p95, lat_p99_ms=p99, lat_max_ms=float(max(lat_ms)), n_tx=n_tx)


def hist_percentile(buckets, q):
    total = sum(c for _, c in buckets)
    acc = 0
    for value, count in sorted(buckets):
        acc += count
        if acc >= q * total:
            return value
    return NAN


def parse_sysbench(out_path):
    text = open(out_path).read()

    def grab(pattern, group=1):
        m = re.search(pattern, text, re.M)
        return float(m.group(group)) if m else NAN

    buckets = [(float(v), int(c)) for v, c in
               re.findall(r"^\s*([\d.]+)\s*\|[\*\s]*?(\d+)\s*$", text, re.M)]
    n_tx, tps = grab(r"transactions:\s+(\d+)\s+\("), grab(r"transactions:\s+\d+\s+\(([\d.]+) per sec")
    if not n_tx:   # a script without explicit BEGIN/COMMIT may report 0 transactions: every event is one autocommit statement
        n_tx, total_s = grab(r"total number of events:\s+(\d+)"), grab(r"total time:\s+([\d.]+)s")
        tps = n_tx / total_s if total_s and not math.isnan(n_tx) else NAN
    return dict(
        tps=tps,
        n_tx=int(n_tx) if not math.isnan(n_tx) else 0,
        lat_avg_ms=grab(r"^\s*avg:\s+([\d.]+)"),
        lat_max_ms=grab(r"^\s*max:\s+([\d.]+)"),
        lat_p95_ms=grab(r"95th percentile:\s+([\d.]+)"),
        lat_p50_ms=hist_percentile(buckets, 0.50) if buckets else NAN,   # histogram resolution only
        lat_p99_ms=hist_percentile(buckets, 0.99) if buckets else NAN)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--dbms", required=True, choices=["pg", "maria"])
    ap.add_argument("--config", required=True)
    ap.add_argument("--size", required=True)
    ap.add_argument("--read-pct", type=int, required=True)
    ap.add_argument("--rep", type=int, required=True)
    ap.add_argument("--duration", type=float, required=True)
    ap.add_argument("--clients", type=int, required=True)
    ap.add_argument("--origin", default="real")
    ap.add_argument("--vmstat", required=True)
    ap.add_argument("--pgbench-out")
    ap.add_argument("--txlog-glob")
    ap.add_argument("--sysbench-out")
    a = ap.parse_args()

    if a.dbms == "pg":
        row = parse_pgbench(a.pgbench_out, a.txlog_glob, a.duration)
    else:
        row = parse_sysbench(a.sysbench_out)
    row.update(parse_vmstat(a.vmstat))
    row.update(run_id=a.run_id, timestamp=__import__("datetime").datetime.now().isoformat(timespec="seconds"),
               dbms=a.dbms, config=a.config, size=a.size, read_pct=a.read_pct, rep=a.rep,
               duration_s=a.duration, clients=a.clients, data_origin=a.origin)

    new = not os.path.exists(a.out)
    if not new:
        with open(a.out) as fh:
            if next(csv.reader(fh)) != COLUMNS:
                sys.exit(f"{a.out} has a different header; refusing to append")
    with open(a.out, "a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(COLUMNS)
        w.writerow([("" if isinstance(row[c], float) and math.isnan(row[c]) else
                     (round(row[c], 4) if isinstance(row[c], float) else row[c])) for c in COLUMNS])
    print(f"recorded {a.run_id}: tps={row['tps']}", file=sys.stderr)


if __name__ == "__main__":
    main()
