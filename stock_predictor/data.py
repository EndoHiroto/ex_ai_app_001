"""株価データの読み込み。

現段階ではオフラインでも動くサンプルCSVの読み込みと、データ形式の検証のみを提供する。
yfinance による実データ取得は ROADMAP のステップ2で追加する。
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = ["Open", "High", "Low", "Close", "Volume"]
SAMPLE_CSV = Path(__file__).parent / "sample_data" / "sample_prices.csv"


def validate_prices(df: pd.DataFrame) -> pd.DataFrame:
    """OHLCV形式のDataFrameか検証し、日付昇順・重複なしに整えて返す。"""
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"必要な列がありません: {missing}")
    if not isinstance(df.index, pd.DatetimeIndex):
        raise ValueError("インデックスは日付（DatetimeIndex）である必要があります")
    out = df[REQUIRED_COLUMNS].astype(float)
    out = out[~out.index.duplicated(keep="last")].sort_index()
    return out


def load_csv(path: str | Path) -> pd.DataFrame:
    """Date列を持つOHLCVのCSVを読み込む。"""
    df = pd.read_csv(path, parse_dates=["Date"], index_col="Date")
    return validate_prices(df)


def load_sample_prices() -> pd.DataFrame:
    """同梱のサンプル株価（架空の銘柄・合成データ）を読み込む。"""
    return load_csv(SAMPLE_CSV)
