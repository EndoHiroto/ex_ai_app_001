"""株価予想アプリ（Streamlit）の画面。

起動: streamlit run app.py
"""

import streamlit as st

from stock_predictor.data import load_sample_prices
from stock_predictor.disclaimer import DISCLAIMER


def render_disclaimer() -> None:
    st.warning(f"⚠️ {DISCLAIMER}")


def main() -> None:
    st.set_page_config(page_title="株価予想アプリ", page_icon="📈", layout="wide")
    st.title("📈 株価予想アプリ")
    render_disclaimer()

    st.sidebar.header("設定")
    st.sidebar.caption("現在はサンプルデータ（架空の銘柄・合成データ）のみ表示します。")

    prices = load_sample_prices()

    st.subheader("サンプル銘柄の終値")
    st.line_chart(prices["Close"])

    col1, col2, col3 = st.columns(3)
    last, prev = prices["Close"].iloc[-1], prices["Close"].iloc[-2]
    col1.metric("最新終値", f"{last:,.2f}", f"{(last / prev - 1) * 100:+.2f}%")
    col2.metric("期間高値", f"{prices['High'].max():,.2f}")
    col3.metric("期間安値", f"{prices['Low'].min():,.2f}")

    with st.expander("データ（直近10日）"):
        st.dataframe(prices.tail(10))

    st.caption(DISCLAIMER)


if __name__ == "__main__":
    main()
