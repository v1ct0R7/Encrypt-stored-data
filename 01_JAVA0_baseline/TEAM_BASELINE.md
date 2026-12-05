# Team T4 — shared baseline (draft proposed by group T4-A)

*Topic 4: Protecting data and credentials of database systems.* Groups: **T4-A** (encryption at rest, "Measure"), **T4-B** (encrypted/authenticated connections and driver defaults), **T4-C** (secrets out of source code).
Agree on this file in **Week 0**, commit it to all three private repositories, and change it only by common decision. Fill in the `?` and tick the boxes.

## 1. Software (pinned by image digest — never by tag alone)

| Component | Proposal | Pinned digest (fill in after `make pin`) |
|---|---|---|
| Host OS of the VM | Ubuntu LTS (T4-A's VM: Ubuntu 26.04.1 LTS, kernel 7.0.0-43-generic) | — |
| PostgreSQL | `postgres:17` (Docker official image; T4-A ran PostgreSQL 17.12, Debian 17.12-1.pgdg13+1) | `sha256:0d938e975177bef9f1f61f3f9dbcf2e0aa0a139568f66d3415ed8892eb97f6ac` |
| MariaDB (MySQL family) | `mariadb:11.4` (LTS) | `sha256:?` |
| Load generators | `pgbench` (shipped with PostgreSQL), `sysbench` (Ubuntu package, version recorded in `results/env.txt`) | — |
| Docker networking | `--network host` (no NAT overhead) | — |

☐ T4-A agrees ☐ T4-B agrees ☐ T4-C agrees

## 2. Reference VM

2 vCPU, 2 GB RAM, one dedicated empty virtual disk (e.g. `/dev/vdb`, 30 GB) for data, AES-NI exposed to the guest. Each group may use its own hardware, but must record it in `results/env.txt`; numbers from different machines are **not** pooled unless the machine is stated.
T4-A's actual VM (from its `env.txt`): 2 vCPU, 2 GB RAM assigned (1642 MB visible to the guest), 2 GB swap, data disk `/dev/sdb` (about 30 GB), AES-NI present, Docker 29.1.3, cryptsetup 2.8.4.

## 3. Common data set (synthetic only — no real data, ever)

Table `customer(id, name, email, pii, balance, notes)`; `pii` = synthetic "sensitive" value `SYN-<20 hex>`; `email` = `userN@example.invalid`.
Sizes: **small** 200 000 rows (fits in RAM), **large** 12 000 000 rows (> 2× RAM). Canary strings: `CANARY-PII-…` and `canary-email-…@example.invalid` in row 1.
Fake secrets share one naming convention so that T4-C's detectors can be tuned on them: prefixes `CANARY-`, `SYN-`, domain `.invalid`.

## 4. Common workload

Point read / point update, autocommit, 16 clients, mixes 90 % and 50 % reads, 30 s warm-up + 120 s measurement, 5 repetitions, seeded random run order (`SEED=20261116`). Scripts: `lab/sql/pg_workload.sql`, `lab/sql/t4a_mix.lua`.
T4-B and T4-C may reuse the same data set and the same containers.

## 5. Client drivers and ORMs (at least three languages — to be agreed with T4-B, who needs them most)

| Language | Driver / ORM proposal | Version (pin!) |
|---|---|---|
| Python | psycopg 3 · SQLAlchemy · PyMySQL / mariadb connector | ? |
| Java | PostgreSQL JDBC (pgjdbc) · MariaDB Connector/J · Hibernate | ? |
| Node.js | node-postgres (`pg`) · `mysql2` or `mariadb` · an ORM of your choice | ? |

## 6. What each group gives to the others

| From | To | What | When |
|---|---|---|---|
| T4-A | T4-B, T4-C | raw data: `runs.csv`, `storage.csv`, `threat_canary.csv`, `env.txt` (CSV, columns documented in `lab/scripts/record_run.py`) | at the **Demo** (end of Week 2) |
| T4-A | T4-B | baseline cost of the storage layer; ciphertext vs. plaintext sizes | Demo |
| T4-A | T4-C | the places where our lab keeps keys: `lab/secrets/*` (git-ignored), `ALTER DATABASE … SET app.enc_key` (key next to data), MariaDB key file — useful as seeded fake secrets for detector tests | Demo |
| T4-B | T4-A | share of drivers that verify server certificates by default; TLS cost per request | Week 3 |
| T4-C | T4-A | detector results on our lab repository (does it find the key patterns above?) | Week 3 |
| all | all | one **joint section/appendix** (required for the team-integration bonus point) | Week 4 |

Until the Demo, T4-B and T4-C collect the minimum data they need themselves, so nobody waits.

## 7. Contacts and meeting log

| Group | Members | Contact | Repository (private) |
|---|---|---|---|
| T4-A | ? | ? | ? |
| T4-B | ? | ? | ? |
| T4-C | ? | ? | ? |

Meeting 1 (Week 0): … Meeting 2 (Demo): … Meeting 3 (Week 3, joint section): …
