# Can a crypto carry study use public data?

**Yes, for historical research.** On 24 December 2026 I checked a common quarter of Binance spot, USDT perpetual, mark price and realized funding data for BTC, ETH, SOL, XRP, DOGE, ADA, LTC and BCH. The [machine-readable catalog](data-check.json) includes URL patterns, column conventions, counts, archive hashes and per-symbol checks. The [separate carry pilot](carry-pilot.md) tests one illustrative use. No orders were sent.

## What the audit established

| Check | Observed across 1 January to 31 March 2026 UTC |
|---|---|
| Archives | 8 assets × 3 months × 4 streams. All 96 ZIP files matched their published SHA-256 checksums. Total compressed size was 2,175,186 bytes. |
| Hourly prices | Each asset had 744, 672 and 744 rows by month in **each** of the three price series. All 51,840 rows passed exact timestamp ordering, interval and positive OHLC consistency tests. No missing or duplicate hours appeared. |
| Funding | Each asset had 93, 84 and 93 events. All 2,160 records matched the exchange's historical REST feed on timestamp and decimal rate. The observed interval was eight hours. Event times differed from the clock boundary by up to 14 milliseconds. |
| Funding valuation | All 2,160 REST records had positive settlement marks. **254 differed from the corresponding hourly mark open.** Use the event-specific mark for cash flows. |

The two formats come from the same venue. Agreement is a consistency check. It cannot establish that the historical values were available at a particular instant or that an order could have filled.

## Reproduce the checks
