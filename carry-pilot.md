# Does it help to pick the two coins with the highest funding rates?

Each morning I compared two ways to pick coins. One picked the two with the highest funding rates over the past day. The other split the money evenly across all eight. In both cases I bought the coins and sold the same quantity in perpetual futures.

**Both lost money after trading costs.** Over 88 days, the two-coin portfolio lost about $3.49 per day for every $10,000 in coins. Holding all eight lost about $4.34. The difference was 0.8531 basis points a day. One basis point (bp) is $1 per $10,000.

## Where the daily gains and losses came from

| Component, basis points | Top two | Equal eight |
|---|---:|---:|
| Funding received, net of payments | +0.2696 | −0.3253 |
| Basis change from matched price exposure | +0.2339 | −0.0213 |
| Gross | +0.5035 | −0.3467 |
| Hypothetical execution costs | −3.9896 | −3.9926 |
| **Net** | **−3.4862** | **−4.3392** |
| Break-even cost per fill | 0.1262 | None at nonnegative costs |

Why did trading cost almost 4 bp if each trade cost only 1 bp? Every day I bought the coins, sold futures, then closed both positions. That's four trades at slightly different prices. The total value traded averaged 3.9896 times the opening value of the coins for the two-coin portfolio and 3.9926 times for the other.

The two-coin portfolio could afford just 0.1262 bp per trade before its gain disappeared. Holding all eight lost money even before costs. It would have needed a rebate of 0.0868 bp per trade to break even. These daily averages use the opening value of the coins, exclude futures collateral and don't compound.

The [portfolio study](portfolio.md) checks what happens if I keep positions that haven't changed. That one decision reverses the ranking.

## Fixed design

1. Use the [verified Binance sample](data-check.md) of BTC, ETH, SOL, XRP, DOGE, ADA, LTC and BCH with USDT spot and linear perpetual markets. Evaluate 2 January through 30 March 2026 UTC. January 1 lacks a full 24-hour lookback. March 31 lacks its next-day exit.
2. At 01:05 UTC sum the three settled decimal funding rates in the preceding 24 hours. Rank from highest to lowest with ascending symbol for ties, even when recent rates are negative. Each included settlement is at least five minutes old. Publication times were unavailable. No future payment or price enters the ranking.
3. Divide initial spot notional equally among the selected pair or all eight. For each asset, buy spot and short the same base-coin amount on the perpetual. Use the 02:00 UTC trade-bar opens as entry proxies and the following day's 02:00 opens as exit proxies. Each daily portfolio closes entirely before the next opens, including repeated names.
4. For a single coin, the price contribution is the spot price change minus the perpetual price change. Add each signed funding rate during the holding interval multiplied by its settlement mark. A positive rate credits the short. Subtract 0.0001 times the sum of the four fill prices. Divide this amount by the initial spot price and multiply by 10,000 for basis points. Average the daily portfolio differences on the same dates. See the exchange's [funding rules](https://www.binance.com/en/support/faq/detail/360033525031) and [market data reference](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data).

## Reproduce and challenge the result

From this directory run `python -B carry_pilot.py` with Python 3.11 or newer, the standard library and access to the public Binance archives and REST history. The [script](carry_pilot.py) checks the pinned [catalog](data-check.json), reads 72 spot, perpetual and funding ZIPs in memory, and compares the funding records with the REST history before using the event-specific marks. It does not need the 24 hourly mark archives used for the separate quality audit. [Results](carry-results.json) include daily selections, both net series and a digest of the settlement marks. No exchange credentials or order submissions are involved.

These eight symbols were selected retrospectively. Survivorship bias, a single venue and a single quarter limit the evidence. Bar opens on two markets may occur at different instants and cannot establish executable prices. The 1 bp assumption combines all trading costs in one scenario. The exercise excludes financing, collateral constraints, liquidations, lot rounding, delayed hedges and account-specific fees. A full test should reconstruct eligible markets as of each date, model netted rebalances, verify actual costs with depth data, and preserve an untouched later period. The pilot does not establish that futures predict spot prices.
