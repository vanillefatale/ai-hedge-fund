# ai-hedge-fund (v0)

Minimal end-to-end demo:
- Data: Polygon (prices) + Financial Modeling Prep (fundamentals)
- LLM: Gemini
- Output: action/weights rationale + simple buy&hold backtest
- UI: Streamlit

## Setup (Windows Git Bash / macOS)

### 1) Create venv

```bash
python -m venv .venv
source .venv/Scripts/activate  # Windows Git Bash
# source .venv/bin/activate    # macOS/Linux
```

### 2) Install deps

```bash
pip install -r requirements.txt
```

### 3) Set env vars

```bash
export GEMINI_API_KEY="..."
export FMP_API_KEY="..."
export POLYGON_API_KEY="..."
```

### 4) Run UI

```bash
streamlit run app.py
```

### 5) Run CLI

```bash
python -m hedge_fund_v0.main --tickers AAPL,MSFT --months 6 --end 2026-03-11
```

## Notes
- This is an educational prototype.
- Avoid committing API keys. Use environment variables.
