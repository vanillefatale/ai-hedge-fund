from __future__ import annotations

import os
from dataclasses import dataclass

import requests


@dataclass
class Fundamentals:
    symbol: str
    company_name: str | None
    market_cap: int | None
    currency: str | None
    pe: float | None
    beta: float | None

    revenue_ttm: int | None
    net_income_ttm: int | None


def _get(path: str, params: dict | None = None, timeout_s: int = 30) -> dict | list:
    api_key = os.getenv("FMP_API_KEY")
    if not api_key:
        raise RuntimeError("FMP_API_KEY is not set")

    # As of 2025-08+, many legacy /api/v3 endpoints require grandfathered subscriptions.
    # The "stable" API works for current keys.
    base = "https://financialmodelingprep.com"
    url = f"{base}{path}"
    p = dict(params or {})
    p["apikey"] = api_key
    r = requests.get(url, params=p, timeout=timeout_s)
    r.raise_for_status()
    return r.json()


def fetch_profile(symbol: str) -> dict | None:
    data = _get("/stable/profile", params={"symbol": symbol})
    if isinstance(data, list) and data:
        return data[0]
    return None


def fetch_ratios_ttm(symbol: str) -> dict | None:
    data = _get("/stable/ratios-ttm", params={"symbol": symbol})
    if isinstance(data, list) and data:
        return data[0]
    return None


def fetch_income_statement(symbol: str, limit: int = 4) -> list[dict]:
    data = _get("/stable/income-statement", params={"symbol": symbol, "limit": limit})
    return data if isinstance(data, list) else []


def fetch_fundamentals(symbol: str) -> Fundamentals:
    prof = fetch_profile(symbol) or {}
    ratios = fetch_ratios_ttm(symbol) or {}
    inc = fetch_income_statement(symbol, limit=4)

    def i(x):
        try:
            return int(float(x))
        except Exception:
            return None

    def f(x):
        try:
            return float(x)
        except Exception:
            return None

    # TTM revenue/net income: approximate by sum of last 4 quarterly if available;
    # FMP endpoint is annual by default, so we use latest annual as a proxy.
    revenue_ttm = i((inc[0] or {}).get("revenue")) if inc else None
    net_income_ttm = i((inc[0] or {}).get("netIncome")) if inc else None

    return Fundamentals(
        symbol=symbol,
        company_name=prof.get("companyName") or prof.get("companyName"),
        market_cap=i(prof.get("marketCap") or prof.get("mktCap")),
        currency=prof.get("currency") or prof.get("reportedCurrency"),
        pe=f(ratios.get("peRatioTTM")) or f(prof.get("pe")),
        beta=f(prof.get("beta")),
        revenue_ttm=revenue_ttm,
        net_income_ttm=net_income_ttm,
    )
