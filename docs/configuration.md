# Configuration

The server reads its configuration from environment variables. It does not use
a database or configuration dashboard, and credentials must never be committed
to the repository.

## Trading 212 credentials

Create API credentials in the Trading 212 web or mobile app under
**Settings > API (Beta)** while viewing the intended Demo or Live account.
Trading 212 shows the API secret once, so store it in the protected deployment
environment immediately.

Use only the read permissions required by the tools you plan to enable:
account data, portfolio, history, and optional read-order access. Do not enable
trading or order-management permission when it is offered separately. See the
[MCP tool reference](mcp-tools.md) for the likely permission per tool and the
official [API key instructions](https://helpcentre.trading212.com/hc/en-us/articles/14584770928157-Trading-212-API-key).

## Environment variables

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `T212_API_KEY` | yes | none | Trading 212 API key identifier |
| `T212_API_SECRET` | yes | none | Trading 212 API secret |
| `T212_ENV` | no | `demo` | Trading 212 environment: `demo` or `live` |
| `MCP_LISTEN_HOST` | Python process | `127.0.0.1` from source | IPv4 listener. The Docker image sets `0.0.0.0` internally. |
| `MCP_BIND_ADDRESS` | Compose only | `127.0.0.1` | Host address where Docker publishes port 8000 |
| `MCP_PORT` | Compose only | `8000` | Published host port |
| `MCP_ALLOWED_HOSTS` | no | local and container hosts | Comma-separated MCP Host-header allowlist |
| `MCP_ALLOWED_ORIGINS` | no | local HTTP origins | Comma-separated browser Origin allowlist |
| `T212_SNAPSHOT_DIR` | snapshot reader/collector | unset | Container/process CSV directory; overlay sets `/snapshots` |
| `T212_SNAPSHOT_HOST_DIR` | snapshot Compose only | `./data/snapshots` | Existing private host directory mounted into both services |
| `T212_LOG_DIR` | no | unset | Private process directory for fixed operational event logs; log overlay sets `/logs` |
| `T212_LOG_HOST_DIR` | logging overlay | none | Existing private host directory for rotating operational logs |
| `MCP_TLS_DIR` | no | unset | Directory containing server, CA and health-client identities; enables mandatory client-certificate verification |

See [CSV snapshots](snapshots.md) for opt-in setup, four-hour UTC scheduling, and
storage permissions. Snapshot tools remain discoverable when storage is unset.
They return a configuration error until storage is explicitly enabled. On QNAP,
private host paths can be set in ignored `deploy/qnap/storage.conf` without
editing the credential file. Use the supplied scripts so configured overlays
remain active on updates.

See [native mTLS](qnap-deployment.md#mutual-tls-on-the-nas) for the exact
certificate layout and renewal procedure. Its marker and private keys are NAS
deployment state, not package contents. With mTLS active, both `/mcp` and
`/health` require verified HTTPS and a trusted client certificate; plain `curl`
examples below apply to the default loopback HTTP setup.

Start from the sanitized template:

```bash
cp .env.example .env
chmod 600 .env
```

Edit `.env` with a protected editor. The file is ignored by Git and excluded
from the Docker build context. Never print it in logs, issue reports, or support
requests.

## Demo and Live

Demo and Live credentials are environment-specific. A Demo key works only with
`T212_ENV=demo`; a Live key works only with `T212_ENV=live`.

Demo is the recommended first-run environment. Selecting Live changes only the
fixed Trading 212 API base URL. It does not add a write operation or change the
MCP tool surface.

## Local Docker

Docker Compose publishes the service on loopback by default:

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
curl --fail --silent http://127.0.0.1:8000/health
```

Expected health response:

```json
{"status":"ok"}
```

Local endpoints:

- MCP: `http://127.0.0.1:8000/mcp`
- Health: `http://127.0.0.1:8000/health`

## Run from source

Python 3.12 or later is required:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
set -a
. ./.env
set +a
python -m trading212_mcp.server
```

Running from source listens on `127.0.0.1:8000` by default. To opt in to LAN access, set `MCP_LISTEN_HOST` to a specific trusted interface IPv4 address and review access controls first. `MCP_BIND_ADDRESS` only affects Compose port publishing.

The Docker image sets `MCP_LISTEN_HOST=0.0.0.0` inside its network namespace. Compose still publishes on host loopback by default. Keep the internal listener unchanged in Docker.

## Network binding and request validation

`MCP_BIND_ADDRESS` controls the Docker host-side listener. Keep the local
default `127.0.0.1` unless a trusted LAN client must connect. On QNAP, use the
NAS's fixed LAN address rather than `0.0.0.0`, then add that address with `:*`
to `MCP_ALLOWED_HOSTS`.

`MCP_ALLOWED_HOSTS` validates the HTTP Host header. It is not a client-IP
firewall. Restrict client reachability with the bind address, NAS firewall, and
LAN segmentation as appropriate.

Normal non-browser MCP clients send no Origin header. Add an origin to
`MCP_ALLOWED_ORIGINS` only when a trusted browser-based client requires it.
The server enables Host and Origin validation to reduce DNS-rebinding risk.

For the complete NAS values and deployment procedure, see the
[QNAP deployment guide](qnap-deployment.md).

## Health endpoint

`GET /health` returns only `{"status":"ok"}`. It does not load Trading 212
credentials, contact Trading 212, disclose configuration, or return financial
data.
