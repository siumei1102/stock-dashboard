import streamlit as st
import yfinance as yf
import pandas as pd
from ta.momentum import RSIIndicator
from ta.volatility import AverageTrueRange

st.set_page_config(page_title="股票觀察 Dashboard", layout="wide")

st.title("📈 股票觀察 Dashboard")
st.caption("Core ETF + Satellite + Exploratory Watchlist")

watchlist = [
    "QQQ", "VT",
    "NVDA", "AVGO", "TSM", "ASML",
    "MSFT", "AMZN", "GOOGL", "META",
    "PANW", "CRWD",
    "ETN", "GEV", "VRT",
    "V", "MA", "COST",
    "LLY", "ISRG",
    "TSLA", "PLTR", "RKLB"
]

@st.cache_data(ttl=1800)
def run_scan():
    results = []

    for ticker in watchlist:
        try:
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

            stock = yf.Ticker(ticker)
            info = stock.info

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
            vol_ratio = float(volume.iloc[-1] / volume.rolling(20).mean().iloc[-1])

            atr_recent = atr.tail(20).mean()
            atr_old = atr.iloc[-60:-40].mean()
            atr_contracting = atr_recent < atr_old

            technical_score = 0
            if price > ma50_now:
                technical_score += 2
            if 40 <= rsi_now <= 70:
                technical_score += 2
            if return_3m > 0:
                technical_score += 2
            if near_ma50 < 15:
                technical_score += 2
            if vol_ratio < 1.2:
                technical_score += 1

            pe = info.get("trailingPE")
            forward_pe = info.get("forwardPE")
            roe = info.get("returnOnEquity")
            profit_margin = info.get("profitMargins")
            revenue_growth = info.get("revenueGrowth")
            beta = info.get("beta")
            market_cap = info.get("marketCap")

            fundamental_score = 0
            if pe is not None and pe > 0 and pe < 50:
                fundamental_score += 1
            if forward_pe is not None and forward_pe > 0 and forward_pe < 40:
                fundamental_score += 1
            if roe is not None and roe > 0.15:
                fundamental_score += 2
            if profit_margin is not None and profit_margin > 0.10:
                fundamental_score += 2
            if revenue_growth is not None and revenue_growth > 0.05:
                fundamental_score += 2

            total_score = technical_score + fundamental_score

            vcp_score = 0
            if atr_contracting:
                vcp_score += 25
            if vol_ratio < 0.8:
                vcp_score += 25
            if abs(near_ma50) <= 10:
                vcp_score += 20
            if 40 <= rsi_now <= 65:
                vcp_score += 15
            if return_3m > 0:
                vcp_score += 15

            entry_price = ma50_now * 1.02
            stop_price = ma50_now * 0.95
            target_price = entry_price + (entry_price - stop_price) * 2
            rr_ratio = 2.0

            if near_ma50 > 20 or rsi_now > 75:
                status = "過度延伸"
                action = "等回調"
                comment = "升幅較大，暫時不宜追價。"
            elif vcp_score >= 75:
                status = "強勢築底"
                action = "可優先研究"
                comment = "波幅收縮、成交量偏低，接近成熟 setup。"
            elif vcp_score >= 60:
                status = "築底中"
                action = "值得關注"
                comment = "值得觀察，等待突破或回踩確認。"
            elif price > ma50_now and return_3m > 0:
                status = "上升趨勢"
                action = "觀察"
                comment = "趨勢仍在，但位置未必是最佳買點。"
            else:
                status = "等待"
                action = "暫時等待"
                comment = "暫時未有明確買入條件。"

            results.append({
                "代號": ticker,
                "公司": info.get("shortName", ""),
                "產業": info.get("sector", ""),
                "現價": round(price, 2),
                "總分": total_score,
                "技術分": technical_score,
                "基本面分": fundamental_score,
                "VCP分": vcp_score,
                "狀態": status,
                "行動": action,
                "RSI": round(rsi_now, 1),
                "ATR%": round(atr_pct, 2),
                "成交量比": round(vol_ratio, 2),
                "3個月回報%": round(return_3m, 2),
                "距離MA50%": round(near_ma50, 2),
                "入場價": round(entry_price, 2),
                "止蝕價": round(stop_price, 2),
                "目標價": round(target_price, 2),
                "R:R": rr_ratio,
                "PE": round(pe, 1) if pe else None,
                "Forward PE": round(forward_pe, 1) if forward_pe else None,
                "ROE%": round(roe * 100, 1) if roe else None,
                "利潤率%": round(profit_margin * 100, 1) if profit_margin else None,
                "收入增長%": round(revenue_growth * 100, 1) if revenue_growth else None,
                "Beta": round(beta, 2) if beta else None,
                "市值(B)": round(market_cap / 1e9, 1) if market_cap else None,
                "評語": comment
            })

        except Exception as e:
            results.append({
                "代號": ticker,
                "公司": "",
                "產業": "",
                "現價": None,
                "總分": 0,
                "技術分": 0,
                "基本面分": 0,
                "VCP分": 0,
                "狀態": "錯誤",
                "行動": "檢查",
                "RSI": None,
                "ATR%": None,
                "成交量比": None,
                "3個月回報%": None,
                "距離MA50%": None,
                "入場價": None,
                "止蝕價": None,
                "目標價": None,
                "R:R": None,
                "PE": None,
                "Forward PE": None,
                "ROE%": None,
                "利潤率%": None,
                "收入增長%": None,
                "Beta": None,
                "市值(B)": None,
                "評語": str(e)
            })

    result_df = pd.DataFrame(results)

    if not result_df.empty:
        result_df = result_df.sort_values(
            by=["VCP分", "總分", "3個月回報%"],
            ascending=False
        )

    return result_df


