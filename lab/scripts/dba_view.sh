#!/usr/bin/env bash
# Live RQ3 illustration (~30 s; not part of the measurements). Builds a tiny THROW-AWAY pgcrypto database on its own small image file
# (never touches the benchmark disk, writes nothing into results/, uses only synthetic data) and shows what a
# privileged DBA sees:  (1) the encrypted column  (2) plaintext through app_read()  (3) the key itself, next to the data.
#   usage:  sudo scripts/dba_view.sh          (do not run it while a matrix/threat run is using the volume)
export SMOKE=1                                   # tiny data set (20 000 rows) and results/smoke only
source "$(dirname "$0")/common.sh"; source "$T4A_ROOT/scripts/db.sh"
need_root; ensure_secrets
export T4A_DEVICE="" T4A_IMG="${T4A_IMG%.img}_demo.img" T4A_IMG_GB=2 T4A_SCRUB=1
cleanup() { pg_down; "$T4A_ROOT/scripts/volume.sh" down plain >/dev/null 2>&1 || true; }
trap cleanup EXIT

pg_down
"$T4A_ROOT/scripts/volume.sh" up plain >/dev/null
pg_up pgcrypto_pgp
"$T4A_ROOT/scripts/load_pg.sh" pgcrypto_pgp small >/dev/null 2>&1

echo; echo "### 1) What the DBA sees in the encrypted column (row 1):  SELECT pii"
pgx -d bench_small -c "SELECT id, email, left(encode(pii,'hex'), 40) || '...' AS pii_ciphertext FROM customer WHERE id = 1"
echo "### 2) The same row through the application function:  SELECT app_read(1)"
pgx -d bench_small -c "SELECT app_read(1) AS plaintext"
echo "### 3) Where does the key live?  (a database setting, i.e. next to the data)"
pgx -d bench_small -c "SELECT unnest(setconfig) AS database_setting FROM pg_db_role_setting WHERE setdatabase = (SELECT oid FROM pg_database WHERE datname = 'bench_small')"
echo; echo "=> pgcrypto protects the column on a stolen disk / dump, NOT against a privileged DBA when the key is kept in the database."
