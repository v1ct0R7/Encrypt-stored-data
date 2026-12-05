#!/usr/bin/env bash
# Load synthetic data into the running MariaDB container.
# usage: load_maria.sh <none|luks|native> [small] [large]      (default: both sizes)
source "$(dirname "$0")/common.sh"; source "$T4A_ROOT/scripts/db.sh"
cfg="${1:?config}"; shift || true
sizes="${*:-small large}"
ensure_secrets
PW="$(cat "$SECRETS/db_password")"
STORAGE="$RESULTS_DIR/storage.csv"
[ -f "$STORAGE" ] || echo "dbms,config,size,rows,db_bytes,data_origin" > "$STORAGE"

for size in $sizes; do
  db="bench_$size"; rows="$(rows_for "$size")"
  log "MariaDB load: config=$cfg size=$size rows=$rows"
  mx -e "DROP DATABASE IF EXISTS $db; CREATE DATABASE $db;
         CREATE USER IF NOT EXISTS 'bench'@'%' IDENTIFIED BY '$PW';
         GRANT ALL ON $db.* TO 'bench'@'%'; FLUSH PRIVILEGES;"
  mx "$db" < "$T4A_ROOT/sql/maria_schema.sql"

  chunk=250000; a=1
  while [ "$a" -le "$rows" ]; do
    b=$(( a + chunk - 1 )); [ "$b" -gt "$rows" ] && b="$rows"
    # seq_<from>_to_<to> = built-in Sequence engine (like generate_series)
    { mx "$db" -e "INSERT INTO customer
        SELECT seq, CONCAT('name-',seq), CONCAT('user',seq,'@example.invalid'),
               CONCAT('SYN-',SUBSTRING(MD5(seq),1,20)), 1000, REPEAT('n',200)
        FROM seq_${a}_to_${b}" && log "  $db: rows $a-$b of $rows inserted"; } &
    while [ "$(jobs -rp | wc -l)" -ge "$LOAD_PARALLEL" ]; do sleep 0.2; done
    a=$(( b + 1 ))
  done
  wait
  n="$(mx "$db" -N -B -e 'SELECT COUNT(*) FROM customer')"
  [ "$n" = "$rows" ] || die "expected $rows rows in $db, found $n (a load job failed)"

  mx "$db" -e "UPDATE customer SET email='$CANARY_EMAIL', pii='$CANARY_PII' WHERE id=1; ANALYZE TABLE customer;"
  bytes="$(mx -N -B -e "SELECT COALESCE(SUM(data_length+index_length),0) FROM information_schema.tables WHERE table_schema='$db'")"
  echo "maria,$cfg,$size,$rows,$bytes,$DATA_ORIGIN" >> "$STORAGE"
  log "loaded $db: $rows rows, $bytes bytes"
done

# Validity guard: is encryption really on (native) / really off (none, luks)?
mx -N -B -e "SELECT name, encryption_scheme FROM information_schema.innodb_tablespaces_encryption WHERE name LIKE 'bench%'" \
  > "$RESULTS_DIR/maria_encryption_status_${cfg}.txt" 2>/dev/null || true
enc="$(wc -l < "$RESULTS_DIR/maria_encryption_status_${cfg}.txt")"
if [ "$cfg" = "native" ]; then
  [ "$enc" -gt 0 ] || die "config=native but no encrypted tablespace found: encryption is NOT active, results would be invalid"
else
  [ "$enc" -eq 0 ] || die "config=$cfg but $enc encrypted tablespaces found: baseline is contaminated"
fi
mx -N -B -e "SHOW VARIABLES" > "$RESULTS_DIR/maria_variables_${cfg}.txt"
