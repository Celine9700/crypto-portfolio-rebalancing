# Where did the money go, and what could go wrong?

This turns the [carry pilot](carry-pilot.md) into a portfolio with cash, holdings and collateral. Each coin is held in the spot market and sold short in the same quantity on the perpetual, which pays or charges funding every eight hours. The account starts with $1,000,000: 75% buys spot and the rest is collateral for the shorts.

**Both portfolios lost money.** From 2 January to 31 March 2026:

| Dollars | Top two by recent funding | All eight, equal value |
|---|---:|---:|
| Spot | −303,700 | −207,706 |
| Short perpetuals | +305,235 | +207,565 |
| Funding | +1,783 | −2,144 |
| Trading costs | −15,466 | −636 |
| **Total** | **−12,147** | **−2,921** |
| Total if sold and rebought every day | −22,751 | −28,238 |

Choosing coins by funding earned $3,927 more funding than holding all eight, and cost $14,830 more to trade. The pilot ranked the two the other way round, because it sold and rebought everything daily and so charged both nearly the same costs. Trading only the change in each holding reverses the ranking.

## The books balance exactly

The account records cash and coins. A separate explanation computes each source of profit from prices alone. Every day the two must be **equal to the last decimal**, with no tolerance, and at the end cash must equal the starting money plus every explained dollar. The run stops if they differ.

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

**A rally is the danger, even though it costs nothing on paper.** Spot gains match futures losses, but the losses are due in cash now while the gains sit in coins. Without more cash, the exchange could close the short and leave the portfolio unhedged. The equal portfolio gives nearly the same figures.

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
