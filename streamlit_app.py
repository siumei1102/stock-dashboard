import streamlit as st
import yfinance as yf
import pandas as pd

st.set_page_config(page_title="股票 Dashboard", layout="wide")

st.title("📈 股票觀察 Dashboard 測試版")

watchlist = ["QQQ", "NVDA", "MSFT", "AMZN", "GOOGL"]

results = []

for ticker in watchlist:
    st.write(f"正在下載：{ticker}")
    df = yf.download(ticker, period="6mo", interval="1d", progress=False)

    if df.empty:
        st.error(f"{ticker} 沒有資料")
    else:
        price = float(df["Close"].iloc[-1])
        results.append({
            "代號": ticker,
            "現價": round(price, 2),
            "資料筆數": len(df)
        })

result_df = pd.DataFrame(results)

if result_df.empty:
    st.warning("沒有結果")
else:
    st.success("成功下載資料")
    st.dataframe(result_df, use_container_width=True)
