#!/usr/bin/env python3
"""T4-A analysis: results/*.csv  ->  tables (CSV + LaTeX) and figures (PDF) used by the paper.

Every number, table and figure in the paper is produced here (reproducibility requirement).
Deterministic: bootstrap uses a fixed seed.

Statistics (per cell = DBMS x data size x read/write mix, n = repetitions per configuration):
  * mean, sample SD, coefficient of variation, 95 % t-interval            -> descriptive.csv
  * overhead vs. the SAME DBMS without encryption (config "none")         -> overhead.csv
        throughput: loss in %      latency: increase in %      CPU: increase in percentage points
        95 % bootstrap CI (10 000 resamples of the repetitions), Welch t-test, Mann-Whitney U,
        Hedges' g, Holm-adjusted p (family = all comparisons of one metric)
  * RQ2: change of the overhead between sizes / between mixes (bootstrap CI of the difference) -> scaling.csv
  * Hypotheses H1.1..H3.1 evaluated mechanically with the rules written below (pre-registered thresholds).
  * RQ3: canary experiment compared with the predictions in threat/expected.csv.

Integrity: any row whose data_origin is not "real" (smoke tests, synthetic fixtures) is refused unless
--allow-synthetic is given AND the output goes outside the paper/ folder; figures are then watermarked.
"""
import argparse
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = "none"
BOOT_N = 10_000
SEED = 20261116
SIZES = ["small", "large"]
ORDER = {"pg": ["none", "luks", "pgcrypto_pgp"], "maria": ["none", "luks", "native"]}
DBMS_NAME = {"pg": "PostgreSQL", "maria": "MariaDB"}
NAMES = {("pg", "none"): "PG plain", ("pg", "luks"): "PG + LUKS", ("pg", "pgcrypto_pgp"): "PG + pgcrypto",
         ("maria", "none"): "MariaDB plain", ("maria", "luks"): "MariaDB + LUKS",
         ("maria", "native"): "MariaDB native"}
SCENARIOS = [("stolen_disk", "Stolen disk"), ("logical_backup", "Logical backup"),
             ("physical_backup", "Physical backup"), ("dba_direct_select", "DBA SELECT"),
             ("dba_server_side_key", "DBA + stored key")]
THRESH_PP = 10.0      # H1.1 / H1.2: "low overhead" means < 10 %
EQUIV_PP = 5.0        # H2.2: "size-independent" means |difference| < 5 percentage points
PALETTE = ["#4C72B0", "#DD8452", "#55A868", "#8172B3"]

RNG = np.random.default_rng(SEED)
_DRAWS = {}


# ----------------------------------------------------------------------------- helpers
def esc(s):
    return str(s).replace("\\", r"\textbackslash{}").replace("_", r"\_").replace("%", r"\%").replace("&", r"\&").replace("<", r"$<$").replace(">", r"$>$")


def holm(p):
    p = np.asarray(p, float)
    out = np.full_like(p, np.nan)
    idx = np.where(~np.isnan(p))[0]
    order = idx[np.argsort(p[idx])]
    m = len(order)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * p[i])
        out[i] = min(1.0, running)
    return out


def vals(df, dbms, cfg, size, rp, metric):
    m = (df.dbms == dbms) & (df.config == cfg) & (df["size"] == size) & (df.read_pct == rp)
    return df.loc[m, metric].dropna().to_numpy(float)


def ov_from_means(mt, mb, metric):
    if metric == "tps":
        return (1.0 - mt / mb) * 100.0          # throughput loss in %
    if metric == "cpu_busy":
        return mt - mb                           # percentage points of host CPU
    return (mt / mb - 1.0) * 100.0               # latency increase in %


