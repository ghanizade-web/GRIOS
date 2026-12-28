# Iran Stock Intelligence — MCP Integration Plan

**Status:** Integration design committed on a feature branch; runtime connection NOT yet established.
**Target repository:** ghanizade-web/GRIOS
**Provider:** msmahdinejad/iran-bourse-mcp
**Decision date:** 2026-12-28

## 1. Deployment decision

Run the market-data collector on an Iran-hosted Linux VPS (preferred) or an always-on Linux host with verified access to TSETMC and Codal. Do not make GitHub-hosted runners the primary collector: the provider's installation guide warns that TSETMC/Codal commonly reject foreign IP addresses and explicitly recommends an in-Iran machine.

Keep GitHub Actions for tests, code review, orchestration that does not require Iranian exchange access, and report validation. The Iran host performs exchange/Codal retrieval and sends normalized, provenance-preserving observations to the existing GRIOS Supabase Data Hub over outbound HTTPS.

Do not expose the MCP stdio process directly to the public internet. Start with a local stdio client on the Iran host. If remote MCP access is later required, put an authenticated Streamable HTTP gateway or supported secure tunnel in front of it; enforce authentication, origin validation, TLS, rate limits, and audit logs.

## 2. Provider installation and connectivity acceptance

Repository: https://github.com/msmahdinejad/iran-bourse-mcp
Install guide: https://github.com/msmahdinejad/iran-bourse-mcp/blob/main/docs/llms-install.md

On the Iran host:

1. Install Python tooling and `uv`.
2. Run `uvx iran-bourse-mcp doctor`; preserve the full output and timestamp.
3. Run `uvx iran-bourse-mcp tools`; save the advertised tool names and schemas.
4. Call `market_status`, then `quote` for فولاد, and a market-wide `market_watch` or `top_movers` request.
5. Verify Tehran-local timestamps, Rial units, symbol identity, trading status, non-empty values, and source timestamps.
6. Test Codal financial statements and disclosures separately from quote endpoints.
7. Record each endpoint as CONNECTION_TESTED, DATA_RETRIEVAL_VERIFIED, DATA_VALIDATED, or PRODUCTION_MONITORED. Never collapse these states.

Expected commands (read-only):
```bash
uvx iran-bourse-mcp doctor
uvx iran-bourse-mcp tools
uvx iran-bourse-mcp call market_status --compact
uvx iran-bourse-mcp call quote symbol=فولاد --compact
uvx iran-bourse-mcp call top_movers kind=buy_queue limit=5 --compact
```

A successful health check is not proof that all tools, symbols, or historical ranges work. Capture HTTP status, provider error, retrieval time, source observation time, and coverage for each test.

## 3. GRIOS integration boundary

- GRIOS remains the analytical authority for source validation, fundamental/technical scoring, risk gates, and final opportunity classification.
- The Iran-hosted collector is a data acquisition adapter only; it must not produce autonomous buy orders or execute trades.
- Persist normalized records in the existing `public.grios_market_observations` Data Hub, subject to a reviewed schema migration. Preserve raw provider payloads or a durable raw reference, source tool, source timestamp, retrieval timestamp, symbol/instrument identity, units, currency, frequency, and validation state.
- Use a dedicated least-privilege ingestion credential if possible. Do not put Supabase service-role credentials in this public repository, client-side configuration, logs, or reports.
- Add idempotency keys and duplicate detection. Never convert a missing/failed response into a zero price or zero flow.
- Keep all provider-derived estimates explicitly labeled as estimates.

## 4. Minimum data domains

### Market and microstructure
- Market status and session calendar
- Daily OHLCV and adjusted/unadjusted price semantics
- Last trade and closing price, with timestamps
- Order book snapshots and queue data
- Trade/tick history and volume
- Market breadth, indices, sector classification
- حقیقی/حقوقی buy/sell value and volume, net flow
- Shareholder concentration and changes, where disclosed

### Fundamentals and corporate actions
- Codal statements, notes, and disclosures
- Revenue and sales trends (monthly and quarterly)
- Gross/operating/net margins
- EPS and earnings quality
- Operating cash flow, debt, working capital
- Capital increases, dividends, share count changes
- P/E, P/S, P/B and EV-based ratios only when inputs and formulas are explicit
- Sector-relative valuation and peer comparison

