#!/usr/bin/env bash
# Load synthetic data into the running PostgreSQL container.
# usage: load_pg.sh <none|luks|pgcrypto_pgp> [small] [large]      (default: both sizes)
source "$(dirname "$0")/common.sh"; source "$T4A_ROOT/scripts/db.sh"
cfg="${1:?config}"; shift || true
sizes="${*:-small large}"
ensure_secrets
KEY="$(cat "$SECRETS/pgcrypto.key")"
STORAGE="$RESULTS_DIR/storage.csv"
[ -f "$STORAGE" ] || echo "dbms,config,size,rows,db_bytes,data_origin" > "$STORAGE"

for size in $sizes; do
  db="bench_$size"; rows="$(rows_for "$size")"
  log "PostgreSQL load: config=$cfg size=$size rows=$rows"
  pgx -d postgres -c "DROP DATABASE IF EXISTS $db" -c "CREATE DATABASE $db"

  if [ "$cfg" = "pgcrypto_pgp" ]; then
    pgx -d postgres -c "ALTER DATABASE $db SET app.enc_key = '$KEY'"
    schema="pg_schema_pgcrypto.sql"
    pii="pgp_sym_encrypt('SYN-'||substr(md5(g::text),1,20), current_setting('app.enc_key'))"
  else
    schema="pg_schema_plain.sql"
    pii="'SYN-'||substr(md5(g::text),1,20)"
  fi
  pgx -d "$db" < "$T4A_ROOT/sql/$schema"

  chunk=250000; a=1
  while [ "$a" -le "$rows" ]; do
    b=$(( a + chunk - 1 )); [ "$b" -gt "$rows" ] && b="$rows"
    { pgx -d "$db" -c "INSERT INTO customer
        SELECT g, 'name-'||g, 'user'||g||'@example.invalid', $pii, 1000, repeat('n',200)
        FROM generate_series($a,$b) g" && log "  $db: rows $a-$b of $rows inserted"; } &
    while [ "$(jobs -rp | wc -l)" -ge "$LOAD_PARALLEL" ]; do sleep 0.2; done
    a=$(( b + 1 ))
  done
  wait
  n="$(pgx -d "$db" -At -c 'SELECT count(*) FROM customer')"
  [ "$n" = "$rows" ] || die "expected $rows rows in $db, found $n (a load job failed)"

  # Canary row: one synthetic secret in the sensitive column, one in a column that is never encrypted.
  if [ "$cfg" = "pgcrypto_pgp" ]; then
    pgx -d "$db" -c "UPDATE customer SET email='$CANARY_EMAIL', pii=pgp_sym_encrypt('$CANARY_PII', current_setting('app.enc_key')) WHERE id=1"
  else
    pgx -d "$db" -c "UPDATE customer SET email='$CANARY_EMAIL', pii='$CANARY_PII' WHERE id=1"
  fi
  [ "$(pgx -d "$db" -At -c 'SELECT app_read(1)')" = "$CANARY_PII" ] || die "round-trip check failed (app_read(1))"

  pgx -d "$db" -c "VACUUM (ANALYZE) customer" -c "CHECKPOINT"
  bytes="$(pgx -d "$db" -At -c "SELECT pg_database_size('$db')")"
  echo "pg,$cfg,$size,$rows,$bytes,$DATA_ORIGIN" >> "$STORAGE"
  log "loaded $db: $rows rows, $bytes bytes"
done

# Dump non-default settings: proof of what was really configured.
pgx -d postgres -At -c "SELECT name||' = '||setting FROM pg_settings WHERE source <> 'default' ORDER BY name" \
  > "$RESULTS_DIR/pg_settings_${cfg}.txt"