def draws(df, dbms, cfg, size, rp, metric="tps"):
    key = (dbms, cfg, size, rp, metric)
    if key not in _DRAWS:
        b, t = vals(df, dbms, BASE, size, rp, metric), vals(df, dbms, cfg, size, rp, metric)
        if len(b) < 2 or len(t) < 2:
            _DRAWS[key] = None
        else:
            bi = RNG.integers(0, len(b), (BOOT_N, len(b)))
            ti = RNG.integers(0, len(t), (BOOT_N, len(t)))
            _DRAWS[key] = ov_from_means(t[ti].mean(1), b[bi].mean(1), metric)
    return _DRAWS[key]


def ci(d):
    return tuple(np.percentile(d, [2.5, 97.5])) if d is not None else (np.nan, np.nan)


def hedges_g(t, b):
    n1, n2 = len(t), len(b)
    sp = math.sqrt(((n1 - 1) * t.var(ddof=1) + (n2 - 1) * b.var(ddof=1)) / (n1 + n2 - 2))
    if sp == 0:
        return np.nan
    return (t.mean() - b.mean()) / sp * (1 - 3 / (4 * (n1 + n2) - 9))


def status(k, n):
    if n == 0:
        return "NO DATA"
    return "SUPPORTED" if k == n else ("PARTIALLY SUPPORTED" if k > 0 else "NOT SUPPORTED")


# ----------------------------------------------------------------------------- loading
def load_runs(path, allow_synth, paper_dir):
    df = pd.read_csv(path)
    need = {"run_id", "dbms", "config", "size", "read_pct", "rep", "tps", "lat_avg_ms", "lat_p95_ms",
            "lat_p99_ms", "cpu_user", "cpu_sys", "data_origin"}
    if need - set(df.columns):
        sys.exit(f"{path}: missing columns {sorted(need - set(df.columns))}")
    origins = set(df.data_origin.astype(str))
    if origins != {"real"}:
        if not allow_synth:
            print(f"REFUSED: {path} contains data_origin={sorted(origins - {'real'})}. "
                  f"Only measurements from real runs may be analysed for the paper.", file=sys.stderr)
            sys.exit(3)
        if Path(paper_dir).resolve() == (Path(__file__).resolve().parents[2] / "paper"):
            sys.exit("REFUSED: synthetic/smoke data must not be written into the paper folder")
    df["cpu_busy"] = df.cpu_user + df.cpu_sys
    return df, origins != {"real"}


# ----------------------------------------------------------------------------- tables
def descriptive(df):
    rows = []
    for (dbms, cfg, size, rp), g in df.groupby(["dbms", "config", "size", "read_pct"]):
        for m in ["tps", "lat_avg_ms", "lat_p95_ms", "lat_p99_ms", "cpu_busy"]:
            x = g[m].dropna().to_numpy(float)
            if len(x) == 0:
                continue
            sd = x.std(ddof=1) if len(x) > 1 else np.nan
            half = stats.t.ppf(0.975, len(x) - 1) * sd / math.sqrt(len(x)) if len(x) > 1 else np.nan
            rows.append(dict(dbms=dbms, config=cfg, size=size, read_pct=rp, metric=m, n=len(x), mean=x.mean(),
                             sd=sd, cv_pct=100 * sd / x.mean() if x.mean() else np.nan, ci95_half=half,
                             median=float(np.median(x))))
    return pd.DataFrame(rows)


