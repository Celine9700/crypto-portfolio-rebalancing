"""Run the carry portfolio as a book of holdings and cash, explain every dollar, then shock it.

  python -B portfolio.py     Python 3.11+, stdlib. Reads the same public data as carry_pilot.py.

Each coin is held in the spot market and sold short in the same quantity on the perpetual.
All amounts are exact decimals, so the books must balance to zero and not to a tolerance.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from decimal import Decimal as D, ROUND_DOWN, getcontext
import json
from statistics import stdev

import carry_pilot as pilot
from carry_pilot import DAY, HERE, HOUR, require

getcontext().prec = 60  # enough for every product here to be exact

CAPITAL = D(1_000_000)
SPOT_SHARE = D("0.75")   # the rest is collateral for the short futures
FEE = D("0.0001")        # of each fill, the pilot's assumption
LOT = D("0.000001")
MAINTENANCE = D("0.05")  # assumed collateral floor, as a share of the short's value
SOURCES = ("spot", "perp", "funding", "fees")


class Account:
    """Cash and holdings. Knows nothing about why a price moved or which strategy is trading."""

    def __init__(self, capital):
        self.cash = capital
        self.coins = {}  # symbol -> coins held in spot, and equally short on the perpetual
        self.mark = {}   # symbol -> perpetual price at which the short was last settled in cash

    def trade(self, symbol, coins, spot, perp):
        """Buy spot and sell the perpetual, or the reverse for a negative quantity."""
        self.settle(symbol, perp)
        self.cash -= coins * spot + abs(coins) * (spot + perp) * FEE
        self.coins[symbol] = self.coins.get(symbol, D(0)) + coins
        self.mark[symbol] = perp

    def settle(self, symbol, perp):
        """Futures gains and losses are paid in cash."""
        if self.coins.get(symbol):
            self.cash += self.coins[symbol] * (self.mark[symbol] - perp)
            self.mark[symbol] = perp

    def fund(self, symbol, rate, mark):
        self.cash += self.coins.get(symbol, D(0)) * rate * mark

    def value(self, spot):
        return self.cash + sum(q * spot[s] for s, q in self.coins.items())


def choose(universe, decision, count):
    """The pilot's rule: highest funding over the last three settlements, known five minutes earlier."""
    scores = {}
    for symbol, (_, _, events) in universe.items():
        past = [r for t, r, _ in events if decision - DAY <= t < decision - 300_000]
        require(len(past) == 3, f"Unexpected settlement schedule at {decision} for {symbol}")
        scores[symbol] = sum(past)
    return sorted(scores, key=lambda s: (-scores[s], s))[:count]


