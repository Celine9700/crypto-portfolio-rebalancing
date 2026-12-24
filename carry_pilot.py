"""Descriptive Q1 2026 carry comparison. Python 3.11+, stdlib, public GETs only."""
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from decimal import Decimal as D
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import NamedTuple
from urllib.request import urlopen
from zipfile import ZipFile
import csv
import json
import time

HERE = Path(__file__).resolve().parent
CAT = json.loads((HERE / "data-check.json").read_text(encoding="utf-8"))
HOUR, DAY = 3_600_000, 86_400_000
FIRST, STOP = [int(datetime.fromisoformat(CAT[k]).timestamp()) * 1000
               for k in ("start_utc", "end_utc_exclusive")]
BP = D(10000)
FEE_BP = D(1)


def require(valid, msg):
    if not valid:
        raise ValueError(msg)


def download(url):
    require(url.startswith(("https://data.binance.vision/data/",
                            "https://fapi.binance.com/fapi/v1/fundingRate?")), url)
    for attempt in range(3):
        try:
            with urlopen(url, timeout=25) as response:
                data = response.read(256000)
                require(0 < len(data) < 256000, f"Unexpected response size {url}")
                return data
        except OSError:
            if attempt == 2:
                raise
            time.sleep(1 + attempt)


def archive_rows(symbol, stream):
    index = CAT["archive_order"].index(stream)
    for month in CAT["months"]:
        url = CAT["archive_base"] + CAT["path_patterns"][stream].format(s=symbol, m=month)
        raw = download(url)
        digest = CAT["assets"][symbol]["sha256_by_month"][month][index]
        require(sha256(raw).hexdigest() == digest, "Recheck revised archive " + url)
        with ZipFile(BytesIO(raw)) as z:
            rows = csv.reader(z.read(z.namelist()[0]).decode("utf-8-sig").splitlines())
            if stream != "spot":
                schema = "funding" if stream == "funding" else "perp_and_mark"
                require(next(rows) == CAT["fields"][schema]["columns"], "Unexpected header")
            yield from rows


def load(symbol):
    books = []
    for stream, scale in [("spot", 1000), ("perp", 1)]:
        prices = [(int(row[0]), D(row[1])) for row in archive_rows(symbol, stream)]
        require([t for t, p in prices] == list(range(FIRST*scale, STOP*scale, HOUR*scale)),
                f"Missing or duplicate {symbol} {stream} bars")
        require(all(p.is_finite() and p > 0 for t, p in prices), "Invalid opening price")
        books.append({t // scale: p for t, p in prices})
    settled = [(int(t), D(r)) for t, interval, r in archive_rows(symbol, "funding")]
    data = json.loads(download(CAT["settlements_url"].format(s=symbol)))
    events = [(int(r["fundingTime"]), D(r["fundingRate"]), D(r["markPrice"])) for r in data]
    require(all(r["symbol"] == symbol for r in data), "Wrong instrument")
    require([(t, r) for t, r, m in events] == settled, "REST and archived funding differ")
    require(all(r.is_finite() and m.is_finite() and m > 0 for t, r, m in events),
            "Invalid funding rate or settlement mark")
    return symbol, (*books, events)


class Pnl(NamedTuple):
    funding: D     # bp of initial spot value
    basis: D       # bp from the change in the spot minus perpetual spread
    turnover: D    # actual four leg notionals divided by initial spot notional

    @property
    def gross(self):
        return self.funding + self.basis

    @property
    def net(self):
        return self.gross - FEE_BP * self.turnover


def leg(s0, s1, f0, f1, held):
    # One unit of base asset on each leg. Divide by its initial spot cost.
    funding = sum(r * mark for t, r, mark in held)
    basis = (s1 - s0) + (f0 - f1)
    return Pnl(BP * funding / s0, BP * basis / s0, (s0 + s1 + f0 + f1) / s0)


def average(pnls):
    return Pnl(*(sum(col) / len(pnls) for col in zip(*pnls)))


def summary(p):
    return dict(funding_bp=p.funding, basis_bp=p.basis, gross_bp=p.gross,
                cost_bp=p.turnover * FEE_BP, net_bp=p.net,
                turnover_multiple=p.turnover, break_even_bp_per_fill=p.gross / p.turnover)


def evaluate(universe):
    top, equal, daily = [], [], []
    # Jan 1 lacks prior funding history. Mar 31 lacks its next-day exit.
    for day in range(FIRST + DAY, STOP - DAY, DAY):
        decision = day + HOUR + 300_000
        start = day + 2 * HOUR
        end = start + DAY
        scores, outcomes = {}, {}
        for sym, (spot, perp, events) in universe.items():
            past = [(t, r) for t, r, mark in events if decision - DAY <= t < decision]
            require(len(past) == 3 and past[-1][0] <= decision - 300_000,
                    f"Unexpected settlement schedule at {decision} for {sym}")
            scores[sym] = sum(r for t, r in past)
        chosen = sorted(scores, key=lambda s: (-scores[s], s))[:2]
        for sym, (spot, perp, events) in universe.items():
            held = [(t, r, m) for t, r, m in events if start < t < end]
            require(len(held) == 3 and all(min(t-start, end-t) > 15000 for t,r,m in held),
                    f"Check funding eligibility at {start} for {sym}")
            outcomes[sym] = leg(spot[start], spot[end], perp[start], perp[end], held)
        top.append(average([outcomes[s] for s in chosen]))
        equal.append(average(list(outcomes.values())))
        daily.append([datetime.fromtimestamp(day/1000, UTC).date().isoformat(),
                      *chosen, top[-1].net, equal[-1].net])
    a, b = average(top), average(equal)
    paired = sum(x.net - y.net for x, y in zip(top, equal, strict=True)) / len(top)
    require(abs(a.net - b.net - paired) < D("1e-18"), "Pairing mismatch")
    return dict(quarter="2026-Q1", days=len(daily), symbols=sorted(universe),
                measure="Arithmetic daily means in bp of initial spot notional, no compounding",
                cost_assumption_bp_per_fill=FEE_BP, top_two=summary(a), equal_eight=summary(b),
                paired_mean_net_top_minus_equal_bp=paired,
                daily_columns=["decision_utc_date", "rank_1", "rank_2", "top_net_bp", "equal_net_bp"],
                daily=daily)


if __name__ == "__main__":
    # A positive 1 bp event at par pays a short. Convergence adds 10 bp.
    p = leg(D(100), D(100), D("100.1"), D(100), [(0, D(".0001"), D(100))])
    require(p.funding == 1 and p.basis == 10 and p.net == D("6.999"), "Cash flow error")
    require(len(CAT["assets"]) == 8, "This pilot expects eight assets")
    with ThreadPoolExecutor(6) as pool:
        u = dict(pool.map(load, sorted(CAT["assets"])))
    result = evaluate(u)
    # The archive does not include the REST funding marks. Pin their exact values too.
    marks = [(s, t, str(m)) for s, (_, _, events) in u.items() for t, r, m in events]
    result["funding_marks_sha256"] = sha256(json.dumps(marks).encode()).hexdigest()
    report = json.dumps(result, indent=2, default=lambda d: float(round(d, 9)))
    path = HERE / "carry-results.json"
    if path.is_file():
        prev = json.loads(path.read_text(encoding="utf-8"))
        require(prev["funding_marks_sha256"] == result["funding_marks_sha256"],
                "Settlement marks have changed. Inspect the source revision before rewriting.")
    path.write_text(report + "\n", encoding="utf-8")
    print(report.split('  "daily_columns"')[0].rstrip(",\n") + "\n}")