def overhead(df):
    rps = sorted(df.read_pct.unique())
    rows = []
    for dbms in sorted(df.dbms.unique()):
        for cfg in [c for c in ORDER.get(dbms, []) if c != BASE and c in set(df[df.dbms == dbms].config)]:
            for size in SIZES:
                for rp in rps:
                    for metric in ["tps", "lat_avg_ms", "lat_p95_ms", "lat_p99_ms", "cpu_busy"]:
                        b, t = vals(df, dbms, BASE, size, rp, metric), vals(df, dbms, cfg, size, rp, metric)
                        if len(b) < 2 or len(t) < 2:
                            continue
                        d = draws(df, dbms, cfg, size, rp, metric)
                        lo, hi = ci(d)
                        welch = stats.ttest_ind(t, b, equal_var=False).pvalue
                        try:
                            mwu = stats.mannwhitneyu(t, b, alternative="two-sided").pvalue
                        except ValueError:
                            mwu = np.nan
                        rows.append(dict(dbms=dbms, config=cfg, size=size, read_pct=rp, metric=metric,
                                         base_mean=b.mean(), cfg_mean=t.mean(), n_base=len(b), n_cfg=len(t),
                                         overhead=ov_from_means(t.mean(), b.mean(), metric), ci_lo=lo, ci_hi=hi,
                                         p_welch=welch, p_mwu=mwu, hedges_g=hedges_g(t, b)))
    out = pd.DataFrame(rows)
    if not out.empty:
        out["p_holm"] = np.nan
        for m in out.metric.unique():
            idx = out.metric == m
            out.loc[idx, "p_holm"] = holm(out.loc[idx, "p_welch"].to_numpy())
    return out


def scaling(df):
    rps = sorted(df.read_pct.unique())
    rows = []
    for dbms in sorted(df.dbms.unique()):
        for cfg in [c for c in ORDER.get(dbms, []) if c != BASE and c in set(df[df.dbms == dbms].config)]:
            for rp in rps:
                dl, ds = draws(df, dbms, cfg, "large", rp), draws(df, dbms, cfg, "small", rp)
                if dl is not None and ds is not None:
                    lo, hi = ci(dl - ds)
                    rows.append(dict(dbms=dbms, config=cfg, factor="size (large - small)",
                                     level=f"{rp}% reads", delta_pp=float(np.mean(dl - ds)), ci_lo=lo, ci_hi=hi))
            if len(rps) >= 2:
                wr, rd = rps[0], rps[-1]       # write-heavier minus read-heavier
                for size in SIZES:
                    dw, dr = draws(df, dbms, cfg, size, wr), draws(df, dbms, cfg, size, rd)
                    if dw is not None and dr is not None:
                        lo, hi = ci(dw - dr)
                        rows.append(dict(dbms=dbms, config=cfg, factor=f"mix ({wr}% - {rd}% reads)",
                                         level=size, delta_pp=float(np.mean(dw - dr)), ci_lo=lo, ci_hi=hi))
    return pd.DataFrame(rows)


def storage_table(path):
    if not Path(path).exists():
        return pd.DataFrame()
    s = pd.read_csv(path).drop_duplicates(["dbms", "config", "size"], keep="last")
    s["MiB"] = s.db_bytes / 2 ** 20
    base = s[s.config == BASE].set_index(["dbms", "size"]).db_bytes
    s["vs_plain_pct"] = [100 * (r.db_bytes / base[(r.dbms, r["size"])] - 1) if (r.dbms, r["size"]) in base.index else np.nan
                         for _, r in s.iterrows()]
    return s


def threat_tables(canary_path, expected_path):
    if not Path(canary_path).exists():
        return None, None
    obs = pd.read_csv(canary_path)
    obs = obs[obs.found.astype(str) != "NA"].copy()
    obs["found"] = obs.found.astype(int)
    exp = pd.read_csv(expected_path)
    merged = obs.merge(exp, on=["dbms", "config", "scenario", "canary"], how="left")
    merged["match"] = merged.found == merged.expected_found
    return obs, merged


