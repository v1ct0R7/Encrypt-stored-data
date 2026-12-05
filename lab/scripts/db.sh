#!/usr/bin/env bash
# Library: start/stop the DBMS and talk to it. Source after common.sh.
# Containers use host networking (no NAT/docker-proxy overhead) and keep their data on the bind-mounted volume.
#
# T4A_RUNTIME=docker (default)  the published setup.
# T4A_RUNTIME=local             PostgreSQL from the host's packages (PGBIN), run as the OS user "postgres". It exists so the whole
#                               pipeline can be rehearsed on a machine without Docker (see `make rehearsal`). Same SQL, same workload,
#                               same scripts; only the plumbing differs. MariaDB is container-only.

T4A_RUNTIME="${T4A_RUNTIME:-docker}"
case "$T4A_RUNTIME" in
  docker)
    PGDATA_DIR=/var/lib/postgresql/data/pgdata   # set explicitly: identical layout for PostgreSQL 17 and 18 images
    PG_WORKLOAD=/bench/workload.sql              # bind-mounted into the container by pg_up
    PG_SCRATCH=/tmp                              # inside the container, i.e. NOT on the volume under test
    PG_CONN="" ;;                                # pgbench/psql use the container's unix socket
  local)
    PGBIN="${PGBIN:-$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V | tail -1)}"
    [ -x "${PGBIN:-/nonexistent}/postgres" ] || die "T4A_RUNTIME=local: PostgreSQL server binaries not found (set PGBIN=...)"
    id postgres >/dev/null 2>&1 || die "T4A_RUNTIME=local: the OS user 'postgres' does not exist"
    PGDATA_DIR="$T4A_MNT/pg/pgdata"
    PG_WORKLOAD="$T4A_ROOT/sql/pg_workload.sql"
    PG_SCRATCH=/var/tmp/t4a_pgscratch            # root file system, NOT on the volume under test (like /tmp in the container)
    PG_CONN="-h 127.0.0.1"
    mkdir -p "$PG_SCRATCH"; chown postgres: "$PG_SCRATCH" ;;
  *) die "T4A_RUNTIME must be docker or local" ;;
esac

# ---------------------------------------------------------------- PostgreSQL
PG_OPTS=(-c port="$PG_PORT" -c listen_addresses=127.0.0.1 -c shared_buffers="$PG_SHARED_BUFFERS"
         -c max_connections=200 -c log_statement=none -c track_io_timing=on)

pg_run() {   # run a command on the database host (inside the container / as user postgres). stdin is not forwarded.
  if [ "$T4A_RUNTIME" = local ]; then runuser -u postgres -- env PATH="$PGBIN:$PATH" "$@"
  else docker exec "$PG_CONTAINER" "$@"; fi
}

pgx() {      # psql as the superuser; stdin IS forwarded (psql < file.sql)
  if [ "$T4A_RUNTIME" = local ]; then
    # shellcheck disable=SC2086
    runuser -u postgres -- env PATH="$PGBIN:$PATH" psql -X -q -v ON_ERROR_STOP=1 -U postgres -p "$PG_PORT" $PG_CONN "$@"
  else
    docker exec -i "$PG_CONTAINER" psql -X -q -v ON_ERROR_STOP=1 -U postgres -p "$PG_PORT" "$@"
  fi
}

pg_fetch() { # copy a path from the database host to this machine:  pg_fetch <src> <dst>
  if [ "$T4A_RUNTIME" = local ]; then cp -a "$1" "$2"; else docker cp "$PG_CONTAINER:$1" "$2"; fi
}

pg_logs() {
  if [ "$T4A_RUNTIME" = local ]; then tail -40 "$T4A_MNT/pg/server.log" 2>/dev/null || true
  else docker logs --tail 40 "$PG_CONTAINER" 2>&1 || true; fi
}

pg_wait() {   # TCP check on purpose: the temporary init server of the image only listens on a unix socket
  local i
  for i in $(seq 1 90); do
    pg_run pg_isready -q -h 127.0.0.1 -p "$PG_PORT" -U postgres && return 0
    sleep 1
  done
  pg_logs >&2
  die "PostgreSQL did not become ready"
}

pg_down() {   # stop without ceremony (the container is killed; locally: fast shutdown)
  if [ "$T4A_RUNTIME" = local ]; then pg_run pg_ctl -D "$PGDATA_DIR" -m fast stop >/dev/null 2>&1 || true
  else docker rm -f "$PG_CONTAINER" >/dev/null 2>&1 || true; fi
}

