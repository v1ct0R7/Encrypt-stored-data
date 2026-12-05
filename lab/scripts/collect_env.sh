#!/usr/bin/env bash
# Record the exact environment (hardware, kernel, crypto speed, tool versions) -> results/env.txt
# This file is part of the evidence: another group must be able to see what hardware produced the numbers.
source "$(dirname "$0")/common.sh"
OUT="$RESULTS_DIR/env.txt"
{
  echo "# collected: $(date -Is)"
  echo "# git commit: $(git -C "$T4A_ROOT" rev-parse HEAD 2>/dev/null || echo 'not a git repo')"
  echo; echo "## kernel / OS";  uname -a; cat /etc/os-release 2>/dev/null | head -3
  echo; echo "## CPU";          lscpu 2>/dev/null | grep -E 'Model name|^CPU\(s\)|Thread|MHz|Flags' | sed 's/Flags:.*\( aes\b\).*/Flags: ... aes ... (AES-NI present)/'
  echo "AES-NI flag: $(grep -m1 -o -w aes /proc/cpuinfo || echo 'MISSING - encryption will be much slower!')"
  echo; echo "## memory";       free -m | head -2
  echo; echo "## storage";      lsblk -o NAME,SIZE,TYPE,ROTA,MODEL,MOUNTPOINT 2>/dev/null
  echo; echo "## docker";       docker --version 2>&1
  echo; echo "## cryptsetup";   cryptsetup --version 2>&1 || echo "cryptsetup not installed"
  echo; echo "## cipher speed (cryptsetup benchmark, aes-xts-plain64)"
  cryptsetup benchmark -c aes-xts-plain64 2>&1 | tail -4 || true
  echo; echo "## sysbench (inside the load-generator image)"
  docker run --rm "$SYSBENCH_IMAGE" sysbench --version 2>&1 || echo "image $SYSBENCH_IMAGE not built yet"
  echo; echo "## pinned images"; cat "$T4A_ROOT/config/pinned_versions.env" 2>/dev/null || echo "NOT PINNED YET (run: make pin)"
  echo; echo "## effective configuration (baseline.env + environment overrides)"
  for v in PG_IMAGE_TAG MARIADB_IMAGE_TAG PG_CONFIGS MARIA_CONFIGS T4A_DEVICE T4A_IMG T4A_IMG_GB T4A_MNT T4A_MOUNT_OPTS LUKS_OPEN_OPTS \
           PG_SHARED_BUFFERS PG_EXTRA MARIA_BUFFER_POOL ROWS_SMALL ROWS_LARGE READ_PCTS CLIENTS THREADS WARMUP_S DURATION_S REPS SEED; do
    echo "$v=${!v:-}"
  done
  echo; echo "## virtualisation (does the VM expose AES-NI to the guest? host-passthrough?)"
  systemd-detect-virt 2>/dev/null || true
} > "$OUT" 2>&1
echo "wrote $OUT"
