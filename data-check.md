# Can a crypto carry study use public data?

**Yes, for historical research.** On 24 December 2026 I checked a common quarter of Binance spot, USDT perpetual, mark price and realized funding data for BTC, ETH, SOL, XRP, DOGE, ADA, LTC and BCH. The [machine-readable catalog](data-check.json) includes URL patterns, column conventions, counts, archive hashes and per-symbol checks. The [separate carry pilot](carry-pilot.md) tests one illustrative use. No orders were sent.

## What the audit established

| Check | Observed across 1 January to 31 March 2026 UTC |
|---|---|
| Archives | 8 assets × 3 months × 4 streams. All 96 ZIP files matched their published SHA-256 checksums. Total compressed size was 2,175,186 bytes. |
| Hourly prices | Each asset had 744, 672 and 744 rows by month in **each** of the three price series. All 51,840 rows passed exact timestamp ordering, interval and positive OHLC consistency tests. No missing or duplicate hours appeared. |
