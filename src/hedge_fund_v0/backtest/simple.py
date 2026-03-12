from __future__ import annotations

from dataclasses import dataclass
from math import sqrt


@dataclass
class BacktestResult:
    start: str
    end: str
    cum_return: float
    max_drawdown: float
    vol_annual: float | None


def _daily_returns(closes: list[float]) -> list[float]:
    out = []
    for i in range(1, len(closes)):
        if closes[i - 1] == 0:
            continue
        out.append((closes[i] / closes[i - 1]) - 1.0)
    return out


def _max_drawdown(series: list[float]) -> float:
    # series: equity curve
    peak = series[0]
    mdd = 0.0
    for x in series:
        if x > peak:
            peak = x
        dd = (x / peak) - 1.0
        if dd < mdd:
            mdd = dd
    return mdd


def buy_and_hold(closes: list[float], dates: list[str]) -> BacktestResult | None:
    if len(closes) < 2:
        return None
    start, end = dates[0], dates[-1]
    cum = (closes[-1] / closes[0]) - 1.0 if closes[0] else 0.0

    rets = _daily_returns(closes)
    eq = [1.0]
    for r in rets:
        eq.append(eq[-1] * (1.0 + r))
    mdd = _max_drawdown(eq)

    vol = None
    if len(rets) >= 20:
        mean = sum(rets) / len(rets)
        var = sum((r - mean) ** 2 for r in rets) / (len(rets) - 1)
        vol = sqrt(var) * sqrt(252)

    return BacktestResult(start=start, end=end, cum_return=cum, max_drawdown=mdd, vol_annual=vol)


def portfolio_buy_and_hold(weights: dict[str, float], closes_by_symbol: dict[str, list[float]], dates: list[str]) -> BacktestResult | None:
    # assumes all lists aligned by date (MVP)
    if not dates:
        return None
    n = len(dates)
    if any(len(v) != n for v in closes_by_symbol.values()):
        return None

    eq = [1.0]
    for i in range(1, n):
        r_day = 0.0
        for sym, w in weights.items():
            closes = closes_by_symbol[sym]
            if closes[i - 1] == 0:
                continue
            r_day += w * ((closes[i] / closes[i - 1]) - 1.0)
        eq.append(eq[-1] * (1.0 + r_day))

    cum = eq[-1] - 1.0
    mdd = _max_drawdown(eq)

    # vol: from eq daily returns
    eq_rets = _daily_returns(eq)
    vol = None
    if len(eq_rets) >= 20:
        mean = sum(eq_rets) / len(eq_rets)
        var = sum((r - mean) ** 2 for r in eq_rets) / (len(eq_rets) - 1)
        vol = sqrt(var) * sqrt(252)

    return BacktestResult(start=dates[0], end=dates[-1], cum_return=cum, max_drawdown=mdd, vol_annual=vol)