# ----------------------------------------------------------------------------- hypotheses
def hypotheses(df, ov, merged):
    rps = sorted(df.read_pct.unique())
    rows = []

    def add(hid, rq, text, results):
        k = sum(1 for r in results if r)
        rows.append(dict(id=hid, rq=rq, statement=text, supported_cells=k, total_cells=len(results),
                         status=status(k, len(results))))

    def have(dbms, cfg):
        return cfg in set(df[df.dbms == dbms].config)

    r = []
    for dbms in ("pg", "maria"):
        if have(dbms, "luks"):
            for rp in rps:
                d = draws(df, dbms, "luks", "small", rp)
                if d is not None:
                    r.append(ci(d)[1] < THRESH_PP)
    add("H1.1", "RQ1", f"LUKS throughput overhead < {THRESH_PP:.0f} % when the data fit in RAM (95 % CI upper bound, both DBMSs, both mixes)", r)

    r = []
    if have("maria", "native"):
        for rp in rps:
            d = draws(df, "maria", "native", "small", rp)
            if d is not None:
                r.append(ci(d)[1] < THRESH_PP)
    add("H1.2", "RQ1", f"MariaDB native encryption throughput overhead < {THRESH_PP:.0f} % when the data fit in RAM", r)

    r = []
    if have("pg", "luks") and have("pg", "pgcrypto_pgp"):
        for size in SIZES:
            for rp in rps:
                a, b = draws(df, "pg", "pgcrypto_pgp", size, rp), draws(df, "pg", "luks", size, rp)
                if a is not None and b is not None:
                    r.append(ci(a - b)[0] > 0)
    add("H1.3", "RQ1", "Column-level (pgcrypto) overhead exceeds LUKS overhead in every cell (CI of the difference > 0)", r)

    r = []
    for dbms, cfg in (("pg", "luks"), ("maria", "luks"), ("maria", "native")):
        if have(dbms, cfg):
            for rp in rps:
                dl, ds = draws(df, dbms, cfg, "large", rp), draws(df, dbms, cfg, "small", rp)
                if dl is not None and ds is not None:
                    r.append(ci(dl - ds)[0] > 0)
    add("H2.1", "RQ2", "Disk- and DBMS-level overhead is larger for data bigger than RAM than for in-RAM data (CI of the difference > 0)", r)

    r = []
    if have("pg", "pgcrypto_pgp"):
        for rp in rps:
            dl, ds = draws(df, "pg", "pgcrypto_pgp", "large", rp), draws(df, "pg", "pgcrypto_pgp", "small", rp)
            if dl is not None and ds is not None:
                lo, hi = ci(dl - ds)
                r.append(lo > -EQUIV_PP and hi < EQUIV_PP)
    add("H2.2", "RQ2", f"Column-level overhead is size-independent: CI of (large - small) lies within +/-{EQUIV_PP:.0f} pp", r)

    r = []
    if len(rps) >= 2:
        for dbms, cfg in (("pg", "luks"), ("maria", "luks"), ("maria", "native")):
            if have(dbms, cfg):
                dw, dr = draws(df, dbms, cfg, "large", rps[0]), draws(df, dbms, cfg, "large", rps[-1])
                if dw is not None and dr is not None:
                    r.append(ci(dw - dr)[0] > 0)
    add("H2.3", "RQ2", "For data bigger than RAM, the write-heavier mix has a higher disk-/DBMS-level overhead than the read-heavier mix", r)

    r = [] if merged is None else list(merged.dropna(subset=["expected_found"]).match)
    add("H3.1", "RQ3", "Observed threat coverage equals the pre-registered prediction (threat/expected.csv), canary by canary", r)
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- LaTeX
def write_tex(path, body, synth):
    head = "% !!! SYNTHETIC TEST DATA - NOT RESULTS !!!\n" if synth else "% generated by lab/analysis/analyze.py - do not edit by hand\n"
    Path(path).write_text(head + body + "\n")


