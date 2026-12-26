"""画面用のチャートと集計値。"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# 日本の慣習に合わせ、上昇（陽線）を赤、下落（陰線）を青緑で表示する
UP_COLOR = "#ef4444"
DOWN_COLOR = "#14b8a6"

PERIODS = {"1ヶ月": 21, "3ヶ月": 63, "6ヶ月": 126, "1年": 252, "全期間": None}


def slice_period(prices: pd.DataFrame, label: str) -> pd.DataFrame:
    """直近 N 営業日に絞る（ラベルは PERIODS のキー）。"""
    if label not in PERIODS:
        raise ValueError(f"未知の期間です: {label}")
    n = PERIODS[label]
    return prices if n is None else prices.tail(n)


@dataclass(frozen=True)
class Summary:
    last_close: float
    day_change_pct: float
    period_change_pct: float
    period_high: float
    period_low: float
    avg_volume: float
    last_date: pd.Timestamp


def summarize(prices: pd.DataFrame) -> Summary:
    """表示期間の主要数値を計算する。"""
    if len(prices) < 2:
        raise ValueError("集計には2日分以上のデータが必要です")
    close = prices["Close"]
    return Summary(
        last_close=float(close.iloc[-1]),
        day_change_pct=float((close.iloc[-1] / close.iloc[-2] - 1) * 100),
        period_change_pct=float((close.iloc[-1] / close.iloc[0] - 1) * 100),
        period_high=float(prices["High"].max()),
        period_low=float(prices["Low"].min()),
        avg_volume=float(prices["Volume"].mean()),
        last_date=prices.index[-1],
    )


def price_volume_chart(prices: pd.DataFrame, title: str = "") -> go.Figure:
    """ローソク足（上段）と出来高（下段）のチャートを作る。"""
    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.03, row_heights=[0.75, 0.25]
    )
    fig.add_trace(
        go.Candlestick(
            x=prices.index,
            open=prices["Open"],
            high=prices["High"],
            low=prices["Low"],
            close=prices["Close"],
            name="株価",
            increasing=dict(line=dict(color=UP_COLOR), fillcolor=UP_COLOR),
            decreasing=dict(line=dict(color=DOWN_COLOR), fillcolor=DOWN_COLOR),
        ),
        row=1,
        col=1,
    )
    up = prices["Close"] >= prices["Open"]
    fig.add_trace(
        go.Bar(
            x=prices.index,
            y=prices["Volume"],
            name="出来高",
            marker_color=[UP_COLOR if u else DOWN_COLOR for u in up],
            opacity=0.6,
        ),
        row=2,
        col=1,
    )
    fig.update_layout(
        title=title or None,
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=560,
        margin=dict(l=10, r=10, t=40 if title else 10, b=10),
        showlegend=False,
        hovermode="x unified",
        xaxis_rangeslider_visible=False,
        font=dict(family="Noto Sans JP, sans-serif"),
    )
    # 土日を詰めて表示する
    fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])], gridcolor="rgba(148,163,184,0.12)")
    fig.update_yaxes(gridcolor="rgba(148,163,184,0.12)")
    fig.update_yaxes(title_text="価格", row=1, col=1)
    fig.update_yaxes(title_text="出来高", row=2, col=1)
    return fig
