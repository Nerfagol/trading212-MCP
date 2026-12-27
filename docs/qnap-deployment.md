# QNAP Deployment Guide

This guide deploys the server on QNAP Container Station as two independent,
Compose projects: the Trading 212 MCP service and the optional
outbound OpenAI tunnel client. It never configures a router, public listener,
reverse proxy, DNS record, or unrelated NAS service.

## Mutual TLS on the NAS

Native mTLS prevents reachable devices/apps without a trusted client certificate
from querying MCP. It uses the existing listener and containers. No public
ingress, port forwarding or OAuth server is needed. Your existing ChatGPT app
and tunnel ID continue to work.

Use a root/admin shell on the NAS and keep the protected environment files.
The root `.env` must contain the reserved LAN address in `MCP_BIND_ADDRESS`.
Build the updated MCP image before enabling mTLS. Replace the placeholder below:

```sh
mkdir -p deploy/qnap/secrets
chmod 700 deploy/qnap/secrets
sh deploy/qnap/prepare-mtls.sh deploy/qnap/secrets/mtls '<NAS_LAN_IP>'
touch deploy/qnap/mtls.enabled
./deploy/qnap/deploy.sh all
./deploy/qnap/verify.sh all
```

Recreating both services briefly interrupts discovery. The supplied scripts
include the mTLS overlays whenever `mtls.enabled` exists, including future
updates and snapshot deployments. Missing certificate files stop the operation;
there is no automatic plaintext fallback. Bare Compose commands do not select
these overlays: use the supplied scripts. Never remove the marker to work
around certificate errors. Preserve it alongside deployment state during updates.

MCP mounts its server identity, a separate health client identity and CA
certificate. The tunnel mounts only its client identity and CA certificate.
Private keys are mode0400, owned by UID10001 and mounted read-only. The CA key
remains mode0600 outside both mounts. Restrict and encrypt backups of these
files. Root/Docker administrators can still access keys.

Plain HTTP and HTTPS without a trusted client certificate must fail. Container
health and discovery use authenticated HTTPS. The tunnel uses `MCP_CLIENT_CERT`,
`MCP_CLIENT_KEY` and `CA_BUNDLE`, with CA and hostname verification enabled.
Verification never calls a financial tool.

The v0.0.18 tunnel `doctor` diagnostic omits the MCP client certificate from its
HTTP transport. For mTLS, verification instead checks the running client's
health/readiness/active polling after a required authenticated MCP startup
probe. The normal runtime transport supports the client certificate. Direct
authenticated tool discovery is checked separately inside MCP. Plain HTTP
deployments retain the existing doctor check.

Leaf certificates last 365 days. Verification fails when fewer than 90 days
remain; schedule renewal within nine months. Generate a fresh directory such as
`deploy/qnap/secrets/mtls.next` with the same NAS address. Retain the current
directory as a protected rollback copy, move the new directory to
`deploy/qnap/secrets/mtls`, then recreate both containers with `deploy.sh all`.
Recreation is required after replacing directories so mounts use the new keys.
Run `verify.sh all` and verify unauthenticated rejection again. This rotates the
private CA and all workload identities together.

Before migration retain previous images and matching public deployment files.
If activation fails, restore those files/images and explicitly remove the
marker to restore the earlier LAN-only HTTP deployment. That rollback removes
mTLS protection; prefer correcting certificate configuration.

For optional four-hour CSV collection in the MCP project, follow the
[snapshot setup guide](snapshots.md). Use `deploy.sh snapshots`,
`update.sh snapshots`, and `verify.sh snapshots` for that configuration.

## Prerequisites

- A QNAP NAS with Container Station and Docker Compose v2.
- SSH access to an account allowed to run Container Station's Docker CLI.
- A fixed NAS LAN address.
- Trading 212 credentials generated for the intended Demo or Live environment.
- For remote ChatGPT use, an existing Secure MCP Tunnel and runtime key.

The scripts detect Docker at
`/share/CACHEDEV1_DATA/.qpkg/container-station/bin/docker`, then fall back to
`docker` on `PATH`. Set `DOCKER_BIN` to an executable path on QNAP models with a
different Container Station layout.

## Persistent project directory

Use a persistent share rather than a home or temporary directory:

```sh
mkdir -p /share/Container/trading212-mcp
```

Transfer this repository into that directory. Do not transfer `.venv`, `.deps`,
build output, a developer-machine `.env`, logs, or any secret directory. Never
commit the NAS `.env` back to GitHub.

All commands below start from:

```sh
cd /share/Container/trading212-mcp
```

## Configure Trading 212 MCP

Create the root environment from the example and restrict it before entering
values:

```sh
cp .env.example .env
chmod 600 .env
```

Use a protected editor to enter the read-only Trading 212 key and secret
for the selected environment and set the NAS address.

```dotenv
T212_API_KEY=<enter value>
T212_API_SECRET=<enter value>
T212_ENV=live
MCP_BIND_ADDRESS=<NAS_LAN_IP>
MCP_PORT=8000
MCP_ALLOWED_HOSTS=127.0.0.1:*,localhost:*,[::1]:*,trading212-mcp:*,<NAS_LAN_IP>:*
MCP_ALLOWED_ORIGINS=http://127.0.0.1:*,http://localhost:*,http://[::1]:*
```