pg_stop() {   # CLEAN shutdown: everything is flushed to disk (needed before the "stolen disk" scan)
  if [ "$T4A_RUNTIME" != local ]; then
    docker exec "$PG_CONTAINER" pg_ctl stop -m fast -D "$PGDATA_DIR" >/dev/null 2>&1 || true
  fi
  pg_down
}

pg_restart() { # used before every measured run (cold start of the DBMS process; the OS cache is dropped separately)
  if [ "$T4A_RUNTIME" = local ]; then
    pg_run pg_ctl -D "$PGDATA_DIR" -l "$T4A_MNT/pg/server.log" -m fast -w restart >/dev/null
  else
    docker restart -t 60 "$PG_CONTAINER" >/dev/null
  fi
}

pg_up() {   # $1 = config (none|luks|pgcrypto_pgp) - encryption itself is outside the DBMS (LUKS) or in SQL (pgcrypto)
  ensure_secrets
  pg_down
  mkdir -p "$T4A_MNT/pg"
  if [ "$T4A_RUNTIME" = local ]; then
    chown postgres: "$T4A_MNT/pg"
    [ -f "$PGDATA_DIR/PG_VERSION" ] || pg_run initdb -D "$PGDATA_DIR" -U postgres -A trust -E UTF8 --locale=C.UTF-8 >/dev/null
    # shellcheck disable=SC2086
    pg_run pg_ctl -D "$PGDATA_DIR" -l "$T4A_MNT/pg/server.log" -w start \
      -o "${PG_OPTS[*]} -c unix_socket_directories=$PG_SCRATCH $PG_EXTRA" >/dev/null
  else
    # shellcheck disable=SC2086
    docker run -d --name "$PG_CONTAINER" --network host \
      -e POSTGRES_PASSWORD="$(cat "$SECRETS/db_password")" \
      -e PGDATA="$PGDATA_DIR" \
      -v "$T4A_MNT/pg:/var/lib/postgresql/data" \
      -v "$T4A_ROOT/sql/pg_workload.sql:/bench/workload.sql:ro" \
      "$PG_IMAGE" postgres "${PG_OPTS[@]}" $PG_EXTRA >/dev/null
  fi
  pg_wait
  pg_run postgres --version > "$RESULTS_DIR/version_pg.txt"
}

# ---------------------------------------------------------------- MariaDB (container only)
mx() { docker exec -i "$MARIA_CONTAINER" mariadb -uroot -p"$(cat "$SECRETS/db_password")" -h127.0.0.1 -P"$MARIA_PORT" "$@"; }

maria_wait() {
  local i
  for i in $(seq 1 120); do
    docker exec "$MARIA_CONTAINER" mariadb-admin ping --silent -uroot -p"$(cat "$SECRETS/db_password")" \
      -h127.0.0.1 -P"$MARIA_PORT" >/dev/null 2>&1 && return 0
    sleep 1
  done
  docker logs --tail 60 "$MARIA_CONTAINER" >&2 || true
  die "MariaDB did not become ready"
}

maria_down() { docker rm -f "$MARIA_CONTAINER" >/dev/null 2>&1 || true; }

maria_up() {   # $1 = config (none|luks|native)
  local cfg="$1"; ensure_secrets
  [ "$T4A_RUNTIME" = docker ] || die "MariaDB needs T4A_RUNTIME=docker"
  maria_down
  mkdir -p "$T4A_MNT/maria"
  local extra=() mounts=()
  if [ "$cfg" = "native" ]; then
    # DBMS-level encryption: InnoDB tablespaces + redo log encrypted with keys from a key file.
    # NOTE: file_key_management keeps the key on the same host as the data (acceptable for a lab, not for production).
    mounts+=(-v "$SECRETS/maria_keys.txt:/etc/mysql/encryption/keyfile:ro")
    extra+=(--plugin-load-add=file_key_management
            --file-key-management-filename=/etc/mysql/encryption/keyfile
            --innodb-encrypt-tables=FORCE --innodb-encrypt-log=ON --innodb-encryption-threads=4)
  fi
  docker run -d --name "$MARIA_CONTAINER" --network host \
    -e MARIADB_ROOT_PASSWORD="$(cat "$SECRETS/db_password")" \
    -v "$T4A_MNT/maria:/var/lib/mysql" "${mounts[@]}" \
    "$MARIADB_IMAGE" --port="$MARIA_PORT" --bind-address=127.0.0.1 \
      --innodb-buffer-pool-size="$MARIA_BUFFER_POOL" --max-connections=200 "${extra[@]}" >/dev/null
  maria_wait
  docker exec "$MARIA_CONTAINER" mariadbd --version > "$RESULTS_DIR/version_maria.txt" 2>&1 || true
}
