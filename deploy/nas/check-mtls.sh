# Sourced before Compose runs. Never downgrade an enabled listener.
if [ -f "$SCRIPT_DIR/mtls.enabled" ]; then
    for name in server/ca.crt server/server.crt server/server.key server/health.crt \
        server/health.key tunnel/ca.crt tunnel/tunnel.crt tunnel/tunnel.key; do
        [ -s "$SCRIPT_DIR/secrets/mtls/$name" ] || {
            echo 'Enabled mTLS material is incomplete; refusing plaintext fallback.' >&2
            exit 1
        }
    done
fi
