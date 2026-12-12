# Keep QNAP state and overlay paths relative to the original entry points.
# Load the complete kit or stop before running any Compose command.
. "$PROJECT_DIR/deploy/nas/check-mtls.sh"
. "$PROJECT_DIR/deploy/docker/compose.sh"
. "$PROJECT_DIR/deploy/tunnel/compose.sh"