Fundamental periods must be aligned and comparable. Do not mix annual, YTD, quarterly, and TTM values. Track publication date and fiscal period independently.

## 5. Initial Iran equity scorecard (research-only)

Initial candidate weights; calibrate only after point-in-time backtesting:

| Component | Weight |
|---|---:|
| Fundamental quality and earnings trajectory | 25% |
| Valuation and margin of safety | 20% |
| Technical structure and price/volume confirmation | 25% |
| Verified حقیقی/حقوقی flow and market participation | 15% |
| Liquidity, volatility and downside risk | 10% |
| Data quality and freshness | 5% |

A missing component reduces evidence coverage; it is not silently imputed. Report both score and supported-weight coverage. No candidate is actionable if critical prices are stale, Codal data is mismatched, symbol identity is ambiguous, liquidity is inadequate, or invalidation/stop conditions cannot be defined.

Technical analysis must use explicit structural swing highs/lows and timestamped OHLCV. SMC labels (BOS, CHoCH, liquidity sweep, order block, FVG) require deterministic definitions and must not be inferred from a single candle. Fundamental and technical horizons must be reported separately.

## 6. Daily output contract

After Tehran market close and after source updates are available, publish a ranked watchlist (not an unconditional buy list):

- Top 5–10 qualified symbols, or an explicit NO QUALIFIED SETUP result
- Price and session date; data retrieval and observation timestamps
- Fundamental score, technical score, combined score, and evidence coverage
- Thesis, catalyst, sector context, and contradictory evidence
- Entry zone only when supported by valid price/volume structure
- Invalidation level, stop logic, targets, and risk/reward
- Liquidity and gap/limit-up/limit-down execution risks
- Confidence label and intended holding horizon
- Source citations/URLs and data-quality warnings

Every candidate must be classified LONG / WATCH / AVOID / UNCONFIRMED. A high numerical score cannot override stale data, missing invalidation, weak liquidity, or material contradictory evidence. No guaranteed-return language.

## 7. Operational schedule and monitoring

- Collect only during valid market sessions and after relevant data publication windows.
- Run a post-close full snapshot and a separate Codal disclosure scan.
- Use Asia/Tehran for all market-session dates and display Jalali and Gregorian dates.
- Monitor collector heartbeat, source availability, schema changes, freshness, symbol coverage, rejected rows, Supabase accepted rows, and last successful ingestion.
- Keep a daily run manifest with Git commit SHA, provider version, tool/schema inventory, start/end time, counts, failures, and validation summary.
- Backfill historical data only after verifying provider limits, pagination, corporate-action adjustments, and licensing/terms.

## 8. Security and operational constraints

- Store credentials only in the Iran host's secret manager or protected environment.
- Restrict SSH and outbound network access; patch the host; use a dedicated service account.
- Do not publish a public unauthenticated MCP endpoint.
- Do not store personal brokerage credentials or place trades.
- Review the provider's license, terms, rate limits, and redistribution constraints before production use.
- The provider is a third-party, unofficial data adapter; exchange/Codal source availability and semantics may change.

## 9. Current acceptance status

| Check | Status |
|---|---|
| GRIOS repository access | VERIFIED — read/write permission |
| Feature branch created | VERIFIED |
| Provider repository and install guide located | VERIFIED |
| Iran-host deployment selected | DESIGN DECISION |
| Provider installed on Iran host | NOT TESTED |
| `doctor` network check | NOT TESTED |
| MCP tool discovery | NOT TESTED |
| TSETMC quote retrieval | NOT TESTED |
| Codal retrieval | NOT TESTED |
| Supabase ingestion | NOT IMPLEMENTED / NOT TESTED |
| Daily ranking and report | NOT IMPLEMENTED |

## 10. Next execution gate

The owner must provide access to an Iran-hosted Linux machine (or arrange its provisioning) so the read-only provider checks can be run from an IP that can reach TSETMC and Codal. No credentials should be pasted into GitHub files or chat. Once the host is available, execute the provider doctor and sample calls, then implement the adapter and reviewed Supabase schema changes in a separate, testable commit.
