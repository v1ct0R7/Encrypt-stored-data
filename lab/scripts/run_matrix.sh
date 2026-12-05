#!/usr/bin/env bash
# Full performance matrix:  DBMS x config x size x mix x repetitions.
#   6 configs x 2 sizes x 2 mixes x 5 reps = 120 runs.  Resumable: runs already in results/runs.csv are skipped.
# Optional filters (unset = the full matrix); they are used for the Week-2 demo and for debugging:
#   DBMS="pg" | "maria"      ONLY_CONFIGS="none luks"      ONLY_SIZES="small"      MAX_REP=2      SMOKE=1 (tiny rehearsal)
# Run order is random but seeded (SEED in baseline.env) -> reproducible, and free of time-drift bias.
source "$(dirname "$0")/common.sh"; source "$T4A_ROOT/scripts/db.sh"
need_root; ensure_secrets
pg_down; maria_down      # an aborted earlier run may have left a DBMS running on the volume: stop it before the volume is rebuilt
sizes="${ONLY_SIZES:-small large}"; max_rep="${MAX_REP:-$REPS}"
n_mix=$(wc -w <<< "$READ_PCTS"); n_size=$(wc -w <<< "$sizes")
expected=$(( n_size * n_mix * max_rep ))            # per (dbms, config): sizes x mixes x repetitions

if [[ " ${DBMS:-pg maria} " == *" maria "* ]] && ! docker image inspect "$SYSBENCH_IMAGE" >/dev/null 2>&1; then
  log "building sysbench image"
  docker build -q --build-arg BASE="$UBUNTU_IMAGE" -t "$SYSBENCH_IMAGE" -f "$T4A_ROOT/docker/sysbench.Dockerfile" "$T4A_ROOT/docker"
fi

for dbms in ${DBMS:-pg maria}; do
  for cfg in $(cfg_list "$dbms" | shuffle "$SEED-$dbms"); do
    done_n=$( { [ -f "$RESULTS_DIR/runs.csv" ] && grep -c "^${dbms}_${cfg}_" "$RESULTS_DIR/runs.csv"; } || true )
    if [ "${done_n:-0}" -ge "$expected" ]; then log "config $dbms/$cfg complete ($done_n runs), skipping"; continue; fi

    vmode="$(vol_mode_for "$cfg")"
    log "=== $dbms / $cfg  (volume: $vmode) ==="
    "$T4A_ROOT/scripts/volume.sh" up "$vmode"
    if [ "$dbms" = pg ]; then pg_up "$cfg"; "$T4A_ROOT/scripts/load_pg.sh" "$cfg" $sizes
    else                      maria_up "$cfg"; "$T4A_ROOT/scripts/load_maria.sh" "$cfg" $sizes; fi

    combos="$( for s in $sizes; do for rp in $READ_PCTS; do for r in $(seq 1 "$max_rep"); do echo "$s $rp $r"; done; done; done | shuffle "$SEED-$dbms-$cfg" )"
    while read -r s rp r; do
      "$T4A_ROOT/scripts/run_${dbms}.sh" "$cfg" "$s" "$rp" "$r" < /dev/null
    done <<< "$combos"

    if [ "$dbms" = pg ]; then pg_down; else maria_down; fi
    "$T4A_ROOT/scripts/volume.sh" down "$vmode"
  done
done
log "matrix finished: $(( $(wc -l < "$RESULTS_DIR/runs.csv") - 1 )) runs in $RESULTS_DIR/runs.csv"