Use `T212_ENV=demo` for a Demo key and `live` for a Live key. Credentials are
environment-specific. `MCP_BIND_ADDRESS` must be the fixed NAS LAN address, not
`0.0.0.0`. Browser origins are not needed for normal MCP clients.

## Configure the tunnel client

The tunnel is optional for LAN-only clients. To configure it without placing
credentials in arguments or shell history:

```sh
./deploy/qnap/tunnel/prepare-secrets.sh init
```

Populate `deploy/qnap/tunnel/.env` and
`deploy/qnap/tunnel/secrets/control_plane_api_key` using a protected editor or
secure file transfer. Then lock ownership and modes:

```sh
./deploy/qnap/tunnel/prepare-secrets.sh lock
```

See [Secure MCP Tunnel](secure-mcp-tunnel.md) for the required values and
ChatGPT steps. The script never prompts for or reads a secret. This avoids
depending on `stty`, which may be absent from QNAP's shell.

## Deploy

Choose one explicit target:

```sh
./deploy/qnap/deploy.sh mcp
./deploy/qnap/deploy.sh tunnel
./deploy/qnap/deploy.sh all
```

`deploy.sh` validates Compose with `config --quiet`, builds the selected MCP or
tunnel image, and starts only the selected project. It does not stop, remove, or prune any
other container, volume, image, network, share, or QNAP configuration.

In Container Station, the expected containers are:

- `trading212-mcp`
- `openai-mcp-tunnel` when the tunnel is enabled

## Health and discovery

From a trusted LAN machine:

```sh
curl --fail --silent http://<NAS_LAN_IP>:8000/health
```

Expected response:

```json
{"status":"ok"}
```

The health route does not load Trading 212 credentials or call Trading 212.

On the NAS, run:

```sh
./deploy/qnap/verify.sh mcp
./deploy/qnap/verify.sh tunnel
./deploy/qnap/verify.sh all
```

`verify.sh` checks container state, health/readiness, LAN-only binding, exact
MCP tool discovery, tunnel port exposure, and authenticated tunnel `doctor`.
Raw doctor output is discarded. The script lists tool names but never invokes
them and never retrieves account, cash, or portfolio values.

For an optional real read-only smoke test, use MCP Inspector or ChatGPT to call
only `get_account`, `get_cash`, and `get_portfolio`. Treat their outputs as
sensitive financial data and do not place them in logs, issue reports, or CI.

## Update

Refresh the complete source checkout, including `deploy/` and `requirements/`. Keep the current containers running and preserve private files. For an image-only update with unchanged settings, save a recovery point before building.

```sh
sh deploy/qnap/rollback.sh save
./deploy/qnap/update.sh mcp
```

Run `./deploy/qnap/verify.sh mcp` once healthy, or `./deploy/qnap/verify.sh snapshots` when collection is enabled. For the separate tunnel use `./deploy/qnap/update.sh tunnel` and `./deploy/qnap/verify.sh tunnel`. The `all` target updates both projects.

## Roll back the MCP image

If the MCP update fails, keep the same checkout, Docker Compose version and private settings used for the save. Do not run a bare Compose restart. Run the following from the repository root.

```sh
sh deploy/qnap/rollback.sh restore
```

The save step verifies the running service, tags its image ID locally and writes configuration fingerprints under `deploy/qnap/secrets/`. A new save replaces the previous recovery point. Keep the backup tag until the update is verified.

Restore checks the saved tag and Compose hashes before replacing containers. It retains the selected TLS, snapshot and logging overlays, waits for health and runs verification. It never rebuilds or pulls. If configuration changed, stop and recover the original settings. Do not remove the TLS marker. This procedure requires Compose support for `config --hash`, `up --wait` and `--wait-timeout`.

This is an image rollback only. It does not restore source files, credentials, certificates, historical data or the separate tunnel. Back up private state separately. Do not use it to migrate settings or roll back across incompatible storage versions.

Changing either pinned tunnel input is a reviewed source change. Restore the
tunnel Dockerfile and Compose configuration from the same reviewed revision,
then run `update.sh tunnel` and `verify.sh tunnel`. Restoring Compose alone does
not roll back a pin stored in the Dockerfile. A pre-upgrade installation that
used the official image directly requires its matching deployment files instead.

## LAN-only checks

Container Station should show host port 8000 bound to `<NAS_LAN_IP>`, not every
interface. The tunnel Compose file uses host networking only so it can reach
that LAN-bound host listener; it publishes no ports and binds its admin server
to `127.0.0.1:18080`.

Do not:

- create a router port forward for 8000 or 18080;
- bind either service to a public or wildcard address;
- create a public DNS record, reverse proxy, or third-party tunnel;
- expose the tunnel admin UI remotely;
- run broad `docker system prune`, volume prune, or network prune commands; or
- modify unrelated Container Station applications.
