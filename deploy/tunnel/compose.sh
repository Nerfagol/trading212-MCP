# The tunnel uses its own Compose project and private environment.
compose_tunnel() {
    if [ -f "$SCRIPT_DIR/mtls.enabled" ]; then
        if [ "${1:-}" = up ]; then
            shift
            set -- up --force-recreate "$@"
        fi
        "$DOCKER" compose --env-file "$PROJECT_DIR/.env" --env-file "$TUNNEL_DIR/.env" \
            -f "$TUNNEL_DIR/docker-compose.yml" -f "$TUNNEL_DIR/docker-compose.mtls.yml" "$@"
    else
        "$DOCKER" compose --env-file "$TUNNEL_DIR/.env" \
            -f "$TUNNEL_DIR/docker-compose.yml" "$@"
    fi
}
