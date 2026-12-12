#!/bin/sh
# Save a known-good local image before updating. Restore only the same configuration.
set -eu
umask 077
fail() { printf '%s\n' "$1" >&2; exit 1; }
case "${1:-}" in save|restore) action=$1 ;; *) fail 'Usage: sh rollback.sh save|restore' ;; esac
SCRIPT_DIR=$(CDPATH= cd "$(dirname "$0")" && pwd)
PROJECT_DIR=$(CDPATH= cd "$SCRIPT_DIR/../.." && pwd)
TUNNEL_DIR="$SCRIPT_DIR/tunnel"
DOCKER=${DOCKER_BIN:-/share/CACHEDEV1_DATA/.qpkg/container-station/bin/docker}
if [ ! -x "$DOCKER" ] && [ -z "${DOCKER_BIN:-}" ]; then DOCKER=$(command -v docker); fi
[ -x "$DOCKER" ] || fail 'Docker executable unavailable.'
export DOCKER_BIN="$DOCKER"
. "$SCRIPT_DIR/compose-common.sh"

backup=trading212-mcp:rollback
record="$SCRIPT_DIR/secrets/rollback.state"
[ -s "$PROJECT_DIR/.env" ] || fail 'Missing root environment.'
if [ "$action" = save ]; then
    # Inspect the running container, never the mutable local image tag.
    image=$("$DOCKER" inspect --format '{{.Image}}' trading212-mcp)
    mounts=$("$DOCKER" inspect --format '{{range .Mounts}}{{println .Destination}}{{end}}' trading212-mcp)
    mode=mcp
    if printf '%s\n' "$mounts" | grep -qx /snapshots; then mode=snapshots; fi
    if printf '%s\n' "$mounts" | grep -qx /run/mtls; then
        [ -f "$SCRIPT_DIR/mtls.enabled" ] || fail 'Restore the missing mTLS marker first.'
    fi
    if printf '%s\n' "$mounts" | grep -qx /logs; then
        [ -s "$SCRIPT_DIR/storage.conf" ] || fail 'Restore private storage settings first.'
    fi
    if [ "$mode" = snapshots ]; then
        collector=$("$DOCKER" inspect --format '{{.Image}}' trading212-snapshots)
        [ "$collector" = "$image" ] || fail 'Collector and server must use the same image.'
    fi
    sh "$SCRIPT_DIR/verify.sh" "$mode"
else
    [ -s "$record" ] || fail 'No saved rollback state.'
    image=$("$DOCKER" image inspect --format '{{.Id}}' "$backup")
    mode=$(sed -n '1p' "$record")
fi
case "$mode" in mcp|snapshots) ;; *) fail 'Invalid rollback mode.' ;; esac
case "$image" in sha256:*) ;; *) fail 'Invalid image ID.' ;; esac

# Compare service hashes without printing expanded credentials or sourcing .env.
hashes=$(compose_mcp "$mode" config --hash '*')
[ -n "$hashes" ] || fail 'No Compose service hashes.'
hashes=$(printf '%s\n' "$hashes" | LC_ALL=C sort)
tls=off
storage=default
if [ -f "$SCRIPT_DIR/mtls.enabled" ]; then tls=on; fi
if [ -s "$SCRIPT_DIR/storage.conf" ]; then storage=private; fi
state=$(printf '%s\n' "$mode" "$image" "$tls" "$storage" "$hashes")
if [ "$action" = save ]; then
    mkdir -p "$SCRIPT_DIR/secrets"
    "$DOCKER" image tag "$image" "$backup"
    tmp=$(mktemp "$record.XXXXXX")
    trap 'rm -f "$tmp"' EXIT
    printf '%s\n' "$state" > "$tmp"
    mv "$tmp" "$record"
    printf '%s\n' 'Saved verified image and configuration fingerprints.'
    exit 0
fi
[ "$state" = "$(cat "$record")" ] || fail 'Image or configuration changed. Restore the saved settings first.'
"$DOCKER" image tag "$image" trading212-mcp:local
# compose_mcp already forces recreation when mutual TLS is enabled.
set -- up -d --no-build --pull never --wait --wait-timeout 120
if [ ! -f "$SCRIPT_DIR/mtls.enabled" ]; then set -- "$@" --force-recreate; fi
compose_mcp "$mode" "$@"
sh "$SCRIPT_DIR/verify.sh" "$mode"
