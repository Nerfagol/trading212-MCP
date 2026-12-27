from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
QNAP = ROOT / "deploy" / "qnap"
TUNNEL = QNAP / "tunnel"

EXPECTED_TOOLS = {
    "get_account",
    "get_cash",
    "get_portfolio",
    "get_position",
    "get_orders",
    "get_order_history",
    "get_transactions",
    "get_dividends",
    "search_instruments",
    "get_exchanges",
    "get_pies",
    "get_pie",
    "list_snapshots",
    "get_snapshot",
}

SCRIPTS = (
    QNAP / "deploy.sh",
    QNAP / "update.sh",
    QNAP / "verify.sh",
    TUNNEL / "prepare-secrets.sh",
)

FORBIDDEN_TOOL_TERMS = {
    "buy",
    "sell",
    "place",
    "create_order",
    "place_order",
    "cancel",
    "cancel_order",
    "modify",
    "modify_order",
    "update_order",
}

PRIVATE_IPV4 = re.compile(
    r"\b(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|"
    r"172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})\b"
)


def test_tunnel_compose_enforces_runtime_security_boundary() -> None:
    compose = (TUNNEL / "docker-compose.yml").read_text()

    for setting in (
        "restart: unless-stopped",
        "network_mode: host",
        "user: \"10001:10001\"",
        "read_only: true",
        "cap_drop:",
        "- ALL",
        "no-new-privileges:true",
        "HEALTH_LISTEN_ADDR=127.0.0.1:18080",
        "ALLOW_REMOTE_UI=false",
        "file:/run/secrets/control_plane_api_key",
    ):
        assert setting in compose

    assert re.search(r"^\s*ports:\s*$", compose, re.MULTILINE) is None
    assert PRIVATE_IPV4.search(compose) is None


def test_tunnel_build_pins_images_and_source_archive() -> None:
    dockerfile = (TUNNEL / "Dockerfile").read_text()
    assert re.search(r"FROM --platform=\$BUILDPLATFORM golang:[\d.]+-alpine@sha256:[a-f0-9]{64}",
                     dockerfile)
    assert re.search(r"FROM alpine:[\d.]+@sha256:[a-f0-9]{64}", dockerfile)
    assert re.search(r"ADD --checksum=sha256:[a-f0-9]{64}\s+", dockerfile)
    assert "COPY --from=builder /out/tunnel-client /usr/bin/tunnel-client" in dockerfile


def test_tunnel_build_locks_patched_go_modules() -> None:
    dockerfile = (TUNNEL / "Dockerfile").read_text()
    sums = (TUNNEL / "updates.sum").read_text()
    modules = dict(re.findall(r"-require=([^@\s]+)@(v[\d.]+)", dockerfile))
    assert modules["golang.org/x/net"] == "v0.64.0"
    assert modules["golang.org/x/sys"] == "v0.50.0"
    for name in ("otel", "otel/log", "otel/sdk", "otel/sdk/metric", "otel/metric", "otel/trace"):
        assert modules[f"go.opentelemetry.io/{name}"] == "v1.47.0"
    for module, version in modules.items():
        assert f"{module} {version} h1:" in sums
        assert f"{module} {version}/go.mod h1:" in sums
    assert "cat /tmp/updates.sum >> go.sum" in dockerfile
    assert "go mod verify" in dockerfile
    assert "go build -mod=readonly" in dockerfile


def test_tunnel_environment_example_contains_no_credentials() -> None:
    example = (TUNNEL / ".env.example").read_text()

    assert "CONTROL_PLANE_TUNNEL_ID=" in example
    assert "MCP_SERVER_URL=http://<NAS_LAN_IP>:8000/mcp" in example
    assert "OPENAI_API_KEY" not in example
    assert PRIVATE_IPV4.search(example) is None


def test_tunnel_image_version_label_matches_openai_source_tag() -> None:
    dockerfile = (TUNNEL / "Dockerfile").read_text()
    source = re.search(
        r"https://codeload\.github\.com/openai/tunnel-client/tar\.gz/refs/tags/v([\d.]+)\s",
        dockerfile,
    )
    label = re.search(r'org.opencontainers.image.version="([\d.]+)"', dockerfile)
    assert source is not None and label is not None
    assert label.group(1) == source.group(1)


