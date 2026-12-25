> **Git practice** · This branch uses fictional dates from January 2025 through December 2026. The work was recorded on December 24 and 25, 2026. [See the actual project history](https://github.com/Celine9700/crypto-portfolio-rebalancing/commits/main/).

# Why did the simpler crypto portfolio lose less?

The eight-coin account paid **$26,010 in trading fees** in my [first simulation](carry-pilot.md). A small change brought that down to **$636**.

What changed? Say I held 10 coins on Monday and wanted 11 on Tuesday. The first version sold all 10 and bought 11. The next version just bought one. I made the same change on the futures side.

I wanted to know if it paid to pick coins based on **funding**. That's a payment between buyers and sellers of perpetual futures. For the coins I studied, it happened every eight hours.

I started two simulated accounts with $1 million each on January 2, 2026. One picked the two coins with the highest funding rates over the previous day. The other split its investment evenly across eight coins. Both kept a quarter of the money in cash. For each coin I bought, I sold the same amount in futures to offset price moves.

When I let each account keep the coins it still wanted, the ranking flipped. Here's how much each account lost by March 31.

| How I rebalanced | Two coins | Eight coins |
|---|---:|---:|
| Sell everything and start over each day | −$22,751 | −$28,238 |
| Trade only what changed | −$12,147 | −$2,921 |

Picking two coins earned an extra $3,927 in funding, but switching between coins cost an extra $14,830 in fees. The [portfolio report](portfolio.md) breaks down the rest and shows why a rally could leave the account short of cash even with the hedge in place.

I check each day's result twice. The change in the account balance has to match the gains and losses on the coins and futures, plus funding, minus fees. If the numbers disagree, the simulation stops.

This covers one quarter and assumes a fee of $1 per $10,000 traded. I placed no live orders.

| File | What's inside |
|---|---|
| [portfolio.md](portfolio.md) | Results, shocks to the holdings and limits |
| [carry-pilot.md](carry-pilot.md) | The first version, which sold and rebought every day |
| [data-check.md](data-check.md) | Checks on the Binance data |
| [portfolio.py](portfolio.py) | Holdings, cash and fees, using only Python's standard library |

## Run it

You need Python 3.11 or newer. The tests are offline. The full run reads public Binance data and needs no account.

~~~powershell
python -m pip install pytest
python -B -m pytest -q
python -B portfolio.py
~~~

## License

Copyright 2026 Celine Sana. The [Apache License 2.0](LICENSE) covers the original source code, tests and build scripts, subject to the exclusions below. See [NOTICE](NOTICE) for attribution.

The Apache license excludes research optimizers, manuscripts, documentation, reports, figures, data and third-party code. Third-party materials remain subject to their own terms.

## Related projects

- [When is it worth waiting to trade bitcoin?](https://github.com/Celine9700/bitcoin-execution)
- [Can liquidity providers on Uniswap make money?](https://github.com/Celine9700/uniswap-liquidity-risk)
- [Option prices and a bitcoin volatility surface](https://github.com/Celine9700/bitcoin-volatility-surface)

I first built these projects in one repository, then split them. The commits on the main branch keep their original dates.

Celine Sana
