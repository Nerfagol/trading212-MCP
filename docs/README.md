# Documentation

| Goal | Guides |
| --- | --- |
| Get started | [Compatibility](compatibility.md) · [Quick start](../README.md#-quick-start-build-the-current-source) · [Configuration](configuration.md) |
| Ask questions | [Worked examples](examples.md) · [Synthetic JSON](../examples/cash.json) · [Tool reference](mcp-tools.md) |
| Understand access | [Request flow](architecture.md) · [Security design](security.md) |
| Operate a NAS | [QNAP installation](qnap-deployment.md) · [Operator commands](../deploy/qnap/README.md) · [Snapshots](snapshots.md) · [ChatGPT tunnel](secure-mcp-tunnel.md) |
| Develop and release | [Layout and tests](development.md) · [Releases](releasing.md) · [Directory submissions](directory-submissions.md) |

## Upgrading an existing NAS

Update the whole source checkout together, including all of `deploy/`. Keep private files in place. Existing commands still run from `deploy/qnap/`. The shared shell modules under `deploy/docker/`, `deploy/nas/` and `deploy/tunnel/` are internal helpers.
