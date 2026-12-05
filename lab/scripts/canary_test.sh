#!/usr/bin/env bash
# RQ3 evidence: which threat does each encryption option really stop?
# Two synthetic canary strings were planted in row id=1: one in the sensitive column (pii), one in a column that is
# never encrypted (email). A scenario "exposes" a canary if the string can be found in what the attacker obtains.
#
#   canary_test.sh online  <pg|maria> <config>   DB is running: privileged DBA, logical and physical backup
#   canary_test.sh offline <pg|maria> <config>   DB stopped, volume closed: attacker holds the raw disk ("stolen disk")
#
# Output: results/threat_canary.csv  (dbms,config,scenario,canary,found,detail,data_origin). found=1 means EXPOSED.
# Everything runs on our own throw-away lab with synthetic data; there is no attack tooling, only reads of our own disk/backups.
source "$(dirname "$0")/common.sh"; source "$T4A_ROOT/scripts/db.sh"
phase="${1:?online|offline}"; dbms="${2:?pg|maria}"; cfg="${3:?config}"
OUT="$RESULTS_DIR/threat_canary.csv"
[ -f "$OUT" ] || echo "dbms,config,scenario,canary,found,detail,data_origin" > "$OUT"
TMP="$RESULTS_DIR/tmp_backup"; mkdir -p "$TMP"

emit() { echo "$dbms,$cfg,$1,$2,$3,${4//,/;},$DATA_ORIGIN" >> "$OUT"; }   # scenario canary found detail (no commas: CSV!)
flag() { if [ "${1:-0}" -gt 0 ]; then echo 1; else echo 0; fi; }

count_stream() { printf '%s' "$2" | LC_ALL=C grep -a -c -F -- "$1" || true; }          # needle, text
count_path() {                                                                         # needle, file-or-dir (raw disks too)
  # Chunked byte scanner, NOT grep: a mostly-zero raw disk is one giant "line" and grep fails with "memory exhausted",
  # which would be read as "not found" (a false negative). scan_needle.py exits non-zero on any read problem; set -e then stops the test.
  [ -e "$2" ] || die "scan target '$2' does not exist - refusing to report 'not found' (that would be a false negative)"
  python3 "$T4A_ROOT/scripts/scan_needle.py" "$1" "$2"
}
check_both() {   # scenario, detail, kind(stream|path), subject
  local p e
  if [ "$3" = stream ]; then p="$(count_stream "$CANARY_PII" "$4")"; e="$(count_stream "$CANARY_EMAIL" "$4")"
  else p="$(count_path "$CANARY_PII" "$4")"; e="$(count_path "$CANARY_EMAIL" "$4")"; fi
  emit "$1" pii   "$(flag "${p:-0}")" "$2"
  emit "$1" email "$(flag "${e:-0}")" "$2"
}

online_pg() {
  # shellcheck disable=SC2086
  check_both dba_direct_select "SELECT pii as superuser" stream \
    "$(pgx -d bench_small -At -c 'SELECT pii, email FROM customer WHERE id = 1')"
  check_both dba_server_side_key "SELECT app_read(1) as superuser (key kept in the database)" stream \
    "$(pgx -d bench_small -At -c 'SELECT app_read(1), email FROM customer WHERE id = 1')"

  pg_run pg_dump -U postgres -p "$PG_PORT" $PG_CONN -d bench_small -t customer > "$TMP/pg_dump.sql"
  check_both logical_backup "pg_dump of table customer, stored outside the volume" path "$TMP/pg_dump.sql"

  pg_run bash -c "rm -rf '$PG_SCRATCH/pgbk'"
  pg_run pg_basebackup -U postgres -p "$PG_PORT" $PG_CONN -D "$PG_SCRATCH/pgbk" -Fp -X fetch
  rm -rf "$TMP/pgbk"; pg_fetch "$PG_SCRATCH/pgbk" "$TMP/pgbk"
  pg_run bash -c "rm -rf '$PG_SCRATCH/pgbk'"
  check_both physical_backup "pg_basebackup copy stored outside the volume" path "$TMP/pgbk"
}

online_maria() {
  local pw; pw="$(cat "$SECRETS/db_password")"
  check_both dba_direct_select "SELECT pii as root" stream \
    "$(mx bench_small -N -B -e 'SELECT pii, email FROM customer WHERE id = 1')"

  docker exec "$MARIA_CONTAINER" mariadb-dump -uroot -p"$pw" -h127.0.0.1 -P"$MARIA_PORT" bench_small customer > "$TMP/maria_dump.sql"
  check_both logical_backup "mariadb-dump of table customer, stored outside the volume" path "$TMP/maria_dump.sql"

  # Physical backup: best effort. If the tool is missing or fails, the detail column says so and the cell stays out of the table.
  docker exec "$MARIA_CONTAINER" rm -rf /tmp/mbk
  # No encryption options here: during --backup, mariadb-backup asks the running server which encryption plugin and parameters
  # it uses and loads them itself. Passing --plugin-load-add / --file-key-management-* is an error ("unknown variable").
  local blog="$RESULTS_DIR/mariabackup_${cfg}.log"      # kept (not in $TMP): evidence if the backup fails
  if docker exec "$MARIA_CONTAINER" mariadb-backup --backup --target-dir=/tmp/mbk --user=root --password="$pw" \
        --host=127.0.0.1 --port="$MARIA_PORT" >"$blog" 2>&1; then
    rm -rf "$TMP/mbk"; docker cp "$MARIA_CONTAINER:/tmp/mbk" "$TMP/mbk"
    check_both physical_backup "mariadb-backup copy stored outside the volume" path "$TMP/mbk"
  else
    emit physical_backup pii   NA "mariadb-backup failed: $(tail -n 1 "$blog" | cut -c1-160)"
    emit physical_backup email NA "mariadb-backup failed (see mariabackup_${cfg}.log)"
  fi
}

case "$phase" in
  online)  if [ "$dbms" = pg ]; then online_pg; else online_maria; fi ;;
  offline) check_both stolen_disk "raw $(raw_target) scanned with the volume closed (no key)" path "$(raw_target)" ;;
  *) die "phase must be online or offline" ;;
esac
rm -rf "$TMP"
