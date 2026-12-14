#!/usr/bin/env bash
# Resolve the image tags of config/baseline.env to immutable digests -> config/pinned_versions.env
# After pinning, every script uses the digest, so the lab cannot silently change when a tag is re-published.
# Commit config/pinned_versions.env to Git before the first measurement and share it with the teammates (T4-B, T4-C).
source "$(dirname "$0")/common.sh"
OUT="$T4A_ROOT/config/pinned_versions.env"
echo "# generated $(date -Is) by scripts/pin_versions.sh" > "$OUT"
for var in PG_IMAGE_TAG MARIADB_IMAGE_TAG UBUNTU_IMAGE_TAG; do
  tag="${!var}"
  docker pull -q "$tag" >/dev/null
  digest="$(docker inspect --format '{{index .RepoDigests 0}}' "$tag")"
  echo "${var%_TAG}_REF=\"$digest\"   # from $tag" >> "$OUT"
done
echo "# server versions inside the pinned images:" >> "$OUT"
# shellcheck disable=SC1090
source "$OUT"
echo "# $(docker run --rm "$PG_IMAGE_REF" postgres --version)" >> "$OUT"
echo "# $(docker run --rm --entrypoint mariadbd "$MARIADB_IMAGE_REF" --version 2>&1 | head -1)" >> "$OUT"
cat "$OUT"
