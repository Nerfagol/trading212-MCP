# ![Trading 212 MCP Server – self-hosted, read-only access](docs/assets/banner.svg)

[![CI](https://github.com/Nerfagol/trading212-MCP/actions/workflows/ci.yml/badge.svg)](https://github.com/Nerfagol/trading212-MCP/actions/workflows/ci.yml) [![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](pyproject.toml) [![License: MIT](https://img.shields.io/badge/License-MIT-2F855A.svg)](LICENSE)

Ask ChatGPT or another Model Context Protocol (MCP) client about your Trading 212 Invest account or Stocks ISA. This self-hosted server can read your account but cannot trade.

[Quick start](#-quick-start-build-the-current-source) · [Examples](docs/examples.md) · [Tool reference](docs/mcp-tools.md) · [Security](docs/security.md) · [Changelog](CHANGELOG.md)

## 📊 What this gives you

Check available cash, review orders and dividends, or compare two saved portfolio snapshots. Your MCP client is the interface. This is not a browser dashboard.

## 💬 Example questions

> **How much cash is available to trade, and where is the rest?**
>
> **£750** is available to trade. The remaining £250 is split between pending orders and Pies.

![Synthetic breakdown showing £750 available, £200 reserved for orders and £50 in Pies.](docs/assets/cash.svg)

*Fictional example using [`get_cash`](docs/examples.md). All amounts are synthetic.*

- Give me an account summary and list open positions by value.
- Which transactions were deposits? How much did I receive in dividends?

## 🔒 Read-only by design

**Read-only by construction.** The server makes only allowlisted GET requests to Trading 212.
It cannot buy, sell, place, create, cancel, update, or modify orders.

**API keys stay on your server.** The model never receives your Trading 212 credentials.
Your client does receive sensitive financial data. Keep results out of public chats, issues and logs.

```mermaid
flowchart LR
    A[ChatGPT] --> B[OpenAI Secure MCP Tunnel]
    B --> S[Trading 212 MCP server]
    C[Local MCP client] --> S
    S -->|GET only| D[Trading 212 API]
```

The optional tunnel opens an outbound connection from your network.
See [how requests and credentials travel](docs/architecture.md).

## ✅ What to expect

Fourteen read-only tools return structured account data. History tools return one page per call.
Start with Demo credentials before connecting a Live account.

## 🚀 Choose your deployment

| Environment | Start here |
| --- | --- |
| Local computer or Linux server | Docker Engine and Compose v2, bound to loopback by default |
| NAS with Docker Compose | [Check compatibility](docs/compatibility.md) before deploying |
| ChatGPT access | [OpenAI Secure MCP Tunnel](docs/secure-mcp-tunnel.md) with an outbound connection |

On a remote host, `127.0.0.1` means the server itself. Run the health check there.
For an existing QNAP installation, keep using its deployment scripts so updates retain storage and mutual TLS.

## 🐳 Quick start: build the current source

Prerequisites: Git, Docker Engine, Docker Compose v2, and Trading 212 Demo API
credentials.

```bash
git clone https://github.com/Nerfagol/trading212-MCP.git
cd trading212-MCP
cp .env.example .env
chmod 600 .env
# Edit .env. Start with a Demo key and T212_ENV=demo.
docker compose up -d --build
curl --fail --silent http://127.0.0.1:8000/health
```

Connect your client to `http://127.0.0.1:8000/mcp`. The health check verifies the server without contacting Trading 212. Ask for available cash to test Demo access.

[Compose defaults](docs/configuration.md) include loopback binding, a non-root user, a read-only filesystem, dropped capabilities and `no-new-privileges`.
Prefer a prebuilt image? Follow the [published-image guide](docs/releasing.md#install-the-published-image).

## 🗄️ Deploy on QNAP

Using Container Station? Follow the [QNAP setup guide](docs/qnap-deployment.md) to protect `.env` and bind to a fixed LAN address before running these commands.

```sh
./deploy/qnap/deploy.sh mcp
./deploy/qnap/verify.sh mcp
```

## 🔐 Connect ChatGPT securely

The commands below are for the QNAP deployment kit. Check the [tunnel prerequisites](docs/secure-mcp-tunnel.md) before preparing private files on the NAS.

```sh
./deploy/qnap/tunnel/prepare-secrets.sh init
# Populate the protected files without putting values in shell history.
./deploy/qnap/tunnel/prepare-secrets.sh lock
./deploy/qnap/deploy.sh tunnel
./deploy/qnap/verify.sh tunnel
```

Keep port 8000 private. Enable [mutual TLS](docs/qnap-deployment.md#mutual-tls-on-the-nas) to restrict access to trusted client certificates.

## Optional snapshots

The [snapshot collector](docs/snapshots.md) saves totals and positions every four hours. It cannot backfill earlier history. Only the collector writes to storage.

## 🧰 MCP tools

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

## 📚 Documentation

[Browse the guides](docs/README.md) · [Repository layout](docs/development.md#repository-layout)

- [Configuration](docs/configuration.md) · [QNAP commands](deploy/qnap/README.md) · [Snapshots](docs/snapshots.md)
- [Development and MCP Inspector](docs/development.md) · [Releases](docs/releasing.md) · [Directory submissions](docs/directory-submissions.md)

## Official resources

- [Trading 212 Public API](https://docs.trading212.com/api)
- [Trading 212 agent-skills repository](https://github.com/trading212-labs/agent-skills)
- [Model Context Protocol Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [Official MCP Registry](https://modelcontextprotocol.io/registry/about)
- [OpenAI Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels)
- [Connect an MCP server to ChatGPT](https://developers.openai.com/plugins/deploy/connect-chatgpt)

The official Trading 212 agent-skills repository informed the API research for
this project. It includes trading actions. This project does not import or depend on agent-skills
and intentionally implements only allowlisted GET operations.

## Disclaimer

This independent project is not affiliated with or endorsed by Trading 212.
Trading 212 names are used only to describe interoperability. This software is
not financial advice. Review its source, permissions, and network boundary
before connecting an account.

## License

Licensed under the [MIT License](LICENSE).
