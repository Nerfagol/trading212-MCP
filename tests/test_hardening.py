"""Exercise the rollback entry point with real Compose selection and a fake engine."""

import os
import shutil
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
import uvicorn

from trading212_mcp import server

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("host", [None, "127.0.0.1", "0.0.0.0"])
def test_source_listener(host: str | None) -> None:
    values = {} if host is None else {"MCP_LISTEN_HOST": host}
    with patch.dict(os.environ, values, clear=True), patch.object(uvicorn, "run") as run:
        server.main()
        assert run.call_args.kwargs["host"] == (host or "127.0.0.1")
    assert "ENV MCP_LISTEN_HOST=0.0.0.0" in (ROOT / "Dockerfile").read_text()


def test_invalid_listener_never_binds() -> None:
    with patch.dict(os.environ, {"MCP_LISTEN_HOST": ""}, clear=True):
        with patch.object(uvicorn, "run") as run, pytest.raises(SystemExit):
            server.main()
        run.assert_not_called()


@pytest.fixture
def kit(tmp_path: Path) -> Path:
    shutil.copytree(
        ROOT / "deploy",
        tmp_path / "deploy",
        ignore=shutil.ignore_patterns("secrets", ".env", "storage.conf", "mtls.enabled"),
    )
    shutil.copy(ROOT / "docker-compose.yml", tmp_path)
    (tmp_path / ".env").write_text("synthetic")
    qnap = tmp_path / "deploy/qnap"
    (qnap / "verify.sh").write_text('echo "verify $1" >> "$LOG"\n')
    docker = tmp_path / "docker"
    docker.write_text("""#!/bin/sh
echo "$*" >> "$LOG"
case "$*" in
    *Mounts*) printf '%b' "$MOUNTS" ;;
    "image inspect"*) echo "${BACKUP:-sha256:demo}" ;;
    inspect*) echo sha256:demo ;;
    *"config --hash"*) echo "${HASH:-test}" ;;
    *" up "*) exit "${UP_STATUS:-0}" ;;
esac
""")
    docker.chmod(0o700)
    return qnap


def invoke(qnap: Path, action: str, ok: bool = True, **options: str) -> str:
    root = qnap.parents[1]
    log = root / "calls"
    log.write_text("")
    result = subprocess.run(
        ["sh", str(qnap / "rollback.sh"), action],
        env={
            "PATH": os.environ["PATH"],
            "DOCKER_BIN": str(root / "docker"),
            "LOG": str(log),
            **options,
        },
        capture_output=True,
        text=True,
    )
    assert (result.returncode == 0) == ok, result.stderr
    return log.read_text()


def test_restore_only_pinned_local_image(kit: Path) -> None:
    assert "image tag sha256:demo trading212-mcp:rollback" in invoke(kit, "save")
    calls = invoke(kit, "restore")
    assert "--no-build --pull never --wait" in calls
    assert "compose.snapshots.yml" not in calls
    assert calls.endswith("verify mcp\n")
    assert "verify mcp" not in invoke(kit, "restore", False, UP_STATUS="1")


def test_restore_preserves_overlays(kit: Path) -> None:
    (kit / "mtls.enabled").touch()
    (kit / "storage.conf").write_text("synthetic")
    for role in ("server", "tunnel"):
        directory = kit / "secrets/mtls" / role
        directory.mkdir(parents=True)
        for name in ("ca.crt", f"{role}.crt", f"{role}.key", "health.crt", "health.key"):
            (directory / name).write_text("fixture")
    invoke(kit, "save", MOUNTS="/snapshots\n/run/mtls\n/logs\n")
    calls = invoke(kit, "restore")
    up = next(line for line in calls.splitlines() if " up " in line)
    for item in (
        "storage.conf",
        "docker-compose.mtls.yml",
        "compose.snapshots.yml",
        "docker-compose.logs.yml",
    ):
        assert item in up
    assert up.count("--force-recreate") == 1
    assert calls.endswith("verify snapshots\n")
    for marker in ("mtls.enabled", "storage.conf"):
        path = kit / marker
        original = path.read_bytes()
        path.unlink()
        assert "image tag" not in invoke(kit, "restore", False)
        path.write_bytes(original)
    (kit / "secrets/mtls/server/server.key").unlink()
    assert "image tag" not in invoke(kit, "restore", False)


@pytest.mark.parametrize("options", [{"HASH": "changed"}, {"BACKUP": "sha256:wrong"}])
def test_restore_refuses_drift(kit: Path, options: dict[str, str]) -> None:
    assert "image tag" not in invoke(kit, "restore", False)
    invoke(kit, "save")
    assert "image tag" not in invoke(kit, "restore", False, **options)


@pytest.mark.parametrize("mount", ["/run/mtls", "/logs"])
def test_save_refuses_missing_state(kit: Path, mount: str) -> None:
    assert "image tag" not in invoke(kit, "save", False, MOUNTS=mount)


def test_missing_overlay_aborts_before_docker_compose(kit: Path) -> None:
    (kit.parent / "docker/compose.snapshots.yml").unlink()
    calls = invoke(kit, "save", False, MOUNTS="/snapshots")
    assert "image tag" not in calls
    assert "compose --" not in calls
