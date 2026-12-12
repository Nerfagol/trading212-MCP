# QNAP Deployment Kit

Update the complete source tree, including all of `deploy/`. The commands below load shared modules outside `deploy/qnap/`. Keep existing credentials, certificates and storage settings in place.

This directory contains sanitized operations for the Trading 212 read-only MCP
server and optional OpenAI Secure MCP Tunnel. It contains no credentials,
tunnel identity, deployed NAS address, or financial data.

## Guides

- [MCP tool reference](../../docs/mcp-tools.md)
- [QNAP deployment guide](../../docs/qnap-deployment.md)
- [Secure MCP Tunnel](../../docs/secure-mcp-tunnel.md)
- [CSV snapshot setup](../../docs/snapshots.md)

For optional four-hour CSV collection, prepare the private directory in the
snapshot guide and use `./deploy/qnap/deploy.sh snapshots`,
`./deploy/qnap/update.sh snapshots`, and `./deploy/qnap/verify.sh snapshots`.
The MCP container reads the mount; the separate collector writes it. Existing
`mcp` and `all` deploy/update targets preserve this setup while the collector
container exists. Keep the same overlay when using Compose directly.

## First deployment

Configure the root `.env` as described in the QNAP guide. For the tunnel:

```sh
./deploy/qnap/tunnel/prepare-secrets.sh init
# Populate the protected files with an editor or secure file transfer.
./deploy/qnap/tunnel/prepare-secrets.sh lock
```

Deploy and verify:

```sh
./deploy/qnap/deploy.sh all
./deploy/qnap/verify.sh all
```

Select only one service when required:

```sh
./deploy/qnap/deploy.sh mcp
./deploy/qnap/deploy.sh tunnel
./deploy/qnap/verify.sh mcp
./deploy/qnap/verify.sh tunnel
```

## Update

Before an image-only update, run `sh deploy/qnap/rollback.sh save` from the project root while the known-good service is running. For recovery use `sh deploy/qnap/rollback.sh restore`. Read [the prerequisites and limits](../../docs/qnap-deployment.md#update) first. The tunnel is separate.

Use [native mutual TLS](../../docs/qnap-deployment.md#mutual-tls-on-the-nas) to
require trusted client certificates on the existing MCP listener. Preserve the
private `mtls.enabled` marker and certificate directories across updates.
For external history/log paths, copy `storage.conf.example` to private ignored
`storage.conf`, configure existing owner-only directories, and deploy the
`snapshots` target. The scripts retain these overlays on subsequent updates.

```sh
./deploy/qnap/update.sh all
./deploy/qnap/verify.sh all
```

`deploy.sh`, `update.sh`, and `verify.sh` operate only on these two named
projects. `prepare-secrets.sh` creates or locks local protected files without
reading or printing their values. None of the scripts prunes Docker resources,
changes QNAP configuration, invokes a Trading 212 tool, or opens a public port.

Never run deployment commands from a public checkout containing populated
`.env` or `secrets` files. Those files are ignored, but they remain sensitive
local state and should be backed up only through an encrypted process.
