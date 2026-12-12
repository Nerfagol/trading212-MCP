# ![Trading 212 MCP Server – self-hosted, read-only access](docs/assets/banner.svg)

[![CI](https://github.com/Nerfagol/trading212-MCP/actions/workflows/ci.yml/badge.svg)](https://github.com/Nerfagol/trading212-MCP/actions/workflows/ci.yml) [![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](pyproject.toml) [![License: MIT](https://img.shields.io/badge/License-MIT-2F855A.svg)](LICENSE) [![Latest release](https://img.shields.io/github/v/release/Nerfagol/trading212-MCP)](https://github.com/Nerfagol/trading212-MCP/releases/latest)

Ask ChatGPT or another Model Context Protocol (MCP) client about your Trading 212 Invest account or Stocks ISA. This self-hosted server gives you **read-only** access to your portfolio, cash and dividends.

[Quick start](#quick-start) · [Deployment](#deployment) · [Tools](#available-tools) · [Security](#security) · [Guides](docs/README.md)

## Example

> **How much cash is available to trade?**
>
> £750 is available. Pending orders reserve £200 and Pies hold £50.

![Fictional cash breakdown. £750 available, £200 reserved, £50 in Pies.](docs/assets/cash.svg)

[See the synthetic tool response](docs/examples.md) or try “Give me an account summary with open positions” and “Show recent transactions and dividends”.

## Quick start

For a new local installation, use Git, Docker Engine and Compose v2. Start with Demo credentials before connecting a Live account.

```sh
git clone https://github.com/Nerfagol/trading212-MCP.git
cd trading212-MCP
cp .env.example .env
chmod 600 .env
```

Enter your Demo key and secret in [`.env`](docs/configuration.md) and keep `T212_ENV=demo`.

```sh
docker compose up -d --build
curl --fail --silent http://127.0.0.1:8000/health
```

Expect `{"status":"ok"}`. This checks the server without contacting Trading 212. Connect your MCP client to `http://127.0.0.1:8000/mcp` and ask about cash to verify Demo access.

## Deployment

| Environment | Where to start |
| --- | --- |
| Local Docker or Linux server | [Build from source](#quick-start) or [use a published image](docs/releasing.md#install-the-published-image). Loopback means the Docker host itself. |
| NAS with Docker Compose | [Check compatibility](docs/compatibility.md). For QNAP Container Station, follow the [setup guide](docs/qnap-deployment.md). |
| ChatGPT | [OpenAI Secure MCP Tunnel](docs/secure-mcp-tunnel.md) uses an outbound connection. Keep port 8000 private. |

**Existing QNAP installations** should use the [deployment commands](deploy/qnap/README.md) to retain mutual TLS and storage settings. [Save a rollback point](docs/qnap-deployment.md#update) before updating.

## Security

**Read-only by construction.** The server makes only allowlisted GET requests to Trading 212. It cannot buy, sell, place, create, cancel, update, or modify orders.

**API keys stay on your server.** The model never receives your Trading 212 credentials. Your client receives sensitive financial data. Keep responses out of public chats, logs and issues.

```mermaid
flowchart LR
    A[ChatGPT] -->|MCP| B[Secure MCP Tunnel]
    B -->|Private MCP| S[MCP server]
    C[Local client] -->|MCP| S
    S -->|GET only| D[Trading 212 API]
    S -->|Read only| E[(Optional snapshots)]
```

The default Compose service uses a non-root user, a read-only filesystem, dropped capabilities and `no-new-privileges`. Review [data flow](docs/architecture.md) and [security controls](docs/security.md) before enabling network access.

## Available tools

Fourteen read-only tools return structured account data to your MCP client. This is not a browser dashboard. History calls return one page at a time. [Tool arguments and examples](docs/mcp-tools.md).

| Tool | What it reads |
| --- | --- |
| `get_account` | Account currency, value, cash, cost, and profit/loss summary |
| `get_cash` | Available, reserved, and pie cash |
| `get_portfolio` | Every currently open position |
| `get_position` | One position by exact Trading 212 ticker |
| `get_orders` | Current pending orders and execution state |
| `get_order_history` | Historical orders and fills |
| `get_transactions` | Deposits, withdrawals, fees, and transfers |
| `get_dividends` | Paid dividends |
| `search_instruments` | Instruments matching ticker, name, or ISIN |
| `get_exchanges` | Exchange metadata and schedules |
| `get_pies` | Existing pies |
| `get_pie` | One pie's settings and instruments |
| `list_snapshots` | Saved capture times and account totals |
| `get_snapshot` | Saved summary and paginated positions |

## Documentation

[All guides](docs/README.md) · [Snapshots](docs/snapshots.md) · [Development](docs/development.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)

The official [Trading 212 agent-skills project](https://github.com/trading212-labs/agent-skills) includes trading actions. This server does not import or depend on agent-skills.

This independent project is not affiliated with or endorsed by Trading 212. It does not provide financial advice.
