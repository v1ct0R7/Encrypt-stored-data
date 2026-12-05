#!/usr/bin/env bash
# Threat-coverage experiment (RQ3): for every configuration, build a fresh volume, load only the small database,
# run the online scenarios, shut everything down, then scan the raw disk as a thief would.
#   DBMS="pg" / DBMS="maria" restricts the run.    SMOKE=1 = tiny rehearsal.
source "$(dirname "$0")/common.sh"; source "$T4A_ROOT/scripts/db.sh"
need_root; ensure_secrets
pg_down; maria_down      # an aborted earlier run may have left a DBMS running on the volume: stop it before the volume is rebuilt
# Separate small image file (exported: child scripts must see it), always scrubbed to zeros before each configuration.
export T4A_IMG="${T4A_IMG%.img}_threats.img" T4A_IMG_GB="${THREAT_IMG_GB:-6}" T4A_DEVICE="" T4A_SCRUB=1
OUT="$RESULTS_DIR/threat_canary.csv"
if [ -f "$OUT" ]; then                 # re-running one DBMS keeps the rows of the other one
  keep='^dbms,'; for d in pg maria; do [[ " ${DBMS:-pg maria} " == *" $d "* ]] || keep="$keep|^$d,"; done
  grep -E "$keep" "$OUT" > "$OUT.tmp" || true; mv "$OUT.tmp" "$OUT"
fi

for dbms in ${DBMS:-pg maria}; do
  for cfg in $(cfg_list "$dbms"); do
    vmode="$(vol_mode_for "$cfg")"
    log "=== threat test: $dbms / $cfg ==="
    "$T4A_ROOT/scripts/volume.sh" up "$vmode"
    if [ "$dbms" = pg ]; then pg_up "$cfg"; "$T4A_ROOT/scripts/load_pg.sh" "$cfg" small
    else                      maria_up "$cfg"; "$T4A_ROOT/scripts/load_maria.sh" "$cfg" small; fi

    "$T4A_ROOT/scripts/canary_test.sh" online "$dbms" "$cfg"

    if [ "$dbms" = pg ]; then pg_stop; else maria_down; fi        # pg_stop = CLEAN shutdown, everything is on disk
    "$T4A_ROOT/scripts/volume.sh" down "$vmode"
    "$T4A_ROOT/scripts/canary_test.sh" offline "$dbms" "$cfg"
  done
done
log "threat results: $RESULTS_DIR/threat_canary.csv"
