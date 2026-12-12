# Sourced by the platform adapter. Paths are supplied by the caller.
compose_mcp() {
    mode=$1
    shift
    if [ -f "$SCRIPT_DIR/mtls.enabled" ] && [ "${1:-}" = up ]; then
        shift
        set -- up --force-recreate "$@"
    fi
    if [ "$mode" = snapshots ]; then
        if [ -f "$SCRIPT_DIR/storage.conf" ]; then
            set -- -f "$SCRIPT_DIR/docker-compose.logs.yml" "$@"
        fi
        set -- -f "$PROJECT_DIR/deploy/docker/compose.snapshots.yml" "$@"
    fi
    if [ -f "$SCRIPT_DIR/mtls.enabled" ]; then
        set -- -f "$SCRIPT_DIR/docker-compose.mtls.yml" "$@"
    fi
    set -- -f "$PROJECT_DIR/docker-compose.yml" "$@"
    if [ -f "$SCRIPT_DIR/storage.conf" ]; then
        set -- --env-file "$SCRIPT_DIR/storage.conf" "$@"
    fi
    for arg in "$@"; do
        case "$arg" in
            *.yml|*.yaml) [ -s "$arg" ] || { echo "Missing Compose file: $arg" >&2; exit 1; } ;;
        esac
    done
    "$DOCKER" compose --env-file "$PROJECT_DIR/.env" "$@"
}
