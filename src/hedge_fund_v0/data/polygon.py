from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date

import requests


@dataclass
class Bar:
    d: str  # YYYY-MM-DD
    o: float
    h: float
    l: float
    c: float
    v: float | None


def _get(path: str, params: dict | None = None, timeout_s: int = 30) -> dict:
    api_key = os.getenv("POLYGON_API_KEY")
    if not api_key:
        raise RuntimeError("POLYGON_API_KEY is not set")

    base = "https://api.polygon.io"
    url = f"{base}{path}"
    p = dict(params or {})
    p["apiKey"] = api_key
    r = requests.get(url, params=p, timeout=timeout_s)
    r.raise_for_status()
    return r.json()


def fetch_daily_bars(symbol: str, start: str, end: str, adjusted: bool = True) -> list[Bar]:
    """Fetch daily OHLCV bars for a US stock via Polygon aggregates.

    symbol: e.g. AAPL
    start/end: YYYY-MM-DD
    """
    data = _get(
        f"/v2/aggs/ticker/{symbol}/range/1/day/{start}/{end}",
        params={"adjusted": "true" if adjusted else "false", "sort": "asc", "limit": 50000},
    )
    res = data.get("results") or []
    out: list[Bar] = []
    for r in res:
        try:
            # Polygon timestamp is ms epoch
            ts = int(r["t"]) // 1000
            d = __import__("datetime").datetime.utcfromtimestamp(ts).date().isoformat()
            out.append(Bar(d=d, o=float(r["o"]), h=float(r["h"]), l=float(r["l"]), c=float(r["c"]), v=float(r.get("v")) if r.get("v") is not None else None))
        except Exception:
            continue
    return out