def tex_overhead(ov, rps):
    if ov.empty:
        return r"\textit{no data}"
    cols = [(s, rp) for s in SIZES for rp in rps]
    L = [r"\begin{tabular}{@{}ll" + "r" * len(cols) + r"@{}}", r"\toprule",
         r"System & Metric & " + " & ".join(rf"\multicolumn{{{len(rps)}}}{{c}}{{{'data fit in RAM' if s == 'small' else 'data $>$ RAM'}}}" for s in SIZES) + r" \\",
         r"\cmidrule(lr){3-" + str(2 + len(rps)) + r"}\cmidrule(lr){" + str(3 + len(rps)) + "-" + str(2 + 2 * len(rps)) + "}",
         r" & & " + " & ".join(f"{rp}\\% R" for _, rp in cols) + r" \\", r"\midrule"]
    for dbms in ("pg", "maria"):
        for cfg in [c for c in ORDER[dbms] if c != BASE]:
            for metric, label in (("tps", "TPS loss (\\%)"), ("lat_p95_ms", "p95 latency (+\\%)")):
                cells = []
                for s, rp in cols:
                    row = ov[(ov.dbms == dbms) & (ov.config == cfg) & (ov["size"] == s) & (ov.read_pct == rp) & (ov.metric == metric)]
                    if row.empty:
                        cells.append("--")
                        continue
                    r = row.iloc[0]
                    star = r"$^{*}$" if (not np.isnan(r.p_holm) and r.p_holm < 0.05) else ""
                    cells.append(f"{r.overhead:.1f}{star} [{r.ci_lo:.1f}, {r.ci_hi:.1f}]")
                if any(c != "--" for c in cells):
                    L.append(f"{esc(NAMES[(dbms, cfg)])} & {label} & " + " & ".join(cells) + r" \\")
        L.append(r"\midrule")
    L[-1] = r"\bottomrule"
    L.append(r"\end{tabular}")
    return "\n".join(L)


def tex_latency(desc):
    d = desc[desc.metric == "lat_p95_ms"]
    if d.empty:
        return r"\textit{no data}"
    rps = sorted(d.read_pct.unique())
    cols = [(s, rp) for s in SIZES for rp in rps]
    L = [r"\begin{tabular}{@{}l" + "r" * len(cols) + r"@{}}", r"\toprule",
         "System & " + " & ".join(rf"\multicolumn{{{len(rps)}}}{{c}}{{{'data fit in RAM' if s == 'small' else 'data $>$ RAM'}}}" for s in SIZES) + r" \\",
         r"\cmidrule(lr){2-" + str(1 + len(rps)) + r"}\cmidrule(lr){" + str(2 + len(rps)) + "-" + str(1 + 2 * len(rps)) + "}",
         " & " + " & ".join(f"{rp}\\% R" for _, rp in cols) + r" \\", r"\midrule"]
    for dbms in ("pg", "maria"):
        for cfg in ORDER[dbms]:
            cells = []
            for s, rp in cols:
                r = d[(d.dbms == dbms) & (d.config == cfg) & (d["size"] == s) & (d.read_pct == rp)]
                cells.append("--" if r.empty else f"{r.iloc[0]['mean']:.2f}\\,$\\pm$\\,{0 if np.isnan(r.iloc[0]['sd']) else r.iloc[0]['sd']:.2f}")
            if any(c != "--" for c in cells):
                L.append(f"{esc(NAMES[(dbms, cfg)])} & " + " & ".join(cells) + r" \\")
    L += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(L)


def tex_scaling(sc):
    if sc.empty:
        return r"\textit{no data}"
    # two stacked blocks of two columns, each cell "delta [95 % CI]" in percentage points (fits one IEEE column)
    blocks = [(r"large $-$ small data", "size (large - small)", ["50% reads", "90% reads"], [r"50\% reads", r"90\% reads"]),
              (r"50\% $-$ 90\% reads", "mix (50% - 90% reads)", ["small", "large"], ["small data", "large data"])]
    L = [r"\begin{tabular}{@{}lrr@{}}", r"\toprule"]
    for bi, (title, factor, levels, heads) in enumerate(blocks):
        if bi:
            L.append(r"\midrule")
        L += [rf"System & \multicolumn{{2}}{{c}}{{{title}}} \\", r"\cmidrule(lr){2-3}", " & " + " & ".join(heads) + r" \\", r"\midrule"]
        for dbms in ("pg", "maria"):
            for cfg in [c for c in ORDER[dbms] if c != BASE]:
                cells = []
                for level in levels:
                    g = sc[(sc.dbms == dbms) & (sc.config == cfg) & (sc.factor == factor) & (sc.level == level)]
                    cells.append("--" if g.empty else f"{g.iloc[0].delta_pp:.1f} [{g.iloc[0].ci_lo:.1f}, {g.iloc[0].ci_hi:.1f}]")
                if any(c != "--" for c in cells):
                    L.append(f"{esc(NAMES[(dbms, cfg)])} & " + " & ".join(cells) + r" \\")
    L += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(L)


