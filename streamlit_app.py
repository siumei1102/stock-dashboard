import streamlit as st
import yfinance as yf
import pandas as pd

st.set_page_config(page_title="股票觀察 Dashboard", layout="wide")

st.title("📈 股票觀察 Dashboard")
st.caption("VCP + ATR + RSI + 入場 / 止蝕 / 目標")

watchlist = [
    "QQQ", "VT", "NVDA", "AVGO", "TSM", "ASML",
    "MSFT", "AMZN", "GOOGL", "META",
    "PANW", "CRWD", "ETN", "GEV", "VRT",
    "V", "MA", "COST", "LLY", "ISRG",
    "TSLA", "PLTR", "RKLB"
]

def calc_rsi(close, period=14):
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def calc_atr(high, low, close, period=14):
    prev_close = close.shift(1)
    tr = pd.concat([
        high - low,
        (high - prev_close).abs(),
        (low - prev_close).abs()
    ], axis=1).max(axis=1)
    return tr.rolling(period).mean()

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

            close = df["Close"].squeeze()
            high = df["High"].squeeze()
            low = df["Low"].squeeze()
            volume = df["Volume"].squeeze()

            price = float(close.iloc[-1])
            ma50 = close.rolling(50).mean()
            ma50_now = float(ma50.iloc[-1])

            rsi = calc_rsi(close)
            rsi_now = float(rsi.iloc[-1])

            atr = calc_atr(high, low, close)
            atr_now = float(atr.iloc[-1])

            return_3m = ((price / float(close.iloc[-63])) - 1) * 100
            near_ma50 = ((price / ma50_now) - 1) * 100
            atr_pct = (atr_now / price) * 100
            vol_ratio = float(volume.iloc[-1] / volume.rolling(20).mean().iloc[-1])

            atr_contracting = atr.tail(20).mean() < atr.iloc[-60:-40].mean()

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

            total_score = 0
            if price > ma50_now:
                total_score += 2
            if 40 <= rsi_now <= 70:
                total_score += 2
            if return_3m > 0:
                total_score += 2
            if near_ma50 < 15:
                total_score += 2
            if vol_ratio < 1.2:
                total_score += 1

            entry = ma50_now * 1.02
            stop = ma50_now * 0.95
            target = entry + (entry - stop) * 2

            if near_ma50 > 20 or rsi_now > 75:
                status = "過度延伸"
                action = "等回調"
                comment = "升幅較大，暫時不宜追價。"
            elif vcp_score >= 75:
                status = "強勢築底"
                action = "可優先研究"
                comment = "波幅收縮，成交量偏低，接近成熟 setup。"
            elif vcp_score >= 60:
                status = "築底中"
                action = "值得關注"
                comment = "值得觀察，等待突破或回踩確認。"
            elif price > ma50_now:
                status = "上升趨勢"
                action = "觀察"
                comment = "趨勢仍在，但位置未必是最佳買點。"
            else:
                status = "等待"
                action = "暫時等待"
                comment = "暫時未有明確買入條件。"

            results.append({
                "代號": ticker,
                "現價": round(price, 2),
                "總分": total_score,
                "VCP分": vcp_score,
                "狀態": status,
                "行動": action,
                "RSI": round(rsi_now, 1),
                "ATR%": round(atr_pct, 2),
                "成交量比": round(vol_ratio, 2),
                "3個月回報%": round(return_3m, 2),
                "距離MA50%": round(near_ma50, 2),
                "入場價": round(entry, 2),
                "止蝕價": round(stop, 2),
                "目標價": round(target, 2),
                "R:R": 2.0,
                "評語": comment
            })

        except Exception as e:
            results.append({
                "代號": ticker,
                "現價": None,
                "總分": 0,
                "VCP分": 0,
                "狀態": "錯誤",
                "行動": "檢查",
                "評語": str(e)
            })

    df = pd.DataFrame(results)
    return df.sort_values(by=["VCP分", "總分"], ascending=False)

if st.sidebar.button("重新更新資料"):
    st.cache_data.clear()
    st.rerun()

result_df = run_scan()

st.metric("股票數量", len(result_df))
st.metric("強勢築底", len(result_df[result_df["狀態"] == "強勢築底"]))

def highlight(row):
    if row["狀態"] == "強勢築底":
        return ["background-color: #0f5132; color: white"] * len(row)
    elif row["狀態"] == "築底中":
        return ["background-color: #664d03; color: white"] * len(row)
    elif row["狀態"] == "過度延伸":
        return ["background-color: #842029; color: white"] * len(row)
    elif row["狀態"] == "錯誤":
        return ["background-color: #444444; color: white"] * len(row)
    return [""] * len(row)

st.dataframe(
    result_df.style.apply(highlight, axis=1),
    use_container_width=True,
    height=750
)
