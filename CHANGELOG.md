# Changelog

Highlights from tagged releases. Dates refer to the Git tags.

## [0.2.3](https://github.com/Nerfagol/trading212-MCP/compare/v0.2.2...v0.2.3) · 2026-12-27

- Updated the Python dependency locks and required patched BusyBox, Kerberos, SQLite and zlib packages in the MCP image.
- Rebuilt the private tunnel from OpenAI's verified v0.0.23 sources with updated Go networking libraries, OpenTelemetry and patched BusyBox.
- Updated the documentation checks to use patched versions of parse5 and KaTeX.
- Added a verified local image rollback for QNAP and a compatibility guide for NAS hosts.
- Direct Python launches now bind to loopback. Set `MCP_LISTEN_HOST` explicitly for trusted LAN use. Docker host publishing is unchanged.
- Updated the README, financial illustrations, synthetic examples and architecture diagram.

### Migration

- Update the whole checkout, including `deploy/` and `requirements/`. Preserve private files and existing QNAP commands.
- Replace `requirements-dev.txt`, `requirements-build.txt` and `requirements.txt` with `requirements/dev.txt`, `requirements/build.txt` and `requirements/runtime.txt` respectively.
- Replace the manual snapshot overlay path `docker-compose.snapshots.yml` with `deploy/docker/compose.snapshots.yml`. Keep the root Compose file first. See [snapshot instructions](docs/snapshots.md).

## [0.2.2](https://github.com/Nerfagol/trading212-MCP/compare/v0.2.1...v0.2.2) · 2026-12-12

- Updated BusyBox and other container dependencies for security fixes.
- Refreshed the Python dependencies and tunnel runtime.

## [0.2.1](https://github.com/Nerfagol/trading212-MCP/compare/v0.2.0...v0.2.1) · 2026-11-17

- Fixed tunnel startup and adopted a patched tunnel runtime.
- Added guided issue forms with reminders to keep account data private.

## [0.2.0](https://github.com/Nerfagol/trading212-MCP/compare/v0.1.0...v0.2.0) · 2026-10-25

- Expanded the server from eight to fourteen tools with instrument search, exchanges, Pies and local snapshots.
- Added optional four-hour portfolio captures and mutual TLS for the MCP listener.

## [0.1.0](https://github.com/Nerfagol/trading212-MCP/tree/v0.1.0) · 2026-08-16

- Introduced eight read-only tools covering the account, cash, positions, orders, transactions and dividends.
