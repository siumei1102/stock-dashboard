import streamlit as st
import yfinance as yf
import pandas as pd

st.set_page_config(page_title="股票 Dashboard", layout="wide")

st.title("📈 股票觀察 Dashboard 測試版")

watchlist = ["QQQ", "NVDA", "MSFT", "AMZN", "GOOGL"]

results = []

for ticker in watchlist:
    try:
        st.write(f"正在下載：{ticker}")

        df = yf.download(
            ticker,
            period="6mo",
            interval="1d",
            auto_adjust=True,
            progress=False
        )

        if df.empty:
            st.error(f"{ticker} 沒有資料")
            continue

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        close = df["Close"].squeeze()
        price = float(close.iloc[-1])

        results.append({
            "代號": ticker,
            "現價": round(price, 2),
            "資料筆數": len(df)
        })

    except Exception as e:
        st.error(f"{ticker} 錯誤：{e}")

result_df = pd.DataFrame(results)

if result_df.empty:
    st.warning("沒有結果")
else:
    st.success("成功下載資料")
    st.dataframe(result_df, use_container_width=True)
