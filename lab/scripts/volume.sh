#!/usr/bin/env bash
# Prepare the storage volume that holds the DBMS data directory.
# The "plain" and "luks" volumes are built on the SAME device with the SAME filesystem and mount options;
# the only difference is the dm-crypt layer, so any difference in performance is caused by it.
#
#   volume.sh up   plain|luks   (re)format the device and mount it at $T4A_MNT   (destroys old data!)
#   volume.sh down plain|luks   unmount, close the LUKS mapping
#   volume.sh device            print the raw device/file used (needed by the stolen-disk test)
#
# T4A_NO_BLOCK=1 skips every block-device operation (pipeline development without root/cryptsetup; luks is NOT real).
source "$(dirname "$0")/common.sh"
cmd="${1:?usage: volume.sh up|down|device [plain|luks]}"; mode="${2:-plain}"

if [ "${T4A_NO_BLOCK:-0}" = "1" ]; then
  log "WARNING: T4A_NO_BLOCK=1 -> no block device, no dm-crypt (mode=$mode is only emulated). TEST ONLY."
  case "$cmd" in
    up)     rm -rf "${T4A_MNT:?}"; mkdir -p "$T4A_MNT" ;;
    down)   : ;;
    device) raw_target ;;
  esac
  exit 0
fi

need_root

attach_loop() {
  mkdir -p "$(dirname "$T4A_IMG")"
  [ -f "$T4A_IMG" ] || truncate -s "${T4A_IMG_GB}G" "$T4A_IMG"
  local dev; dev="$(losetup -j "$T4A_IMG" | head -1 | cut -d: -f1 || true)"
  [ -n "$dev" ] || dev="$(losetup --find --show "$T4A_IMG")"
  echo "$dev"
}

block_dev() {
  if [ -n "${T4A_DEVICE:-}" ]; then
    [ "${T4A_CONFIRM_WIPE:-no}" = "yes" ] || die "T4A_DEVICE=$T4A_DEVICE will be WIPED. Re-run with T4A_CONFIRM_WIPE=yes"
    echo "$T4A_DEVICE"
  else
    attach_loop
  fi
}

scrub_raw() {   # threat tests: luksFormat/mkfs do NOT erase old data, so plaintext of the previous configuration could survive
                # on the raw disk and fake a "LUKS leaks the canary" result. Start every configuration from an all-zero disk.
  if [ -n "${T4A_DEVICE:-}" ]; then
    [ "${T4A_CONFIRM_WIPE:-no}" = "yes" ] || die "T4A_DEVICE=$T4A_DEVICE will be ZERO-FILLED. Re-run with T4A_CONFIRM_WIPE=yes"
    log "scrubbing $T4A_DEVICE (zero fill)"; dd if=/dev/zero of="$T4A_DEVICE" bs=4M conv=fsync status=none 2>/dev/null || true
  else
    local old; old="$(losetup -j "$T4A_IMG" 2>/dev/null | head -1 | cut -d: -f1 || true)"
    [ -z "$old" ] || losetup -d "$old"
    rm -f "$T4A_IMG"                                  # a new sparse file reads as zeros
  fi
}

case "$cmd" in
  device) raw_target ;;

  up)
    ensure_secrets
    mountpoint -q "$T4A_MNT" && umount "$T4A_MNT"
    [ -e "/dev/mapper/$LUKS_MAPPER" ] && cryptsetup close "$LUKS_MAPPER"
    [ "${T4A_SCRUB:-0}" = "1" ] && scrub_raw
    dev="$(block_dev)"
    wipefs -a "$dev" >/dev/null                      # no stale LUKS header may survive in the baseline
    case "$mode" in
      plain) target="$dev" ;;
      luks)
        # pbkdf2 instead of argon2: argon2 wants ~1 GiB RAM and fails in small VMs; the KDF is not on the I/O path.
        cryptsetup luksFormat --type luks2 --pbkdf pbkdf2 --batch-mode --key-file "$SECRETS/luks.key" "$dev"
        # shellcheck disable=SC2086
        cryptsetup open $LUKS_OPEN_OPTS --key-file "$SECRETS/luks.key" "$dev" "$LUKS_MAPPER"
        cryptsetup status "$LUKS_MAPPER" > "$RESULTS_DIR/luks_status.txt"   # records cipher, key size, flags
        target="/dev/mapper/$LUKS_MAPPER" ;;
      *) die "mode must be plain or luks" ;;
    esac
    # lazy_*_init=0: no background zeroing after mount (it would disturb the first runs)
    mkfs.ext4 -q -F -L t4a -E lazy_itable_init=0,lazy_journal_init=0 "$target"
    mkdir -p "$T4A_MNT"
    mount -o "$T4A_MOUNT_OPTS" "$target" "$T4A_MNT"
    log "volume up: mode=$mode device=$dev target=$target mnt=$T4A_MNT"
    ;;

  down)
    mountpoint -q "$T4A_MNT" && umount "$T4A_MNT"
    [ -e "/dev/mapper/$LUKS_MAPPER" ] && cryptsetup close "$LUKS_MAPPER"
    log "volume down: mode=$mode"
    ;;

  *) die "unknown command $cmd" ;;
esac
