from __future__ import annotations

import os
import shlex
import subprocess
import sys
from datetime import date

import streamlit as st


st.set_page_config(page_title="AI Hedge Fund v0 (Local)", layout="centered")

st.title("AI Hedge Fund v0 (Local demo)")
st.caption("FMP + Polygon data, Gemini summarization. Minimal UI wrapper around hedge_fund_v0.main")

# Ensure src/ is importable when run via `streamlit run app.py`
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

with st.expander("환경변수(키) 확인", expanded=False):
    st.write("GEMINI_API_KEY / FMP_API_KEY / POLYGON_API_KEY 가 환경변수로 설정돼 있어야 해요.")
    st.code(
        """export GEMINI_API_KEY=...\nexport FMP_API_KEY=...\nexport POLYGON_API_KEY=...""",
        language="bash",
    )
    st.write("현재 상태(값은 숨김):")
    st.write(
        {
            "GEMINI_API_KEY": bool(os.getenv("GEMINI_API_KEY")),
            "FMP_API_KEY": bool(os.getenv("FMP_API_KEY")),
            "POLYGON_API_KEY": bool(os.getenv("POLYGON_API_KEY")),
        }
    )

cols = st.columns(2)
with cols[0]:
    tickers = st.text_input("Tickers (comma-separated)", value="AAPL")
    months = st.number_input("Months", min_value=1, max_value=36, value=6, step=1)
with cols[1]:
    end = st.text_input("End date (YYYY-MM-DD)", value=date.today().isoformat())
    risk = st.selectbox("Risk", options=["conservative", "neutral", "aggressive"], index=1)

run = st.button("Run")

if run:
    if not tickers.strip():
        st.error("tickers를 입력해줘")
        st.stop()

    cmd = [
        sys.executable,
        "-m",
        "hedge_fund_v0.main",
        "--tickers",
        tickers,
        "--months",
        str(int(months)),
        "--end",
        end.strip(),
        "--risk",
        risk,
    ]

    st.write("Running:")
    st.code(" ".join(shlex.quote(c) for c in cmd), language="bash")

    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        st.error("Timeout (300s)")
        st.stop()

    if p.returncode != 0:
        st.error("실행 실패")
        st.code((p.stderr or "").strip()[:8000])
    else:
        st.subheader("Output")
        st.text((p.stdout or "").strip())
