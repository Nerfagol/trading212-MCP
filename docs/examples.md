# Three questions to try

All examples use fictional data. The server returns structured fields. The MCP client writes the answer.

## How much cash is available to trade?

Call [`get_cash`](mcp-tools.md#get_cash) with no arguments. [Download the synthetic response](../examples/cash.json).

```json
{
  "currency": "GBP",
  "availableToTrade": 750,
  "reservedForOrders": 200,
  "inPies": 50
}
```

![Synthetic cash breakdown. £750 available, £200 reserved, £50 in Pies.](assets/cash.svg)

**Follow-up** — Which orders are still pending? Use `get_orders` to check. Cash totals alone cannot identify individual orders.

## Did I receive more dividends in June than in May?

Read `get_dividends` until the results cover both months. Group payments by month and currency. If the history is incomplete, say which dates are missing.

> June payments totalled £18 across three payments, up £6 from £12 in May.

## Did the number of open positions change this week?

Use `list_snapshots` to find two actual capture times. Retrieve both with `get_snapshot`, following all position pages. Count the distinct instruments in each capture.

> Monday at 08:00 UTC showed four open positions. Friday at 08:00 UTC showed five. Two instruments appeared and one disappeared.

A change between snapshots does not establish which trades took place. Check `get_order_history` for fills. If no earlier snapshot exists, report that the comparison is unavailable.
