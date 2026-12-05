-- T4-A OLTP workload for pgbench (needs pgbench >= 12 for \if).
-- Variables passed with -D:  rows (table size)   read_pct (share of reads in %, the rest are single-row updates)
-- Every statement is its own transaction (autocommit) and is fsync'ed on commit: the write path is really exercised.
\set id random(1, :rows)
\set r random(1, 100)
\set delta random(-5000, 5000)
\if :r <= :read_pct
SELECT app_read(:id);
\else
SELECT app_write(:id, :delta);
\endif
