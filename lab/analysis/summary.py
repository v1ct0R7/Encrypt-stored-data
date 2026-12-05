#!/usr/bin/env python3
"""Print the numbers of results/tables/*.csv as plain readable text (for the demo / for checking the paper's tables).
It only REFORMATS what analyze.py already computed; it calculates nothing new.   usage: summary.py [--tables results/tables]"""
import argparse
from pathlib import Path

import pandas as pd

NAMES = {"none": "plain", "luks": "LUKS", "pgcrypto_pgp": "pgcrypto", "native": "native"}
ORDER = {"pg": ["none", "luks", "pgcrypto_pgp"], "maria": ["none", "luks", "native"]}
DB = {"pg": "PostgreSQL", "maria": "MariaDB"}


def read(d, name):
    p = Path(d) / name
    return pd.read_csv(p) if p.exists() else None


def cell(df, **kw):
    m = pd.Series(True, index=df.index)
    for k, v in kw.items():
        m &= df[k] == v
    r = df[m]
    return r.iloc[0] if len(r) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", default="results/tables")
    a = ap.parse_args()
    desc, ov = read(a.tables, "descriptive.csv"), read(a.tables, "overhead.csv")
    if desc is None or ov is None:
        raise SystemExit(f"no tables in {a.tables}: run  make analyze-demo  (or make analyze) first")

    for dbms in sorted(desc.dbms.unique()):
        for size in ["small", "large"]:
            d = desc[(desc.dbms == dbms) & (desc["size"] == size)]
            if d.empty:
                continue
            print(f"\n=== {DB[dbms]}, {size} data ===")
            print(f"{'reads':>6} {'config':<9} {'n':>2} {'TPS mean':>10} {'SD':>8} {'CV%':>5} {'TPS loss % [95% CI]':>24} {'p95 ms':>8} {'CPU %':>6}")
            for rp in sorted(d.read_pct.unique(), reverse=True):
                for cfg in ORDER[dbms]:
                    t = cell(d, config=cfg, read_pct=rp, metric="tps")
                    if t is None:
                        continue
                    p95 = cell(d, config=cfg, read_pct=rp, metric="lat_p95_ms")
                    cpu = cell(d, config=cfg, read_pct=rp, metric="cpu_busy")
                    o = cell(ov, dbms=dbms, config=cfg, size=size, read_pct=rp, metric="tps")
                    loss = "(reference)" if cfg == "none" else (
                        "n/a" if o is None else f"{o.overhead:6.1f} [{o.ci_lo:5.1f}, {o.ci_hi:5.1f}]")
                    print(f"{rp:>5}% {NAMES[cfg]:<9} {int(t.n):>2} {t['mean']:>10.0f} {0 if pd.isna(t.sd) else t.sd:>8.0f} "
                          f"{0 if pd.isna(t.cv_pct) else t.cv_pct:>5.1f} {loss:>24} "
                          f"{'-' if p95 is None else format(p95['mean'], '8.2f'):>8} {'-' if cpu is None else format(cpu['mean'], '6.1f'):>6}")
    noisy = desc[(desc.metric == "tps") & (desc.cv_pct > 5)]
    if len(noisy):
        print("\nNOISY CELLS (CV > 5 %): " + "; ".join(f"{r.dbms}/{NAMES[r.config]}/{r['size']}/{r.read_pct}% (CV {r.cv_pct:.1f} %)" for _, r in noisy.iterrows()))

    st = read(a.tables, "storage.csv")
    if st is not None:
        print("\n=== database size after loading ===")
        for _, r in st.sort_values(["dbms", "size", "config"]).iterrows():
            print(f"{DB[r.dbms]:<11} {r['size']:<6} {NAMES.get(r.config, r.config):<9} {r.MiB:8.0f} MiB  ({r.vs_plain_pct:+.1f} % vs plain)")

    th = read(a.tables, "threat_observed_vs_expected.csv")
    if th is not None:
        print("\n=== threats: Y = protected, P = sensitive column protected but another column exposed, N = exposed ===")
        scen = ["stolen_disk", "logical_backup", "physical_backup", "dba_direct_select", "dba_server_side_key"]
        label = {"stolen_disk": "stolen disk", "logical_backup": "logical backup", "physical_backup": "physical backup",
                 "dba_direct_select": "DBA SELECT", "dba_server_side_key": "DBA + key in DB"}
        print(f"{'':<22}" + "".join(f"{label[s]:>18}" for s in scen))
        for dbms in sorted(th.dbms.unique()):
            for cfg in ORDER[dbms]:
                row = []
                for s in scen:
                    g = th[(th.dbms == dbms) & (th.config == cfg) & (th.scenario == s)]
                    if g.empty:
                        row.append("--"); continue
                    pii = int(g[g.canary == "pii"].found.max()); em = int(g[g.canary == "email"].found.max())
                    row.append("N" if pii else ("P" if em else "Y"))
                print(f"{DB[dbms] + ' ' + NAMES[cfg]:<22}" + "".join(f"{x:>18}" for x in row))
        bad = th[th.match == False]  # noqa: E712
        print(f"prediction vs observation: {int(th.match.sum())}/{len(th)} equal" + ("" if bad.empty else f"  -> MISMATCH in {len(bad)} cells (see threat_observed_vs_expected.csv)"))

    hy = read(a.tables, "hypotheses.csv")
    if hy is not None:
        print("\n=== hypotheses (mechanical verdict) ===")
        for _, r in hy.iterrows():
            print(f"{r.id}: {r.status:<20} ({r.supported_cells}/{r.total_cells} cells)  {r.statement[:90]}")


if __name__ == "__main__":
    main()