st.sidebar.header("設定")
if st.sidebar.button("重新更新資料"):
    st.cache_data.clear()
    st.rerun()

with st.spinner("正在分析股票..."):
    result_df = run_scan()

if result_df.empty:
    st.warning("沒有結果")
else:
    status_options = list(result_df["狀態"].unique())

    selected_status = st.sidebar.multiselect(
        "篩選狀態",
        options=status_options,
        default=status_options
    )

    filtered_df = result_df[result_df["狀態"].isin(selected_status)]

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("股票數量", len(filtered_df))

    with col2:
        st.metric("平均 VCP 分", round(filtered_df["VCP分"].mean(), 1))

    with col3:
        st.metric("平均總分", round(filtered_df["總分"].mean(), 1))

    with col4:
        strong_count = len(filtered_df[filtered_df["狀態"] == "強勢築底"])
        st.metric("強勢築底", strong_count)

    st.divider()

    def highlight_rows(row):
        if row["狀態"] == "強勢築底":
            return ["background-color: #0f5132; color: white"] * len(row)
        elif row["狀態"] == "築底中":
            return ["background-color: #664d03; color: white"] * len(row)
        elif row["狀態"] == "過度延伸":
            return ["background-color: #842029; color: white"] * len(row)
        elif row["狀態"] == "錯誤":
            return ["background-color: #444444; color: white"] * len(row)
        else:
            return [""] * len(row)

    display_columns = [
        "代號", "公司", "產業", "現價",
        "總分", "VCP分", "狀態", "行動",
        "RSI", "ATR%", "成交量比",
        "入場價", "止蝕價", "目標價", "R:R",
        "PE", "Forward PE", "ROE%", "收入增長%",
        "市值(B)", "評語"
    ]

    st.subheader("📊 股票篩選結果")

    st.dataframe(
        filtered_df[display_columns].style.apply(highlight_rows, axis=1),
        use_container_width=True,
        height=750
    )

    st.caption("提示：入場價 / 止蝕價 / 目標價是根據 MA50 及 2R 風險回報自動估算，只作參考。")
