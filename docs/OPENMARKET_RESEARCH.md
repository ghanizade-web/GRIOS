# OpenMarket research integration

OpenMarket is available to the research assistant through its connected tools.
The deployed scanner cannot call those tools directly. This optional bridge
accepts a user-authorized `metric_get` JSON export and adds a compact,
venue-specific research section to the legacy scanner report.

## Use

1. In the connected assistant, request `metric_get` for an exact symbol,
   exchange and interval. Export its structuredContent (or its `data` object)
   to a local JSON file. Preserve `asOf`, `selector`, units and
   `data_age_seconds`.
2. Inspect it with `python openmarket_research.py path/to/export.json`
   or add `--json` for normalized output.
3. Set `GRIOS_OPENMARKET_EVIDENCE_PATH` to the export path when running
   `python scanner.py`. Without the variable the scanner is unchanged.
   The scanner writes an OpenMarket audit file when the export is valid.

The bridge supports price, RSI, ATR, funding rate, open interest,
open-interest change and volume when their expected units match. It rejects
invalid, future-dated, duplicate and older-than-15-minute metrics. The age
includes the time since export. Funding is percent per 8 hours. Metrics
belong to the selected listing and interval. A forming bar can change.
Missing metrics are omitted. The data is not combined with spot rankings.

## Research use

Use market screens to discover candidates, metric screens to narrow a defined
universe, and points for candle, funding, open-interest or liquidation
history where supported. Inspect exchange, contract, interval, coverage and
observation age. Compare derivatives with spot and independent evidence.
Funding, open interest and liquidations are positioning proxies and do not
identify institutional buyers. A price move alone cannot establish a catalyst.
Use charts and alerts for review and monitoring when requested. Respect source
licensing and avoid committing provider exports to this public repository.

The canonical daily publication pipeline is maintained in market-pulse.
This bridge does not change its schedule or publication settings. It requires
an explicit export for each run; it provides no unattended OpenMarket feed.
No order execution, validated alpha, or calibrated G-Score is implied.

## Verification

Run `python -m unittest discover -s tests -p 'test_openmarket_research.py'`.