def run(universe, starts, count, netted=True):
    """Hold `count` coins in equal value, reset daily. Returns (account, daily rows).

    netted=True trades only the change in each holding. netted=False sells everything and
    buys again each day, as the pilot did.
    """
    account, rows = Account(CAPITAL), []
    for start in starts:
        end = start + DAY
        now, later = ({s: (u[0][t], u[1][t]) for s, u in universe.items()} for t in (start, end))
        opening = account.value({s: p[0] for s, p in now.items()})
        source = {s: dict.fromkeys(SOURCES, D(0)) for s in universe}

        def trade(symbol, coins, prices):
            if coins:
                account.trade(symbol, coins, *prices[symbol])
                source[symbol]["fees"] -= abs(coins) * sum(prices[symbol]) * FEE

        chosen = choose(universe, start - HOUR + 300_000, count)
        target = {s: (opening * SPOT_SHARE / count / now[s][0]).quantize(LOT, ROUND_DOWN) for s in chosen}
        # A coin that dropped out still needs a trade. Its new target is zero.
        for s in universe:
            trade(s, target.get(s, D(0)) - account.coins.get(s, D(0)), now)
        held = {s: q for s, q in account.coins.items() if q}
        for s, q in held.items():
            events = [(r, m) for t, r, m in universe[s][2] if start < t < end]
            require(len(events) == 3, f"Check funding eligibility at {start} for {s}")
            for rate, mark in events:
                account.fund(s, rate, mark)
            account.settle(s, later[s][1])
            # Recalculate each gain from the prices so we can catch a mistake in the account.
            source[s]["spot"] += q * (later[s][0] - now[s][0])
            source[s]["perp"] += q * (now[s][1] - later[s][1])
            source[s]["funding"] += q * sum(r * m for r, m in events)
        collateral = opening - sum(q * now[s][0] for s, q in held.items()) - sum(
            (-x["fees"] for x in source.values()), D(0))
        # Close both strategies on the last day so both pay the exit fees.
        if not netted or start == starts[-1]:
            for s, q in held.items():
                trade(s, -q, later)
        closing = account.value({s: p[0] for s, p in later.items()})
        total = {k: sum(x[k] for x in source.values()) for k in SOURCES}
        require(closing - opening == sum(total.values()), f"Books do not balance on {start}")
        rows.append(dict(start=start, opening=opening, closing=closing, **total, by_coin=source, held=held,
                         spot_value=sum(q * now[s][0] for s, q in held.items()), collateral=collateral))
    require(not any(account.coins.values()) and account.cash == rows[-1]["closing"], "Holdings left after the last day")
    require(account.cash == CAPITAL + sum(r[k] for r in rows for k in SOURCES), "Cash does not match the explanation")
    return account, rows


def exposure(held, prices, collateral):
    """Positions at the given (spot, perpetual) prices."""
    long = {s: q * prices[s][0] for s, q in held.items()}
    short = {s: q * prices[s][1] for s, q in held.items()}
    equity = sum(long.values()) + collateral
    return dict(holdings={s: dict(coins=q, spot_value=long[s], short_value=short[s], net_value=long[s] - short[s],
                                  share_of_spot=long[s] / sum(long.values())) for s, q in held.items()},
                equity=equity, collateral=collateral, gross_over_equity=(sum(long.values()) + sum(short.values())) / equity,
                net_over_equity=(sum(long.values()) - sum(short.values())) / equity,
                short_over_collateral=sum(short.values()) / collateral)


def shock(held, prices, collateral, spot=0, perp=None, only=None, hedge=True, funding=0):
    """Immediate loss and collateral need. Moves are fractions. `perp` follows `spot` unless given.

    only: move a single coin. hedge=False: the short was closed just before the move.
    funding: total rate received by the short over the period, negative when it pays.
    """
    spot, perp, funding = D(str(spot)), D(str(spot if perp is None else perp)), D(str(funding))
    moved = {s: (p[0] * (1 + spot), p[1] * (1 + perp)) if only in (None, s) else p for s, p in prices.items()}
    spot_pnl = sum(q * (moved[s][0] - prices[s][0]) for s, q in held.items())
    futures_pnl = sum(q * (prices[s][1] - moved[s][1] + funding * prices[s][1]) for s, q in held.items()) if hedge else D(0)
    left = collateral + futures_pnl
    needed = MAINTENANCE * sum(q * moved[s][1] for s, q in held.items()) if hedge else D(0)
    equity = sum(q * prices[s][0] for s, q in held.items()) + collateral
    return dict(loss_or_gain=spot_pnl + futures_pnl, share_of_equity=(spot_pnl + futures_pnl) / equity,
                collateral_left=left, collateral_floor=needed, top_up=max(needed - left, D(0)))


def scenarios(held, prices, collateral):
    largest = max(held, key=lambda s: (held[s] * prices[s][1], s))
    cases = {"all prices -30%": dict(spot=-.3), "all prices +10%": dict(spot=.1), "all prices +30%": dict(spot=.3),
             f"{largest} alone +50%": dict(spot=.5, only=largest),
             "futures 1% above spot": dict(perp=.01), "futures 5% above spot": dict(perp=.05),
             "prices +30%, futures 5% further": dict(spot=.3, perp=.365),
             "hedge lost, then -10%": dict(spot=-.1, hedge=False),
             "short pays 0.3% three times": dict(funding=-.009)}
    return {name: shock(held, prices, collateral, **c) for name, c in cases.items()}


