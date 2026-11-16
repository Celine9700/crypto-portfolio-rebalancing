# Why did both portfolios lose money?

I started each simulated account with $1 million. I used 75% to buy coins and kept the rest in cash as collateral. For each coin I bought, I sold the same amount in perpetual futures. Every eight hours, one side of each futures contract pays the other. That payment is called funding.

The [pilot](carry-pilot.md) picked the two coins with the highest recent funding rates. I compared that rule with putting the same dollar amount into each of eight coins from January 2 to March 31, 2026.

| Dollars | Top two by recent funding | All eight, equal value |
|---|---:|---:|
| Spot | −303,700 | −207,706 |
| Short perpetuals | +305,235 | +207,565 |
| Funding | +1,783 | −2,144 |
| Trading costs | −15,466 | −636 |
| **Total** | **−12,147** | **−2,921** |
| Total if sold and rebought every day | −22,751 | −28,238 |

The two-coin portfolio earned **$3,927 more in funding** but paid **$14,830 more in trading fees**. It switched coins often enough to wipe out the extra income.

Why did the pilot rank the two-coin portfolio first? It sold everything and bought it back each day, even when the holdings barely changed. Once I traded only the difference, the eight-coin portfolio cost much less to run.

## The books balance exactly

I check each day's result two ways. First I look at the change in the account's value. Then I add up the gains and losses on the coins and futures, the funding payments and the fees. The simulation stops if the two answers differ by even the last decimal place.

Selling and rebuying daily must also reproduce the pilot's −3.4862 and −4.3392 basis points a day, which other code calculated. It does, within 0.0001.

## Holdings and exposure

On the last day each portfolio held about $740,000 of coins against an equal short. Net exposure to prices is close to zero. Total positions are about 1.5 times the account, and the short is **3 times its collateral**.

## Shocks to the last holdings

| Shock | Top two, % of account | Extra collateral needed |
|---|---:|---:|
| All prices −30% | −0.01% | none |
| All prices +30% | +0.01% | **$23,656** |
| Futures rise 1% above spot | −0.75% | none |
| Futures rise 5% above spot | −3.75% | none |
| Prices +30% and futures 5% further | −4.87% | **$74,216** |
| Hedge lost, then prices −10% | −7.50% | none |
| Short pays 0.3% funding three times | −0.67% | none |

In the 30% rally, the coins gained about as much as the short lost. The catch was timing. The account needed cash to cover the short, and the gains were still in coins. Under the assumed collateral rule, the two-coin account needed another $23,656. The eight-coin account had a similar shortfall.

## Run it

~~~powershell
python -B portfolio.py
python -B -m pytest -q test_portfolio.py
~~~

It needs Python 3.11 or newer and reads public Binance data. Full output, with daily rows, profit by coin and every holding, is in [portfolio-results.json](portfolio-results.json).

## Limits

- One quarter and eight coins chosen afterwards. This explains a past result and predicts nothing.
- Prices are hourly opening trades and costs are an assumed 1 basis point per fill.
- The 5% collateral floor is an assumption. Exchanges use tiers that depend on coin and size.
- Collateral is reset daily at no cost, and nothing checks it between resets. A fast move could force a sale that this does not show.
- Shocks are instant and chosen by hand. They have no probabilities attached.
