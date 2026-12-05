#!/usr/bin/env bash
# One measured PostgreSQL run (cold caches -> warm-up -> measured interval).
# usage: run_pg.sh <config> <small|large> <read_pct> <rep>
source "$(dirname "$0")/common.sh"; source "$T4A_ROOT/scripts/db.sh"
cfg="$1"; size="$2"; rp="$3"; rep="$4"
id="pg_${cfg}_${size}_r${rp}_rep${rep}"
if run_done "$id"; then log "skip $id (already recorded)"; exit 0; fi
db="bench_$size"; rows="$(rows_for "$size")"
work="$RESULTS_DIR/raw/$id"; mkdir -p "$work/txlogs"

drop_caches
pg_restart
pg_wait
pg_run bash -c "rm -rf '$PG_SCRATCH/pgb' && mkdir -p '$PG_SCRATCH/pgb'"

bench() {   # $1 = seconds, rest = extra pgbench args. stdin stays untouched.
  local secs="$1"; shift
  # shellcheck disable=SC2086
  pg_run pgbench -n -f "$PG_WORKLOAD" -D rows="$rows" -D read_pct="$rp" \
    -c "$CLIENTS" -j "$THREADS" -T "$secs" -U postgres -p "$PG_PORT" $PG_CONN "$@" "$db"
}

log "warm-up   $id (${WARMUP_S}s)"
bench "$WARMUP_S" > "$work/warmup.out" 2>&1 || { tail -5 "$work/warmup.out" >&2; die "pgbench failed in the warm-up of $id (full output: $work/warmup.out)"; }

log "measuring $id (${DURATION_S}s)"
vmstat -n 1 $(( DURATION_S + 1 )) > "$work/vmstat.log" &
vm=$!
bench "$DURATION_S" -P 10 -l --log-prefix="$PG_SCRATCH/pgb/tx" > "$work/pgbench.out" 2>&1 || { kill "$vm" 2>/dev/null || true; tail -5 "$work/pgbench.out" >&2; die "pgbench failed in the measured run $id (full output: $work/pgbench.out)"; }
wait "$vm" || true
pg_fetch "$PG_SCRATCH/pgb/." "$work/txlogs/"

python3 "$T4A_ROOT/scripts/record_run.py" --out "$RESULTS_DIR/runs.csv" --run-id "$id" \
  --dbms pg --config "$cfg" --size "$size" --read-pct "$rp" --rep "$rep" \
  --duration "$DURATION_S" --clients "$CLIENTS" --origin "$DATA_ORIGIN" \
  --vmstat "$work/vmstat.log" --pgbench-out "$work/pgbench.out" --txlog-glob "$work/txlogs/tx*"

[ "$KEEP_TX_LOGS" = "yes" ] || rm -rf "$work/txlogs"
