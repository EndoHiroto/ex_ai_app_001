"""株価予想アプリ（Streamlit）の画面。

起動: streamlit run app.py
"""

import streamlit as st

from stock_predictor.charts import PERIODS, price_volume_chart, slice_period, summarize
from stock_predictor.data import load_sample_prices
from stock_predictor.disclaimer import DISCLAIMER

CSS = """
<style>
.block-container {padding-top: 3.5rem; max-width: 1200px;}
.app-header {display:flex; align-items:center; gap:.75rem; flex-wrap:wrap; margin-bottom:.25rem;}
.app-header h1 {font-size:1.9rem; margin:0; padding:0;}
.badge {font-size:.75rem; padding:.15rem .6rem; border-radius:999px;
        background:rgba(56,189,248,.15); color:#7dd3fc; border:1px solid rgba(56,189,248,.35);}
.subtitle {color:#94a3b8; margin:0 0 1rem 0; font-size:.95rem;}
.disclaimer {border-left:4px solid #f59e0b; background:rgba(245,158,11,.10);
             padding:.7rem 1rem; border-radius:6px; color:#fcd34d; font-size:.9rem; margin-bottom:1.2rem;}
div[data-testid="stMetric"] {background:#111a2e; border:1px solid rgba(148,163,184,.15);
             border-radius:12px; padding:.8rem 1rem;}
div[data-testid="stMetricLabel"] p {color:#94a3b8;}
.footer {color:#64748b; font-size:.8rem; text-align:center; margin-top:2rem;}
</style>
"""


def render_disclaimer() -> None:
    st.markdown(f'<div class="disclaimer">⚠️ {DISCLAIMER}</div>', unsafe_allow_html=True)


def main() -> None:
    st.set_page_config(page_title="株価予想アプリ", page_icon="📈", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)

    st.markdown(
        '<div class="app-header"><h1>📈 株価予想アプリ</h1>'
        '<span class="badge">DEMO・サンプルデータ</span></div>'
        '<p class="subtitle">テクニカル指標と機械学習で、トレンド・買い時・売り時を根拠付きで分析します（開発中）</p>',
        unsafe_allow_html=True,
    )
    render_disclaimer()

    with st.sidebar:
        st.header("⚙️ 設定")
        period = st.radio("表示期間", list(PERIODS), index=2, horizontal=True)
        st.divider()
        st.caption("現在は同梱のサンプル銘柄（架空・合成データ）を表示しています。実データ取得は次のステップで追加します。")

    prices = slice_period(load_sample_prices(), period)
    s = summarize(prices)

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("最新終値", f"{s.last_close:,.2f}", f"{s.day_change_pct:+.2f}%（前日比）", delta_color="inverse")
    c2.metric("期間騰落率", f"{s.period_change_pct:+.2f}%")
    c3.metric("期間高値", f"{s.period_high:,.2f}")
    c4.metric("期間安値", f"{s.period_low:,.2f}")
    c5.metric("平均出来高", f"{s.avg_volume / 1e6:,.2f}M")

    tab_chart, tab_data = st.tabs(["📊 チャート", "🗂 データ"])
    with tab_chart:
        st.plotly_chart(price_volume_chart(prices), width="stretch")
        st.caption(f"最終データ日：{s.last_date:%Y-%m-%d}　上昇（陽線）=赤 / 下落（陰線）=青緑")
    with tab_data:
        st.dataframe(
            prices.sort_index(ascending=False).style.format(
                {"Open": "{:,.2f}", "High": "{:,.2f}", "Low": "{:,.2f}", "Close": "{:,.2f}", "Volume": "{:,.0f}"}
            ),
            width="stretch",
            height=420,
        )

    st.markdown(f'<div class="footer">{DISCLAIMER}</div>', unsafe_allow_html=True)


if __name__ == "__main__":
    main()
