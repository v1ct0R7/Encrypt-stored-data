#!/usr/bin/env bash
# Shared helpers. Source this file; do not execute it.
set -euo pipefail

# Never read from the terminal. Under `sudo ... | tee` a background process group that touches the tty is stopped by the kernel
# (SIGTTIN, state T) and `docker exec -i` does exactly that: the run froze silently. Scripts that need stdin redirect it
# explicitly per command (psql < file.sql), which is unaffected.
[ -t 0 ] && exec </dev/null || true

T4A_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck disable=SC1091
source "$T4A_ROOT/config/baseline.env"
# shellcheck disable=SC1091
[ -f "$T4A_ROOT/config/pinned_versions.env" ] && source "$T4A_ROOT/config/pinned_versions.env" || true

if [ "${SMOKE:-0}" = "1" ]; then
  # Tiny end-to-end rehearsal. Output goes to results/smoke and is tagged data_origin=smoke:
  # the analysis refuses to use it, so it can never end up in the paper by accident.
  ROWS_SMALL=20000; ROWS_LARGE=100000; WARMUP_S=3; DURATION_S=10; REPS="${SMOKE_REPS:-1}"
  DATA_ORIGIN="smoke"
  RESULTS_DIR="$T4A_ROOT/results/smoke"
else
  DATA_ORIGIN="real"
  RESULTS_DIR="$T4A_ROOT/results"
fi
SECRETS="$T4A_ROOT/secrets"
mkdir -p "$RESULTS_DIR" "$SECRETS"

PG_IMAGE="${PG_IMAGE_REF:-$PG_IMAGE_TAG}"
MARIADB_IMAGE="${MARIADB_IMAGE_REF:-$MARIADB_IMAGE_TAG}"
UBUNTU_IMAGE="${UBUNTU_IMAGE_REF:-$UBUNTU_IMAGE_TAG}"
SYSBENCH_IMAGE="t4a-sysbench:local"
PG_CONTAINER="t4a-pg"
MARIA_CONTAINER="t4a-maria"
PG_PORT=55432
MARIA_PORT=53306

log() { echo "[$(date +%H:%M:%S)] $*" >&2; }
die() { echo "ERROR: $*" >&2; exit 1; }
need_root() { [ "$(id -u)" -eq 0 ] || die "run as root (use sudo): block devices, LUKS and cache dropping need it"; }

rand_hex() { head -c "$1" /dev/urandom | od -An -tx1 | tr -d ' \n'; }

# Throw-away, synthetic secrets. They live in lab/secrets (git-ignored) and protect nothing real.
ensure_secrets() {
  [ -f "$SECRETS/luks.key" ]       || { head -c 64 /dev/urandom > "$SECRETS/luks.key"; chmod 600 "$SECRETS/luks.key"; }
  [ -f "$SECRETS/db_password" ]    || rand_hex 12 > "$SECRETS/db_password"
  [ -f "$SECRETS/pgcrypto.key" ]   || rand_hex 16 > "$SECRETS/pgcrypto.key"
  [ -f "$SECRETS/maria_keys.txt" ] || echo "1;$(rand_hex 32)" > "$SECRETS/maria_keys.txt"
  chmod 644 "$SECRETS/maria_keys.txt"   # the mysql user inside the container must read it
}

rows_for()     { if [ "$1" = small ]; then echo "$ROWS_SMALL"; else echo "$ROWS_LARGE"; fi; }
vol_mode_for() { if [ "$1" = luks ]; then echo luks; else echo plain; fi; }
raw_target()   {   # what a thief would carry away: the raw device / image (test mode without block devices: the data directory)
  if   [ "${T4A_NO_BLOCK:-0}" = "1" ]; then echo "$T4A_MNT"
  elif [ -n "${T4A_DEVICE:-}" ];       then echo "$T4A_DEVICE"
  else echo "$T4A_IMG"; fi
}
cfg_list()     {   # configs of one DBMS, one per line; ONLY_CONFIGS="none luks" restricts the list
  local all; if [ "$1" = pg ]; then all="$PG_CONFIGS"; else all="$MARIA_CONFIGS"; fi
  local c; for c in $all; do
    if [ -z "${ONLY_CONFIGS:-}" ] || [[ " $ONLY_CONFIGS " == *" $c "* ]]; then echo "$c"; fi
  done
}
shuffle()      { python3 "$T4A_ROOT/scripts/shuffle.py" "$1"; }          # reads stdin, seeded shuffle
run_done()     { [ -f "$RESULTS_DIR/runs.csv" ] && grep -q "^$1," "$RESULTS_DIR/runs.csv"; }

drop_caches() {
  sync
  if [ "${T4A_NO_DROP_CACHES:-0}" = "1" ]; then log "WARNING: page cache NOT dropped (test mode)"; return 0; fi
  echo 3 > /proc/sys/vm/drop_caches
}
