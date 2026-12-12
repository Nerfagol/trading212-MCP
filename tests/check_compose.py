"""Validate the real Compose combinations offline with disposable configuration."""

import json
import os
import subprocess
from itertools import product
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
QNAP = "deploy/qnap/"
BASE = "docker-compose.yml"
SNAP = "deploy/docker/compose.snapshots.yml"
TLS = QNAP + "docker-compose.mtls.yml"
LOGS = QNAP + "docker-compose.logs.yml"
TUNNEL = QNAP + "tunnel/"


def render(files: list[str]) -> dict[str, Any]:
    command = [os.environ["COMPOSE_BIN"]] if "COMPOSE_BIN" in os.environ else ["docker", "compose"]
    args = [*command, "--env-file", os.devnull, "--project-name", "offline-test"]
    for path in files:
        assert (ROOT / path).is_file(), path
        args.extend(["-f", path])
    env = {
        "PATH": os.environ["PATH"],
        "HOME": os.environ["HOME"],
        "T212_API_KEY": "fixture",
        "T212_API_SECRET": "fixture",
        "MCP_BIND_ADDRESS": "127.0.0.1",
        "CONTROL_PLANE_TUNNEL_ID": "fixture",
        "MCP_SERVER_URL": "http://127.0.0.1:8000/mcp",
        "T212_LOG_HOST_DIR": "/tmp/example-logs",
    }
    result = subprocess.run(
        [*args, "config", "--format", "json"], cwd=ROOT, env=env,
        check=True, capture_output=True, text=True,
    )
    print("Validated", *files)
    services: dict[str, Any] = json.loads(result.stdout)["services"]
    return services


def main() -> None:
    for tls, storage in product([False, True], range(3)):
        files = [BASE] + ([TLS] if tls else []) + [SNAP, LOGS][:storage]
        services = render(files)
        server = services["trading212-mcp"]
        assert server["ports"][0]["host_ip"] == "127.0.0.1"
        assert ("MCP_TLS_DIR" in server["environment"]) == tls
        mounts = {m["target"]: m for m in server.get("volumes", [])}
        assert ("/run/mtls" in mounts) == tls
        if tls:
            assert mounts["/run/mtls"]["read_only"]
        assert ("/snapshots" in mounts) == bool(storage)
        assert ("/logs" in mounts) == (storage == 2)
        if storage:
            writer = services["trading212-snapshots"]
            volumes = {m["target"]: m for m in writer["volumes"]}
            assert not writer.get("ports")
            assert mounts["/snapshots"]["read_only"]
            assert not volumes["/snapshots"].get("read_only", False)
            assert mounts["/snapshots"]["source"] == volumes["/snapshots"]["source"]
            assert ("/logs" in volumes) == (storage == 2)
    for tls in (False, True):
        files = [TUNNEL + BASE] + ([TUNNEL + "docker-compose.mtls.yml"] if tls else [])
        tunnel = render(files)["tunnel-client"]
        assert not tunnel.get("ports")
        assert ("MCP_CLIENT_CERT" in tunnel["environment"]) == tls
        assert tunnel["environment"]["MCP_SERVER_URL"].startswith("https://") == tls


if __name__ == "__main__":
    main()