def test_runtime_secret_paths_are_ignored() -> None:
    ignore = (ROOT / ".gitignore").read_text().splitlines()

    assert "**/.env" in ignore
    assert "**/.env.*" in ignore
    assert "!**/.env.example" in ignore
    assert "deploy/qnap/tunnel/secrets/" in ignore
    assert "deploy/qnap/tunnel/state/" in ignore
    assert "deploy/qnap/tunnel/*.log" in ignore


def test_docker_context_excludes_nested_credentials() -> None:
    ignore = (ROOT / ".dockerignore").read_text().splitlines()

    assert "**/.env" in ignore
    assert "**/.env.*" in ignore
    assert "**/secrets/" in ignore


def test_public_deployment_files_do_not_contain_live_nas_address() -> None:
    public_files = [
        path
        for path in (ROOT / "deploy").rglob("*")
        if path.is_file()
        and path.name != ".env"
        and path.suffix != ".pyc"
        and "secrets" not in path.parts
        and "__pycache__" not in path.parts
    ]

    for path in public_files:
        assert PRIVATE_IPV4.search(path.read_text()) is None


def _copy_deployment_tree(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    for directory in ("qnap", "docker", "nas", "tunnel"):
        shutil.copytree(ROOT / "deploy" / directory, project / "deploy" / directory)
    shutil.copy(ROOT / "docker-compose.yml", project / "docker-compose.yml")
    return project


def _fake_docker(tmp_path: Path) -> tuple[Path, Path]:
    docker = tmp_path / "docker"
    log = tmp_path / "docker.log"
    docker.write_text(
        '#!/bin/sh\n'
        'if [ "$1" = container ]; then\n'
        '  [ "${SNAPSHOTS_ENABLED:-}" = 1 ] && printf "/trading212-snapshots\\n"\n'
        '  exit 0\n'
        'fi\n'
        'printf "%s\\n" "$*" >> "$DOCKER_LOG"\n'
    )
    docker.chmod(0o700)
    return docker, log


def test_shell_scripts_parse_and_contain_no_destructive_operations() -> None:
    forbidden = re.compile(
        r"set\s+-x|cat\s+.*\.env|cat\s+.*control_plane_api_key|"
        r"system\s+prune|volume\s+prune|network\s+prune|down\s+.*-v|rm\s+-rf",
        re.IGNORECASE,
    )

    for script in SCRIPTS:
        subprocess.run(["sh", "-n", str(script)], check=True)
        assert forbidden.search(script.read_text()) is None


def test_prepare_secrets_initializes_files_without_overwriting_them(tmp_path: Path) -> None:
    project = _copy_deployment_tree(tmp_path)
    tunnel = project / "deploy" / "qnap" / "tunnel"
    script = tunnel / "prepare-secrets.sh"

    subprocess.run(["sh", str(script), "init"], cwd=tunnel, check=True)

    environment = tunnel / ".env"
    api_key = tunnel / "secrets" / "control_plane_api_key"
    assert environment.stat().st_mode & 0o777 == 0o600
    assert api_key.stat().st_mode & 0o777 == 0o600

    environment.write_text("CONTROL_PLANE_TUNNEL_ID=sentinel\n")
    api_key.write_text("sentinel-key\n")
    subprocess.run(["sh", str(script), "init"], cwd=tunnel, check=True)
    assert environment.read_text() == "CONTROL_PLANE_TUNNEL_ID=sentinel\n"
    assert api_key.read_text() == "sentinel-key\n"


def test_prepare_secrets_refuses_to_lock_empty_files(tmp_path: Path) -> None:
    project = _copy_deployment_tree(tmp_path)
    tunnel = project / "deploy" / "qnap" / "tunnel"
    script = tunnel / "prepare-secrets.sh"
    subprocess.run(["sh", str(script), "init"], cwd=tunnel, check=True)

    result = subprocess.run(["sh", str(script), "lock"], cwd=tunnel, check=False)

    assert result.returncode != 0


def test_deploy_runs_only_quiet_scoped_compose_commands(tmp_path: Path) -> None:
    project = _copy_deployment_tree(tmp_path)
    tunnel = project / "deploy" / "qnap" / "tunnel"
    (project / ".env").write_text("configured\n")
    (tunnel / ".env").write_text("configured\n")
    (tunnel / "secrets").mkdir()
    (tunnel / "secrets" / "control_plane_api_key").write_text("configured\n")
    docker, log = _fake_docker(tmp_path)
    env = os.environ | {"DOCKER_BIN": str(docker), "DOCKER_LOG": str(log)}

    subprocess.run(
        ["sh", str(project / "deploy" / "qnap" / "deploy.sh"), "all"],
        cwd=project,
        env=env,
        check=True,
    )

    calls = log.read_text().splitlines()
    assert len(calls) == 4
    assert all("compose" in call for call in calls)
    assert "config --quiet" in calls[0]
    assert calls[1].endswith("up -d --build")
    assert "config --quiet" in calls[2]
    assert calls[3].endswith("up -d --build")


@pytest.mark.parametrize("operation", ["deploy", "update"])
@pytest.mark.parametrize("target", ["snapshots", "mcp"])
def test_snapshot_target_includes_overlay_and_only_project_services(
    tmp_path: Path, operation: str, target: str,
) -> None:
    project = _copy_deployment_tree(tmp_path)
    (project / ".env").write_text("configured\n")
    docker, log = _fake_docker(tmp_path)
    env = os.environ | {"DOCKER_BIN": str(docker), "DOCKER_LOG": str(log),
                        "SNAPSHOTS_ENABLED": "1"}
    subprocess.run(["sh", str(project / "deploy" / "qnap" / f"{operation}.sh"), target],
                   env=env, check=True)
    calls = log.read_text().splitlines()
    assert calls
    assert all("deploy/docker/compose.snapshots.yml" in call for call in calls)
    assert calls[-1].endswith("trading212-mcp trading212-snapshots")


def test_update_uses_build_or_pull_without_cleanup(tmp_path: Path) -> None:
    project = _copy_deployment_tree(tmp_path)
    tunnel = project / "deploy" / "qnap" / "tunnel"
    (project / ".env").write_text("configured\n")
    (tunnel / ".env").write_text("configured\n")
    (tunnel / "secrets").mkdir()
    (tunnel / "secrets" / "control_plane_api_key").write_text("configured\n")
    docker, log = _fake_docker(tmp_path)
    env = os.environ | {"DOCKER_BIN": str(docker), "DOCKER_LOG": str(log)}

    subprocess.run(
        ["sh", str(project / "deploy" / "qnap" / "update.sh"), "all"],
        cwd=project,
        env=env,
        check=True,
    )

    calls = log.read_text().splitlines()
    assert len(calls) == 4
    assert calls[0].endswith("build --pull")
    assert calls[1].endswith("up -d")
    assert calls[2].endswith("build --pull")
    assert calls[3].endswith("up -d")


@pytest.mark.parametrize("operation", ["deploy", "update"])
def test_enabled_mtls_survives_normal_operations(tmp_path: Path, operation: str) -> None:
    project = _copy_deployment_tree(tmp_path)
    qnap = project / "deploy/qnap"
    (project / ".env").write_text("configured\n")
    (qnap / "tunnel/.env").write_text("configured\n")
    (qnap / "tunnel/secrets").mkdir()
    (qnap / "tunnel/secrets/control_plane_api_key").write_text("configured\n")
    (qnap / "mtls.enabled").touch()
    docker, log = _fake_docker(tmp_path)
    result = subprocess.run(
        ["sh", str(qnap / f"{operation}.sh"), "all"],
        env=os.environ | {"DOCKER_BIN": str(docker), "DOCKER_LOG": str(log)},
    )
    # Missing certificate material must stop before any container changes.
    assert result.returncode != 0
    assert not log.exists()
    for role, names in {
        "server": ["ca.crt", "server.crt", "server.key", "health.crt", "health.key"],
        "tunnel": ["ca.crt", "tunnel.crt", "tunnel.key"],
    }.items():
        directory = qnap / "secrets/mtls" / role
        directory.mkdir(parents=True)
        for name in names:
            (directory / name).write_text("test-only\n")
    subprocess.run(
        ["sh", str(qnap / f"{operation}.sh"), "all"],
        env=os.environ | {"DOCKER_BIN": str(docker), "DOCKER_LOG": str(log)}, check=True,
    )
    assert all("docker-compose.mtls.yml" in call for call in log.read_text().splitlines())
    up_calls = [call for call in log.read_text().splitlines() if " up " in call]
    assert up_calls and all("--force-recreate" in call for call in up_calls)


def test_snapshot_paths_and_logs_survive_updates(tmp_path: Path) -> None:
    project = _copy_deployment_tree(tmp_path)
    (project / ".env").write_text("configured\n")
    qnap = project / "deploy/qnap"
    (qnap / "storage.conf").write_text("T212_SNAPSHOT_HOST_DIR=/private/snapshots\n")
    docker, log = _fake_docker(tmp_path)
    env = os.environ | {"DOCKER_BIN": str(docker), "DOCKER_LOG": str(log)}
    subprocess.run(["sh", str(qnap / "update.sh"), "snapshots"], env=env, check=True)
    calls = log.read_text().splitlines()
    assert calls and all("storage.conf" in call for call in calls)
    assert all("docker-compose.logs.yml" in call for call in calls)


def _load_verify_mcp_module() -> ModuleType:
    path = QNAP / "verify_mcp.py"
    spec = importlib.util.spec_from_file_location("verify_mcp", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_verifier_accepts_only_the_exact_read_only_tool_set() -> None:
    module = _load_verify_mcp_module()

    assert module.EXPECTED_TOOLS == EXPECTED_TOOLS
    assert module.validate_tool_names(EXPECTED_TOOLS) == []
    assert module.validate_tool_names(EXPECTED_TOOLS - {"get_cash"})
    assert module.validate_tool_names(EXPECTED_TOOLS | {"get_unknown"})


def test_verifier_rejects_every_write_like_tool_name() -> None:
    module = _load_verify_mcp_module()

    assert module.FORBIDDEN_TOOL_TERMS == FORBIDDEN_TOOL_TERMS
    for term in FORBIDDEN_TOOL_TERMS:
        assert module.validate_tool_names(EXPECTED_TOOLS | {f"prefix_{term}_suffix"})


def test_verifier_parses_json_and_sse_tool_responses() -> None:
    module = _load_verify_mcp_module()
    payload = {
        "jsonrpc": "2.0",
        "id": 2,
        "result": {"tools": [{"name": name} for name in sorted(EXPECTED_TOOLS)]},
    }
    encoded = json.dumps(payload).encode()

    assert module.parse_tool_response(encoded, "application/json") == EXPECTED_TOOLS
    assert module.parse_tool_response(b"data: " + encoded + b"\n\n", "text/event-stream") == (
        EXPECTED_TOOLS
    )


def test_verify_cli_help_is_offline_and_successful() -> None:
    result = subprocess.run(
        [sys.executable, str(QNAP / "verify_mcp.py"), "--help"],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert "MCP_URL" in result.stdout


def test_nas_verifier_never_calls_financial_tools() -> None:
    script = (QNAP / "verify.sh").read_text()

    for tool in ("get_account", "get_cash", "get_portfolio"):
        assert tool not in script


@pytest.mark.parametrize(
    ("bindings", "accepted"),
    [
        ("192.168.50.12:8000", True),
        ("10.20.30.40:18000", True),
        ("172.16.1.2:8000\n172.16.1.2:18000", True),
        ("0.0.0.0:8000", False),
        ("192.168.50.12:8000\n0.0.0.0:8000", False),
        ("192.168.50.12:8000\n[::]:8000", False),
        ("203.0.113.1:8000", False),
        ("127.0.0.1:8000", False),
        ("169.254.1.2:8000", False),
        ("172.32.1.2:8000", False),
        ("192.168.50.12:8000\n192.168.50.13:8000", False),
        ("192.168.999.12:8000", False),
        ("192.168.50.12:0", False),
        ("192.168.50.12:65536", False),
        ("192.168.50.12:8000\nmalformed", False),
        ("", False),
    ],
)
def test_qnap_verifier_checks_every_published_binding_before_discovery(
    tmp_path: Path, bindings: str, accepted: bool,
) -> None:
    # Only Docker is replaced: run the real shell verifier and Python validator.
    docker = tmp_path / "docker"
    docker.write_text(
        f"#!{sys.executable}\n"
        "import os, subprocess, sys\n"
        "args = sys.argv[1:]\n"
        "if args[0] == 'inspect':\n"
        "    print('running')\n"
        "elif args[0] == 'port':\n"
        "    print(os.environ['TEST_BINDINGS'])\n"
        "elif args[:2] == ['exec', '-i']:\n"
        "    if '--check-bindings' in args:\n"
        "        sys.exit(subprocess.call([sys.executable, *args[4:]]))\n"
        "    print('discovery reached')\n"
        "elif args[0] != 'exec':\n"
        "    sys.exit(2)\n"
    )
    docker.chmod(0o700)
    result = subprocess.run(
        ["sh", str(QNAP / "verify.sh"), "mcp"],
        env=os.environ | {"DOCKER_BIN": str(docker), "TEST_BINDINGS": bindings},
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert (result.returncode == 0) is accepted
    assert ("discovery reached" in result.stdout) is accepted
    assert ("LAN binding: PASS" in result.stdout) is accepted


def test_tool_documentation_covers_every_tool_and_endpoint() -> None:
    text = (ROOT / "docs" / "mcp-tools.md").read_text()

    for tool in EXPECTED_TOOLS:
        assert f"`{tool}`" in text
    for endpoint in {
        "/api/v0/equity/account/summary",
        "/api/v0/equity/positions",
        "/api/v0/equity/orders",
        "/api/v0/equity/history/orders",
        "/api/v0/equity/history/transactions",
        "/api/v0/equity/history/dividends",
    }:
        assert f"`GET {endpoint}`" in text


def test_qnap_documentation_covers_each_operational_script() -> None:
    guide = (ROOT / "docs" / "qnap-deployment.md").read_text()
    operator = (QNAP / "README.md").read_text()

    for script in ("deploy.sh", "update.sh", "verify.sh", "prepare-secrets.sh", "rollback.sh"):
        assert script in guide
        assert script in operator


def test_tunnel_documentation_uses_only_official_openai_links() -> None:
    text = (ROOT / "docs" / "secure-mcp-tunnel.md").read_text()
    links = re.findall(r"https://[^)\s]+", text)

    assert links
    assert all(link.startswith("https://developers.openai.com/") for link in links)


def test_operator_readme_links_all_detailed_guides() -> None:
    text = (QNAP / "README.md").read_text()

    for target in (
        "../../docs/mcp-tools.md",
        "../../docs/qnap-deployment.md",
        "../../docs/secure-mcp-tunnel.md",
    ):
        assert f"]({target})" in text


def test_repository_has_approved_mit_license() -> None:
    license_text = (ROOT / "LICENSE").read_text()

    assert license_text.startswith("MIT License\n")
    assert "Copyright (c) 2026 Nerfagol" in license_text
    assert "Permission is hereby granted, free of charge" in license_text
    assert 'THE SOFTWARE IS PROVIDED "AS IS"' in license_text


def readme_section(text: str, topic: str) -> str:
    parts = re.split(r"^## +(.+)$", text, flags=re.MULTILINE)
    for title, body in zip(parts[1::2], parts[2::2], strict=True):
        if re.search(topic, title, re.IGNORECASE):
            return body
    raise AssertionError(f"Missing README section for {topic}")


def test_readme_covers_onboarding_topics() -> None:
    readme = (ROOT / "README.md").read_text()
    for topic in ("example|usage", "quick start|install", "deploy", "tools", "security|safety"):
        assert readme_section(readme, topic).strip()
    assert "docker compose up" in readme_section(readme, "quick start|install")
    assert "read-only" in readme_section(readme, "security|safety").lower()
    assert len(readme.splitlines()) <= 230


def test_readme_describes_supported_product_experience() -> None:
    readme = (ROOT / "README.md").read_text().lower()

    for expectation in (
        "structured account data",
        "not a browser dashboard",
        "demo",
        "live",
        "fourteen read-only tools",
        "sensitive financial data",
    ):
        assert expectation in readme


def test_readme_examples_map_only_to_supported_read_capabilities() -> None:
    readme = (ROOT / "README.md").read_text()
    examples = readme_section(readme, "example|usage").lower()

    for capability in (
        "account summary",
        "cash is available",
        "open positions",
        "pending orders",
        "transactions",
        "dividends",
    ):
        assert capability in examples
    for unsupported in ("forecast", "recommend", "should i buy", "tax report", "alert me"):
        assert unsupported not in examples


def test_root_readme_lists_exact_read_only_tool_surface() -> None:
    readme = (ROOT / "README.md").read_text()
    tools = readme_section(readme, "tools")
    documented = set(re.findall(r"`((?:get|list|search)_[a-z_]+)`", tools))

    assert documented == EXPECTED_TOOLS


def test_readme_and_linked_operator_guide_document_deployment_entrypoints() -> None:
    readme = (ROOT / "README.md").read_text()
    assert "](deploy/qnap/README.md)" in readme
    readme += (QNAP / "README.md").read_text()

    for command in (
        "docker compose up -d --build",
        "./deploy/qnap/deploy.sh mcp",
        "./deploy/qnap/verify.sh mcp",
        "./deploy/qnap/tunnel/prepare-secrets.sh init",
        "./deploy/qnap/tunnel/prepare-secrets.sh lock",
        "./deploy/qnap/deploy.sh tunnel",
        "./deploy/qnap/verify.sh tunnel",
    ):
        assert command in readme


def test_readme_explains_official_agent_skills_relationship() -> None:
    readme = (ROOT / "README.md").read_text().lower()

    assert "https://github.com/trading212-labs/agent-skills" in readme
    assert "not affiliated with or endorsed by trading 212" in readme
    assert "does not import or depend on agent-skills" in readme
    assert "includes trading actions" in readme


def test_focused_documents_own_configuration_security_and_development() -> None:
    configuration = (ROOT / "docs" / "configuration.md").read_text()
    security = (ROOT / "docs" / "security.md").read_text()
    development = (ROOT / "docs" / "development.md").read_text()

    for variable in (
        "T212_API_KEY",
        "T212_API_SECRET",
        "T212_ENV",
        "MCP_BIND_ADDRESS",
        "MCP_ALLOWED_HOSTS",
        "MCP_ALLOWED_ORIGINS",
    ):
        assert f"`{variable}`" in configuration

    for statement in (
        "nine fixed paths",
        "GET",
        "no generic",
        "OpenAI tunnel control plane",
        "tunnel-client on QNAP",
        "LAN-only Streamable HTTP",
    ):
        assert statement in security

    for command in ("pytest", "ruff check .", "mypy", "python -m build"):
        assert command in development


def test_all_root_readme_local_links_resolve() -> None:
    readme = (ROOT / "README.md").read_text()
    targets = re.findall(r"\]\(([^)]+)\)", readme)

    for target in targets:
        if "://" in target or target.startswith("#"):
            continue
        path = target.split("#", 1)[0]
        assert (ROOT / path).exists(), target


def test_root_readme_links_the_complete_deployment_kit() -> None:
    readme = (ROOT / "README.md").read_text()

    for target in (
        "LICENSE",
        "docs/configuration.md",
        "docs/mcp-tools.md",
        "docs/security.md",
        "docs/development.md",
        "docs/qnap-deployment.md",
        "docs/secure-mcp-tunnel.md",
        "deploy/qnap/README.md",
    ):
        assert f"]({target})" in readme


def test_security_guide_includes_the_private_tunnel_route() -> None:
    security = (ROOT / "docs" / "security.md").read_text()

    assert "](architecture.md)" in security
    architecture = (ROOT / "docs/architecture.md").read_text()
    for component in ("OpenAI Secure MCP Tunnel", "tunnel-client", "trusted LAN",
                      "trading212-MCP", "Trading 212 Public API"):
        assert component in architecture


@pytest.mark.parametrize("module", ["nas/check-mtls.sh", "docker/compose.sh", "tunnel/compose.sh"])
def test_partial_kit_aborts_before_compose(tmp_path: Path, module: str) -> None:
    project = _copy_deployment_tree(tmp_path)
    (project / "deploy" / module).unlink()
    (project / ".env").write_text("configured\n")
    docker, log = _fake_docker(tmp_path)
    result = subprocess.run(
        ["sh", str(project / "deploy/qnap/deploy.sh"), "mcp"],
        env=os.environ | {"DOCKER_BIN": str(docker), "DOCKER_LOG": str(log)},
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert module in result.stderr
    assert not log.exists()


def test_synthetic_cash_example_matches_documentation() -> None:
    example = json.loads((ROOT / "examples/cash.json").read_text())
    markdown = (ROOT / "docs/examples.md").read_text()
    assert example == json.loads(markdown.split("```json\n", 1)[1].split("```", 1)[0])
    assert set(example) == {"currency", "availableToTrade", "reservedForOrders", "inPies"}
