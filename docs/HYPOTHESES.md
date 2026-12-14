# Pre-registration: research questions, hypotheses and analysis plan (T4-A)

**Commit this file to Git BEFORE the full measurement matrix (120 runs).** The Git history is the proof that the thresholds below were fixed before those data existed. The 12 Demo runs (PostgreSQL, small data, run by hand in Week 2) were measured before this commit; they are reported as Demo data and are not part of the matrix, so the pre-registration claim covers the full matrix only.
The code that evaluates them is `lab/analysis/analyze.py` (function `hypotheses`); it applies the rules mechanically. Changing a threshold after seeing data is not allowed; if you must change one, write the change and the reason into the paper.

| Date committed | By | Commit hash |
|---|---|---|
| 2026-12-05 16:43 UTC | Elvis Murati | 53a347449ad729b169f0fc7fd431d8eebb3b6f49 |

## Research questions

* **RQ1** What is the throughput and latency overhead of disk-level (LUKS), DBMS-level (MariaDB data-at-rest encryption) and column-level (pgcrypto) encryption?
* **RQ2** How does the overhead scale with data size (in RAM vs. larger than RAM) and with the read/write mix (90 % vs. 50 % reads)?
* **RQ3** Which threats (stolen disk, backup leak, privileged DBA) does each option really address?

## Definitions

* **Cell** = (DBMS, data size, read share). Each configuration has **n = 5** repetitions per cell (bonus minimum).
* **Baseline** of a DBMS = the same DBMS with config `none`. Overheads are never computed across different DBMSs.
* **Throughput overhead** = `(1 − mean TPS_config / mean TPS_baseline) · 100` (% loss). **Latency overhead** = `(mean_config / mean_baseline − 1) · 100` (% increase). **CPU overhead** = difference in percentage points of host CPU (user+system).
* **95 % CI** = percentile bootstrap, 10 000 resamples of the repetitions, fixed seed. Tests: Welch t-test, Mann–Whitney U; effect size Hedges' g; **Holm** adjustment within each metric.
* **pp** = percentage points.

## Hypotheses and decision rules

| ID | RQ | Statement | Rule (all cells must satisfy it for "SUPPORTED") | Why we expect it |
|---|---|---|---|---|
| H1.1 | RQ1 | LUKS throughput overhead is < 10 % when the data fit in RAM | upper 95 % CI bound < 10 %, PG and MariaDB, both mixes | warm cache: reads do not reach the block layer; only WAL/redo fsync and checkpoints do |
| H1.2 | RQ1 | MariaDB native encryption overhead is < 10 % when the data fit in RAM | upper bound < 10 %, both mixes | pages are decrypted when read from disk into the buffer pool, not on every access |
| H1.3 | RQ1 | pgcrypto overhead > LUKS overhead | CI of the difference (pgcrypto − LUKS) > 0 in all 4 cells | the cipher and per-call key derivation run in SQL for each row touched |
| H2.1 | RQ2 | Disk-/DBMS-level overhead is larger for data > RAM than for in-RAM data | CI of (large − small) > 0 for LUKS(PG), LUKS(MariaDB), native(MariaDB), both mixes | only then does every read and write pass the cipher |
| H2.2 | RQ2 | pgcrypto overhead is size-independent | CI of (large − small) inside ±5 pp for both mixes | cost is CPU per row, not per I/O |
| H2.3 | RQ2 | For data > RAM the write-heavier mix has a higher disk-/DBMS-level overhead | CI of (50 % reads − 90 % reads) > 0 on the large data | writes must encrypt dirty pages and the log; fsync path |
| H3.1 | RQ3 | Observed threat coverage equals the prediction | every canary observation equals `lab/threat/expected.csv` | see `docs/THREAT_MAP.md` |

Verdicts: SUPPORTED (all cells), PARTIALLY SUPPORTED (some), NOT SUPPORTED (none), NO DATA (e.g. config not run).
A **NOT SUPPORTED** hypothesis is a legitimate result and must be reported as such, with a discussion of why.

## Planned deviations and what we will report

* Cells with CV > 5 % of TPS are flagged by the analysis; we report them and discuss the cause. We do **not** drop runs after seeing them. Re-runs are only allowed for documented infrastructure failures (e.g. disk full, container crash), and the failed run stays in `results/raw`.
* If the VM does not expose AES-NI, this is reported as a limitation, and (if feasible) a second hardware setting is added as an extra, not as a replacement.
* Demo data (12 manual runs, PostgreSQL, small data, Week 2) are archived in `results_demo_week2/` (committed with this file) and are **not** mixed into the final matrix.

---
*Editorial note added after the measurements (14 December 2026). Nothing above this line was changed after commit `53a3474`; no threshold was modified. The 12 preliminary manual runs mentioned above are now stored in `lab/preliminary_runs/` (they were archived under another folder name when this file was written). They are not used in any table or figure.*

