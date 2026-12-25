# Why did the simpler crypto portfolio lose less?

In my [first simulation](carry-pilot.md), I sold everything each morning and bought it back. Even when I wanted to hold exactly the same coins, I paid to get out of a position and then paid again to get right back in.

I was testing whether it paid to pick coins based on funding, the payment that changes hands every eight hours between buyers and sellers of perpetual futures.

I started two simulated accounts with $1 million each on January 2, 2026. One picked the two coins with the highest funding rates over the previous day. The other split its investment evenly across eight coins. Both bought the coins and sold the same quantities in perpetual futures to offset price moves.

When I let each account keep the coins it still wanted, the ranking flipped. Here's how much each account lost by March 31.

| How I rebalanced | Two coins | Eight coins |
|---|---:|---:|
| Sell everything and start over each day | −$22,751 | −$28,238 |
| Trade only what changed | −$12,147 | −$2,921 |

Picking two coins earned an extra $3,927 in funding, but switching between coins cost an extra $14,830 in fees. The [portfolio report](portfolio.md) breaks down the rest and shows why a rally could leave the account short of cash even with the hedge in place.

**Every dollar is explained.** I check each day's result two ways, and the simulation stops if they differ by even the last decimal place. Everything here is simulated. I placed no live orders.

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

## Related projects

- [When is it worth waiting to trade bitcoin?](https://github.com/Celine9700/bitcoin-execution)
- [Can liquidity providers on Uniswap make money?](https://github.com/Celine9700/uniswap-liquidity-risk)
- [Option prices and a bitcoin volatility surface](https://github.com/Celine9700/bitcoin-volatility-surface)

I first built these in one repository, then split them. The commits here keep their original dates, so a few messages mention work that now lives in another project.

Celine Sana