def tex_storage(s):
    if s.empty:
        return r"\textit{no data}"
    L = [r"\begin{tabular}{@{}llrr@{}}", r"\toprule", r"System & Data & Size (MiB) & vs. plain (\%) \\", r"\midrule"]
    for dbms in ("pg", "maria"):
        for cfg in ORDER[dbms]:
            for size in SIZES:
                r = s[(s.dbms == dbms) & (s.config == cfg) & (s["size"] == size)]
                if not r.empty:
                    r = r.iloc[0]
                    L.append(f"{esc(NAMES[(dbms, cfg)])} & {size} & {r.MiB:.0f} & {(r.vs_plain_pct if abs(r.vs_plain_pct) >= 0.05 else 0.0):+.1f} \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(L)


def tex_threat(obs):
    if obs is None or obs.empty:
        return r"\textit{no data}"
    L = [r"\begin{tabular}{@{}l" + "c" * len(SCENARIOS) + r"@{}}", r"\toprule",
         "System & " + " & ".join(r"\shortstack{" + n.replace(" + ", " +\\\\ ").replace(" ", "\\\\ ", 1) + "}" if " " in n else n
                                  for _, n in SCENARIOS) + r" \\", r"\midrule"]
    for dbms in ("pg", "maria"):
        for cfg in ORDER[dbms]:
            cells = []
            for sc, _ in SCENARIOS:
                g = obs[(obs.dbms == dbms) & (obs.config == cfg) & (obs.scenario == sc)]
                if g.empty:
                    cells.append("--")
                    continue
                pii = int(g[g.canary == "pii"].found.max()) if (g.canary == "pii").any() else 1
                eml = int(g[g.canary == "email"].found.max()) if (g.canary == "email").any() else 1
                cells.append("N" if pii else ("P" if eml else "Y"))
            if any(c != "--" for c in cells):
                L.append(f"{esc(NAMES[(dbms, cfg)])} & " + " & ".join(cells) + r" \\")
    L += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(L)


def tex_hyp(h):
    if h.empty:
        return r"\textit{no data}"
    L = [r"\begin{tabular}{@{}lp{4.4cm}rl@{}}", r"\toprule", r"ID & Hypothesis & Cells & Verdict \\", r"\midrule"]
    for _, r in h.iterrows():
        verdict = {"SUPPORTED": "Supported", "PARTIALLY SUPPORTED": "Partial", "NOT SUPPORTED": "Not supp."}.get(r.status, r.status.title())
        L.append(f"{r.id} & {esc(r.statement)} & {r.supported_cells}/{r.total_cells} & {verdict} \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(L)


# ----------------------------------------------------------------------------- figures
def stamp(fig, synth):
    if synth:
        fig.text(0.5, 0.5, "SYNTHETIC TEST DATA - NOT RESULTS", color="red", alpha=0.35, fontsize=22,
                 ha="center", va="center", rotation=20)


def setup_style():
    plt.rcParams.update({"font.size": 7, "axes.titlesize": 8, "axes.labelsize": 7, "legend.fontsize": 6.5,
                         "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False})


def fig_overhead(ov, rps, path, synth):
    if ov.empty:   # every cell needs >= 2 repetitions; with fewer there is nothing to plot (incomplete data must warn, not crash)
        print("WARNING: no overhead rows (a cell needs >= 2 repetitions in both the baseline and the configuration); overhead figure skipped", file=sys.stderr)
        return
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.5), sharey=True)
    cells = [(s, rp) for s in SIZES for rp in rps]
    for ax, dbms in zip(axes, ("pg", "maria")):
        cfgs = [c for c in ORDER[dbms] if c != BASE]
        w = 0.8 / max(len(cfgs), 1)
        for i, cfg in enumerate(cfgs):
            v, lo, hi = [], [], []
            for s, rp in cells:
                r = ov[(ov.dbms == dbms) & (ov.config == cfg) & (ov["size"] == s) & (ov.read_pct == rp) & (ov.metric == "tps")]
                if r.empty:
                    v.append(0); lo.append(0); hi.append(0)
                else:
                    r = r.iloc[0]; v.append(r.overhead); lo.append(r.overhead - r.ci_lo); hi.append(r.ci_hi - r.overhead)
            x = np.arange(len(cells)) + (i - (len(cfgs) - 1) / 2) * w
            ax.bar(x, v, w, yerr=[lo, hi], capsize=1.5, color=PALETTE[i], label=NAMES[(dbms, cfg)], linewidth=0)
        ax.set_xticks(range(len(cells)))
        ax.set_xticklabels([f"{s}\n{rp}% reads" for s, rp in cells])
        ax.axhline(0, color="black", linewidth=0.5)
        ax.set_title(DBMS_NAME[dbms]); ax.legend(frameon=False)
    axes[0].set_ylabel("Throughput loss vs. plain (%)")
    stamp(fig, synth); fig.tight_layout(); fig.savefig(path); plt.close(fig)


def fig_latency(desc, rps, path, synth):
    d = desc[desc.metric == "lat_p95_ms"]
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.5), sharey=False)
    cells = [(s, rp) for s in SIZES for rp in rps]
    for ax, dbms in zip(axes, ("pg", "maria")):
        cfgs = ORDER[dbms]
        w = 0.8 / len(cfgs)
        for i, cfg in enumerate(cfgs):
            m, e = [], []
            for s, rp in cells:
                r = d[(d.dbms == dbms) & (d.config == cfg) & (d["size"] == s) & (d.read_pct == rp)]
                m.append(0 if r.empty else r.iloc[0]["mean"]); e.append(0 if r.empty or np.isnan(r.iloc[0]["sd"]) else r.iloc[0]["sd"])
            x = np.arange(len(cells)) + (i - (len(cfgs) - 1) / 2) * w
            ax.bar(x, m, w, yerr=e, capsize=1.5, color=(["#999999"] + PALETTE)[i], label=NAMES[(dbms, cfg)], linewidth=0)
        ax.set_xticks(range(len(cells)))
        ax.set_xticklabels([f"{s}\n{rp}% reads" for s, rp in cells])
        ax.set_title(DBMS_NAME[dbms]); ax.set_ylabel("p95 latency (ms), mean $\\pm$ SD"); ax.legend(frameon=False)
    stamp(fig, synth); fig.tight_layout(); fig.savefig(path); plt.close(fig)


