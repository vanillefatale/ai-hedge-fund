from __future__ import annotations

import argparse
from datetime import datetime, timedelta

from hedge_fund_v0.agents.prompts import FUNDAMENTALS_PROMPT, PM_PROMPT, RISK_PROMPT, TECHNICALS_PROMPT
from hedge_fund_v0.backtest.simple import buy_and_hold, portfolio_buy_and_hold
from hedge_fund_v0.data.fmp import fetch_fundamentals
from hedge_fund_v0.data.polygon import fetch_daily_bars
from hedge_fund_v0.llm_gemini import gemini_generate


def _fmt_money(x: int | None) -> str:
    if x is None:
        return "N/A"
    # short units
    if x >= 1_000_000_000_000:
        return f"${x/1_000_000_000_000:.2f}T"
    if x >= 1_000_000_000:
        return f"${x/1_000_000_000:.2f}B"
    if x >= 1_000_000:
        return f"${x/1_000_000:.2f}M"
    return f"${x:,}"


def _tech_summary(symbol: str, closes: list[float], dates: list[str]) -> str:
    bt = buy_and_hold(closes, dates)
    if not bt:
        return f"{symbol}: 데이터 부족"
    return (
        f"{symbol}: 기간 {bt.start}~{bt.end}, 누적수익 {bt.cum_return*100:+.2f}%, "
        f"MDD {bt.max_drawdown*100:.2f}%, 연환산변동성 {bt.vol_annual*100:.2f}%" if bt.vol_annual is not None else ""
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", required=True, help="comma-separated tickers (e.g. AAPL,MSFT)")
    ap.add_argument("--months", type=int, default=6)
    ap.add_argument("--end", default=None, help="YYYY-MM-DD (default: today UTC)")
    ap.add_argument("--risk", default="neutral", choices=["conservative", "neutral", "aggressive"])
    args = ap.parse_args()

    tickers = [t.strip().upper() for t in args.tickers.split(",") if t.strip()]
    end = args.end or datetime.utcnow().date().isoformat()
    end_dt = datetime.strptime(end, "%Y-%m-%d")
    start_dt = end_dt - timedelta(days=30 * args.months)
    start = start_dt.date().isoformat()

    # Fetch data
    fundamentals = {t: fetch_fundamentals(t) for t in tickers}
    bars_by = {t: fetch_daily_bars(t, start=start, end=end) for t in tickers}

    # Align dates (MVP: use first ticker's date set)
    base_dates = [b.d for b in bars_by[tickers[0]]]
    closes_by = {t: [b.c for b in bars_by[t]] for t in tickers}

    # Agents per ticker
    notes = []
    for t in tickers:
        f = fundamentals[t]
        f_txt = (
            f"[Fundamentals 입력] {t}\n"
            f"- 회사: {f.company_name}\n"
            f"- 시총: {_fmt_money(f.market_cap)}\n"
            f"- PER(TTM): {f.pe}\n"
            f"- 매출(최근): {_fmt_money(f.revenue_ttm)}\n"
            f"- 순이익(최근): {_fmt_money(f.net_income_ttm)}\n"
        )
        notes.append(gemini_generate(FUNDAMENTALS_PROMPT + "\n\n" + f_txt))

        closes = closes_by[t]
        tech_txt = "[Technicals 입력]\n" + _tech_summary(t, closes, base_dates)
        notes.append(gemini_generate(TECHNICALS_PROMPT + "\n\n" + tech_txt))

    # Risk (portfolio)
    risk_in = "[Risk 입력]\n" + "\n".join(_tech_summary(t, closes_by[t], base_dates) for t in tickers)
    notes.append(gemini_generate(RISK_PROMPT + "\n\n" + risk_in))

    # Portfolio Manager
    pm_in = "\n\n".join(notes)
    pm_out = gemini_generate(PM_PROMPT.replace("{TICKER}", ",".join(tickers)) + "\n\n" + pm_in)

    # Backtests (simple comparisons)
    # For v0, use equal weights as default backtest weights (PM weights parsing is v1)
    w = {t: 1.0 / len(tickers) for t in tickers}
    bt_port = portfolio_buy_and_hold(w, closes_by, base_dates)

    # Benchmarks
    spy = fetch_daily_bars("SPY", start=start, end=end)
    spy_dates = [b.d for b in spy]
    spy_closes = [b.c for b in spy]
    bt_spy = buy_and_hold(spy_closes, spy_dates)

    out = []
    out.append(f"AI Hedge Fund v0 (US)\n기간: {start}~{end}\n리스크 성향: {args.risk}\n대상: {', '.join(tickers)}\n")
    out.append(pm_out)

    out.append("\n[백테스트 v0] (단순: equal-weight buy&hold, 참고용)")
    if bt_port:
        out.append(
            f"- 포트(균등): 누적 {bt_port.cum_return*100:+.2f}% / MDD {bt_port.max_drawdown*100:.2f}%"
        )
    if bt_spy:
        out.append(
            f"- SPY: 누적 {bt_spy.cum_return*100:+.2f}% / MDD {bt_spy.max_drawdown*100:.2f}%"
        )

    print("\n".join(out).strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
