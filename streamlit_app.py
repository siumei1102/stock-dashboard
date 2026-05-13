import streamlit as st
import yfinance as yf
import pandas as pd
from ta.momentum import RSIIndicator
from ta.volatility import AverageTrueRange

st.set_page_config(page_title="股票觀察 Dashboard", layout="wide")

st.title("📈 股票觀察 Dashboard")
st.caption("Core ETF + Satellite + Exploratory Watchlist")

watchlist = [
    "CSPX.L", "QQQ", "VT", "IAUM", "IBIT",
    "NVDA", "AVGO", "AMD", "TSM", "ASML",
    "MSFT", "AMZN", "GOOGL", "META",
    "CRWD", "PANW",
    "ETN", "GEV", "VRT",
    "LLY", "ISRG",
    "V", "MA", "COST",
    "RKLB", "ASTS",
    "TSLA", "PLTR"
]

@st.cache_data(ttl=3600)
def run_scan():
    results = []

    for ticker in watchlist:
        try:
            stock = yf.Ticker(ticker)
            info = stock.info

            df = yf.download(
                ticker,
                period="1y",
                interval="1d",
                auto_adjust=True,
                progress=False
            )

            if df.empty or len(df) < 80:
                continue

            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            close = df["Close"].squeeze()
            high = df["High"].squeeze()
            low = df["Low"].squeeze()
            volume = df["Volume"].squeeze()

            ma50 = close.rolling(50).mean()
            rsi = RSIIndicator(close=close, window=14).rsi()
            atr = AverageTrueRange(
                high=high,
                low=low,
                close=close,
                window=14
            ).average_true_range()

            price = float(close.iloc[-1])
            ma50_now = float(ma50.iloc[-1])
            rsi_now = float(rsi.iloc[-1])
            atr_now = float(atr.iloc[-1])

            return_3m = ((price / float(close.iloc[-63])) - 1) * 100
            near_ma50 = ((price / ma50_now) - 1) * 100
            atr_pct = (atr_now / price) * 100
            vol_ratio = float(
                volume.iloc[-1] /
                volume.rolling(20).mean().iloc[-1]
            )

            # VCP Score
            vcp_score = 0
            if abs(near_ma50) <= 10:
                vcp_score += 20
            if 40 <= rsi_now <= 65:
                vcp_score += 20
            if vol_ratio < 0.8:
                vcp_score += 30
            if return_3m > 0:
                vcp_score += 30

            # Total Score
            total_score = 0
            if price > ma50_now:
                total_score += 2
            if 40 <= rsi_now <= 70:
                total_score += 2
            if return_3m > 0:
                total_score += 2
            if near_ma50 < 15:
                total_score += 2

            # Trading Plan
            entry = ma50_now * 1.02
            stop = ma50_now * 0.95
            target = entry + (entry - stop) * 2
            rr = 2.0

            # Status
            if near_ma50 > 20 or rsi_now > 75:
                status = "過度延伸"
            elif vcp_score >= 75:
                status = "強勢築底"
            elif vcp_score >= 60:
                status = "築底中"
            else:
                status = "觀察"

            results.append({
                "代號": ticker,
                "公司": info.get("shortName", ""),
                "產業": info.get("sector", ""),
                "現價": round(price, 2),
                "總分": total_score,
                "VCP分": vcp_score,
                "狀態": status,
                "RSI": round(rsi_now, 1),
                "ATR%": round(atr_pct, 2),
                "成交量比": round(vol_ratio, 2),
                "3個月回報%": round(return_3m, 2),
                "距離MA50%": round(near_ma50, 2),
                "入場價": round(entry, 2),
                "止蝕價": round(stop, 2),
                "目標價": round(target, 2),
                "R:R": rr
            })

        except:
            continue

    df = pd.DataFrame(results)

    if not df.empty:
        df = df.sort_values(
            by=["VCP分", "總分"],
            ascending=False
        )

    return df


with st.spinner("分析股票中..."):
    result_df = run_scan()

if result_df.empty:
    st.warning("沒有結果")
else:
    # Filter
    status_filter = st.multiselect(
        "選擇狀態",
        options=result_df["狀態"].unique(),
        default=result_df["狀態"].unique()
    )

    filtered_df = result_df[
        result_df["狀態"].isin(status_filter)
    ]

    # Top metrics
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("股票數量", len(filtered_df))

    with col2:
        st.metric(
            "平均 VCP 分",
            round(filtered_df["VCP分"].mean(), 1)
        )

    with col3:
        st.metric(
            "平均總分",
            round(filtered_df["總分"].mean(), 1)
        )

    # Color styling
    def highlight(row):
        if row["狀態"] == "強勢築底":
            return ["background-color: #d4edda"] * len(row)
        elif row["狀態"] == "築底中":
            return ["background-color: #fff3cd"] * len(row)
        elif row["狀態"] == "過度延伸":
            return ["background-color: #f8d7da"] * len(row)
        else:
            return [""] * len(row)

    st.dataframe(
        filtered_df.style.apply(highlight, axis=1),
        use_container_width=True,
        height=700
    )