def summary(rows):
    changes = [r["closing"] - r["opening"] for r in rows]
    peak = fall = D(0)
    for r in rows:
        peak = max(peak, r["opening"])
        fall = max(fall, 1 - r["closing"] / peak)
    date = lambda r: datetime.fromtimestamp(r["start"] / 1000, UTC).date().isoformat()
    worst = min(range(len(rows)), key=changes.__getitem__)
    return dict(days=len(rows), closing_equity=rows[-1]["closing"], profit=sum(changes),
                by_source={k: sum(r[k] for r in rows) for k in SOURCES},
                by_coin={s: sum(sum(r["by_coin"][s].values()) for r in rows) for s in rows[0]["by_coin"]},
                daily_stdev=stdev(changes), worst_day={"date": date(rows[worst]), "profit": changes[worst]},
                largest_fall_from_peak=fall,
                # Use the same units as the pilot so we can compare the two runs.
                mean_daily_bp_of_spot=sum(c / r["spot_value"] for c, r in zip(changes, rows)) / len(rows) * 10_000,
                daily=[[date(r), *(r[k] for k in SOURCES), r["closing"]] for r in rows])


def main():
    with ThreadPoolExecutor(6) as pool:
        universe = dict(pool.map(pilot.load, sorted(pilot.CAT["assets"])))
    starts = range(pilot.FIRST + DAY + 2 * HOUR, pilot.STOP - DAY, DAY)
    known = json.loads((HERE / "carry-results.json").read_text(encoding="utf-8"))
    report = dict(assumptions=dict(capital=CAPITAL, spot_share=SPOT_SHARE, fee_per_fill=FEE, collateral_floor=MAINTENANCE),
                  daily_columns=["date", *SOURCES, "closing_equity"])
    for name, count in (("top_two", 2), ("equal_eight", 8)):
        _, daily = run(universe, starts, count, netted=False)
        _, rows = run(universe, starts, count)
        # Selling and rebuying daily must give the pilot's answer, which was computed another way.
        pilot_bp, here_bp = D(str(known[name]["net_bp"])), summary(daily)["mean_daily_bp_of_spot"]
        require(abs(pilot_bp - here_bp) < D("0.0001"), f"Does not reproduce the pilot: {here_bp} against {pilot_bp}")
        last = rows[-1]
        prices = {s: (universe[s][0][last["start"]], universe[s][1][last["start"]]) for s in last["held"]}
        report[name] = summary(rows) | dict(
            pilot_check_bp=here_bp, profit_if_rebought_daily=summary(daily)["profit"],
            fees_if_rebought_daily=summary(daily)["by_source"]["fees"],
            last_holdings=exposure(last["held"], prices, last["collateral"]),
            shocks=scenarios(last["held"], prices, last["collateral"]))
    text = json.dumps(report, indent=2, default=lambda d: float(round(d, 6)))
    (HERE / "portfolio-results.json").write_text(text + "\n", encoding="utf-8")
    for name in ("top_two", "equal_eight"):
        r = report[name]
        print(f"\n{name}: profit {r['profit']:,.0f} on {CAPITAL:,}, or {r['profit_if_rebought_daily']:,.0f} if rebought daily")
        print("  " + "  ".join(f"{k} {v:,.0f}" for k, v in r["by_source"].items()))
        print(f"  worst day {r['worst_day']['date']} {r['worst_day']['profit']:,.0f}  largest fall {r['largest_fall_from_peak']:.2%}"
              f"  short/collateral {r['last_holdings']['short_over_collateral']:.2f}")
        for case, x in r["shocks"].items():
            print(f"    {case:34} {x['loss_or_gain']:>12,.0f}  {x['share_of_equity']:>8.2%}  top-up {x['top_up']:>10,.0f}")


if __name__ == "__main__":
    main()
