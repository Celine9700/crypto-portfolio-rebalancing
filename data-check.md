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

1. For each symbol and month, substitute `{s}` and `{m}` in each catalog path and prepend `archive_base`. For example, the January BTC files cover [spot trades aggregated hourly](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2026-01.zip), [perpetual bars](https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2026-01.zip), [marks](https://data.binance.vision/data/futures/um/monthly/markPriceKlines/BTCUSDT/1h/BTCUSDT-1h-2026-01.zip) and [funding](https://data.binance.vision/data/futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2026-01.zip). Append `.CHECKSUM` to each URL and compare the first token with SHA-256 of the ZIP and the stored digest. Save revisions separately. [Binance's archive guide](https://github.com/binance/binance-public-data/) explains file publication and revisions.
2. Read the spot CSV without a header and its times as microseconds. The perpetual and mark CSVs contain a header and millisecond times. Normalize to UTC integers, retaining the native precision. Require one open at each UTC hour and a closing timestamp one native time unit before the next hour. Require a positive low and a high at least as large as open and close. Check the low is no larger than either. Distinguish trade prices from valuation marks.
3. Funding files contain `calc_time` in milliseconds, `funding_interval_hours` and `last_funding_rate` as a decimal fraction. Compare exact event times and rates with the [funding history endpoint](https://fapi.binance.com/fapi/v1/fundingRate?symbol=BTCUSDT&startTime=1767225600000&endTime=1775001599999&limit=1000), changing the symbol for each asset. Use `fundingTime`, `fundingRate` and `markPrice`. Rounding to hours was used only to check expected coverage. Retain precise timestamps for joins. For longer samples, paginate and allow for changes in funding frequency. See the [official USDⓈ-M market data API](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data).
4. [Current exchange metadata](https://fapi.binance.com/fapi/v1/exchangeInfo) identified all eight futures as linear perpetuals with the named coin as base and USDT as quote and margin. Express price in USDT per coin. Match spot and futures exposure in base units after applying the relevant contract specification, tick, lot and multiplier. This check does not recover historical order filters or demonstrate point-in-time membership. See [contract specifications](https://www.binance.com/en/support/faq/detail/360033161972).

## Prevent look-ahead in a 24-hour study

**Time of knowledge.** An archive creation date, download date and settlement timestamp refer to different events. The archive contains realized rates and no history of when users first saw a forecast or received final numbers. Never use a later payment as a contemporaneous feature. Keep separate event and assumed availability timestamps. For example, decide at 01:05 UTC on information through 00:59:59.999999, requiring at least five minutes of assumed reporting delay. Use the 02:00 trade opens as price proxies, exiting at 02:00 the next day. Vary the reporting delay. Drop origins without a full forward window or fetch the next partition. Actual transmission delays were unavailable.
