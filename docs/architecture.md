# How a request reaches Trading 212

A local client can call the server directly. For ChatGPT, the tunnel client opens an outbound connection from the private network. Both routes reach the same MCP endpoint.

```mermaid
flowchart LR
    Remote["ChatGPT / remote MCP client<br/>No Trading 212 credentials"]
    OpenAI["OpenAI Secure MCP Tunnel"]

    subgraph Private["Private / trusted environment"]
        Local["Local MCP client"]
        Tunnel["tunnel-client"]
        Server["trading212-MCP<br/>Trading 212 credentials stay here"]

        Local -->|"loopback / trusted LAN"| Server
        Tunnel -->|"private /mcp"| Server
    end

    API["Trading 212 Public API<br/>allowlisted GET endpoints"]

    Remote -->|"remote MCP"| OpenAI
    OpenAI <-->|"outbound-initiated HTTPS"| Tunnel
    Server -->|"Basic auth · GET only"| API
```

## What crosses each boundary

1. The MCP client requests a named tool. For example, `get_cash` takes no arguments.
2. The server authenticates to Trading 212 and reads the account summary. It returns only the currency and three cash fields for this tool. See the [worked example](examples.md).
3. The client receives the result and can pass it to a model. Choose a client you trust with financial data. Keeping the credentials local does not keep the answer local.

## Optional history

The [collector](snapshots.md) writes account totals and positions to private CSV storage every four hours. The MCP server mounts that history read-only. Both snapshot tools read local files without contacting Trading 212. Collection starts when you enable it.

See [security controls](security.md), [QNAP networking](qnap-deployment.md) and [tunnel setup](secure-mcp-tunnel.md).