def fig_cpu(desc, rps, path, synth):
    d = desc[desc.metric == "cpu_busy"]
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.4), sharey=True)
    cells = [(s, rp) for s in SIZES for rp in rps]
    for ax, dbms in zip(axes, ("pg", "maria")):
        cfgs = ORDER[dbms]; w = 0.8 / len(cfgs)
        for i, cfg in enumerate(cfgs):
            m = []
            for s, rp in cells:
                r = d[(d.dbms == dbms) & (d.config == cfg) & (d["size"] == s) & (d.read_pct == rp)]
                m.append(0 if r.empty else r.iloc[0]["mean"])
            x = np.arange(len(cells)) + (i - (len(cfgs) - 1) / 2) * w
            ax.bar(x, m, w, color=(["#999999"] + PALETTE)[i], label=NAMES[(dbms, cfg)], linewidth=0)
        ax.set_xticks(range(len(cells))); ax.set_xticklabels([f"{s}\n{rp}% reads" for s, rp in cells])
        ax.set_ylim(0, 130); ax.set_yticks(range(0, 101, 20))          # head-room: the legend must not lie on the bars
        ax.set_title(DBMS_NAME[dbms]); ax.legend(frameon=False, loc="upper center", ncol=3)
    axes[0].set_ylabel("Host CPU busy, user+sys (%)")
    stamp(fig, synth); fig.tight_layout(); fig.savefig(path); plt.close(fig)


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--storage", default=None)
    ap.add_argument("--canary", default=None)
    ap.add_argument("--expected", default="threat/expected.csv")
    ap.add_argument("--paper-dir", required=True)
    ap.add_argument("--allow-synthetic", action="store_true")
    a = ap.parse_args()

    paper = Path(a.paper_dir)
    gen, figs = paper / "generated", paper / "figures"
    tables = Path(a.runs).parent / "tables"
    for d in (gen, figs, tables):
        d.mkdir(parents=True, exist_ok=True)

    df, synth = load_runs(a.runs, a.allow_synthetic, a.paper_dir)
    setup_style()
    rps = sorted(df.read_pct.unique())

    reps = df.groupby(["dbms", "config", "size", "read_pct"]).size()
    for key, n in reps.items():
        if n < 5:
            print(f"WARNING: cell {key} has only {n} repetitions (the bonus needs >= 5)", file=sys.stderr)

    desc = descriptive(df); desc.to_csv(tables / "descriptive.csv", index=False)
    noisy = desc[(desc.metric == "tps") & (desc.cv_pct > 5)]
    for _, r in noisy.iterrows():
        print(f"WARNING: high variance (CV {r.cv_pct:.1f} %) in {r.dbms}/{r.config}/{r['size']}/{r.read_pct}% reads - discuss in threats to validity", file=sys.stderr)

    ov = overhead(df); ov.to_csv(tables / "overhead.csv", index=False)
    sc = scaling(df); sc.to_csv(tables / "scaling.csv", index=False)
    st = storage_table(a.storage) if a.storage else pd.DataFrame()
    if not st.empty:
        st.to_csv(tables / "storage.csv", index=False)
    obs, merged = (None, None)
    if a.canary:
        obs, merged = threat_tables(a.canary, a.expected)
        if merged is not None:
            merged.to_csv(tables / "threat_observed_vs_expected.csv", index=False)
            bad = merged[merged.match == False]  # noqa: E712
            for _, r in bad.iterrows():
                print(f"MISMATCH: {r.dbms}/{r.config}/{r.scenario}/{r.canary}: expected found={r.expected_found}, observed {r.found}", file=sys.stderr)
    hyp = hypotheses(df, ov, merged); hyp.to_csv(tables / "hypotheses.csv", index=False)

    write_tex(gen / "table_overhead.tex", tex_overhead(ov, rps), synth)
    write_tex(gen / "table_latency.tex", tex_latency(desc), synth)
    write_tex(gen / "table_scaling.tex", tex_scaling(sc), synth)
    write_tex(gen / "table_storage.tex", tex_storage(st), synth)
    write_tex(gen / "table_threat.tex", tex_threat(obs), synth)
    write_tex(gen / "table_hypotheses.tex", tex_hyp(hyp), synth)
    fig_overhead(ov, rps, figs / "fig_overhead_tps.pdf", synth)
    fig_latency(desc, rps, figs / "fig_latency_p95.pdf", synth)
    fig_cpu(desc, rps, figs / "fig_cpu.pdf", synth)

    print("\n== hypotheses ==")
    print(hyp[["id", "supported_cells", "total_cells", "status"]].to_string(index=False))
    print(f"\ntables : {tables}\nlatex  : {gen}\nfigures: {figs}")
    if synth:
        print("\n*** SYNTHETIC/SMOKE DATA: outputs are watermarked and are NOT results ***")


if __name__ == "__main__":
    main()
