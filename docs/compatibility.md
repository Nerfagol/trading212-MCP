# Deployment compatibility

Choose the host first. ChatGPT connectivity is an optional second step.

| Host | What the project provides | Verification |
| --- | --- | --- |
| Local Docker or Linux server | Root Compose project and a loopback health check | Automated configuration checks and image builds. Verify networking on the target host. |
| QNAP with Container Station | [NAS deployment kit](qnap-deployment.md) for installation, updates, verification, mutual TLS and snapshots | Script tests use a simulated Docker CLI. They do not certify a particular firmware version. |
| Synology with Container Manager | Candidate for the standard Compose route | Untested. No Synology-specific installer. |
| Other NAS with Docker Compose v2 | Candidate for the standard Compose route | Untested. Check the engine, permissions and networking locally. |

## First run on a new host

1. Check that `docker version` can reach the engine and `docker compose version` reports Compose v2. A container UI alone does not establish compatibility.
2. Use the [quick start](../README.md#-quick-start-build-the-current-source) from the repository root with protected Demo credentials. Before starting, run `docker compose config --quiet` to validate without printing expanded secrets.
3. Run the health check on the Docker host. Check `docker compose port trading212-mcp 8000` for the expected loopback binding. A successful health check does not verify broker access.
4. Use a trusted local MCP client to discover the tools and request Demo cash. See [configuration](configuration.md) before enabling LAN access.

Keep the server off the public internet. An allowlist of HTTP hosts does not authenticate clients. For remote access, review the [security model](security.md) and [tunnel guide](secure-mcp-tunnel.md). The supplied tunnel uses host networking and has its own prerequisites.

## Existing QNAP installations

Continue to use the [QNAP commands](../deploy/qnap/README.md). Keep the existing project directory, certificate files, storage settings and private data in place. A plain Compose restart can omit overlays selected by the scripts.
