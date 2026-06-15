from decimal import Decimal as D
import random

import pytest

import portfolio as p
from portfolio import DAY, HOUR

START = 10 * DAY + 2 * HOUR


def universe(days=6, coins=4, seed=1):
    """Invented hourly prices and three funding payments a day."""
    rng, out = random.Random(seed), {}
    for c in range(coins):
        spot, perp, price = {}, {}, D(rng.randint(1, 5000))
        for t in range(START - 2 * DAY, START + (days + 1) * DAY, HOUR):
            price = (price * D(rng.randint(960, 1041)) / 1000).quantize(D("0.0001")) + D("0.0001")
            spot[t], perp[t] = price, (price * D(rng.randint(995, 1005)) / 1000).quantize(D("0.0001")) + D("0.0001")
        events = [(t + rng.randint(0, 14), D(rng.randint(-50, 80)) / 100_000, perp[t]) for t in spot if t % (8 * HOUR) == 0]
        out[f"C{c}"] = (spot, perp, events)
    return out


def starts(days):
    return range(START, START + days * DAY, DAY)


def test_one_coin_one_day_by_hand():
    spot = {START: D(100), START + DAY: D(110)}
    perp = {START: D(101), START + DAY: D(110)}
    funding = [(START - 26 * HOUR + 8 * HOUR * k + 1, D("0.001"), D(100)) for k in range(7)]
    account, [row] = p.run({"X": (spot, perp, funding)}, starts(1), 1)
    # 7,500 coins: spot +75,000, short -67,500, three payments of 750, fees on 7,500 x (201 + 220) x 1 bp.
    assert row["held"] == {"X": 7500}
    assert (row["spot"], row["perp"], row["funding"], row["fees"]) == (75_000, -67_500, 2_250, D("-315.75"))
    assert account.cash == D("1009434.25")


@pytest.mark.parametrize("netted", [True, False])
@pytest.mark.parametrize("count", [1, 2, 4])
def test_books_balance_exactly(count, netted):
    account, rows = p.run(universe(), starts(6), count, netted)  # run() itself checks every day
    assert account.cash - p.CAPITAL == sum(r[k] for r in rows for k in p.SOURCES)
    assert len({tuple(r["held"]) for r in rows}) > 1 or count == 4
    assert all(a["closing"] == b["opening"] for a, b in zip(rows, rows[1:]))


def test_netting_only_saves_fees_when_holdings_do_not_change():
    u = universe(coins=4)
    (_, netted), (_, full) = (p.run(u, starts(6), 4, n) for n in (True, False))
    assert sum(r["fees"] for r in full) < sum(r["fees"] for r in netted) < 0


def test_later_funding_never_changes_the_choice():
    u = universe()
    decision = START - HOUR + 300_000
    before = p.choose(u, decision, 2)
    changed = {s: (a, b, [(t, r if t < decision - 300_000 else -r * 9, m) for t, r, m in e]) for s, (a, b, e) in u.items()}
    assert p.choose(changed, decision, 2) == before


HELD, PRICES, COLLATERAL = {"A": D(10), "B": D(5)}, {"A": (D(100), D(100)), "B": (D(400), D(400))}, D(1000)


def test_a_hedged_move_costs_nothing_but_needs_cash():
    x = p.shock(HELD, PRICES, COLLATERAL, spot=.3)
    # Spot +900, short -900. Collateral 1000 - 900 = 100 against a floor of 5% of 3,900.
    assert (x["loss_or_gain"], x["collateral_left"], x["collateral_floor"], x["top_up"]) == (0, 100, 195, 95)


def test_other_shocks_by_hand():
    get = lambda **k: p.shock(HELD, PRICES, COLLATERAL, **k)
    assert get(perp=.05)["loss_or_gain"] == -150
    assert get(spot=-.1, hedge=False)["loss_or_gain"] == -300
    assert get(funding=-.009)["loss_or_gain"] == -27
    assert get(spot=.5, only="B")["collateral_left"] == 0
    assert get(spot=-.1, hedge=False)["share_of_equity"] == D("-0.075")


def test_exposure_by_hand():
    x = p.exposure(HELD, PRICES, COLLATERAL)
    assert (x["equity"], x["gross_over_equity"], x["net_over_equity"], x["short_over_collateral"]) == (4000, D("1.5"), 0, 3)
    assert x["holdings"]["B"]["share_of_spot"] == D(2000) / 3000
