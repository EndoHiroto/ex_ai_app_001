"""yfinance による株価データの取得（失敗時はサンプルデータにフォールバック）。

- ネットワークに依存する処理はこのモジュールに閉じ込め、``downloader`` 引数で差し替え可能にしている。
  テストではモックを渡すため、ネットワークなしで pytest が通る。
- 取得結果は ``stock_predictor.data.validate_prices`` で OHLCV 形式に整える。
- 画面側では ``st.cache_data`` で ``load_prices`` の結果をキャッシュする想定（app.py は別PRで改修中のため後続で接続）。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

import pandas as pd

from stock_predictor.data import REQUIRED_COLUMNS, load_sample_prices, validate_prices

# yfinance の period 指定。画面の選択肢として使う。
VALID_PERIODS = ("1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "max")
DEFAULT_PERIOD = "1y"

# 例: 7203.T（トヨタ）, AAPL, BRK-B, ^N225, USDJPY=X
_TICKER_RE = re.compile(r"^\^?[A-Z0-9][A-Z0-9.\-=]{0,19}$")

Downloader = Callable[[str, str], pd.DataFrame]


class FetchError(RuntimeError):
    """株価データを取得できなかったときの例外。"""


@dataclass(frozen=True)
class PriceResult:
    """取得結果。source は "yfinance" または "sample"。"""

    prices: pd.DataFrame
    ticker: str
    source: str
    message: str = ""

    @property
    def is_sample(self) -> bool:
        return self.source == "sample"


def normalize_ticker(ticker: str) -> str:
    """銘柄コードを正規化する。4桁の数字だけなら東証（.T）とみなす。"""
    t = (ticker or "").strip().upper()
    if not t:
        raise ValueError("銘柄コードが空です")
    if re.fullmatch(r"\d{4}", t):
        t = f"{t}.T"
    if not _TICKER_RE.fullmatch(t):
        raise ValueError(f"銘柄コードの形式が正しくありません: {ticker!r}")
    return t


def _yfinance_download(ticker: str, period: str) -> pd.DataFrame:
    """実際に yfinance でダウンロードする（ネットワーク必須）。"""
    import yfinance as yf  # 遅延 import：テストや未インストール環境で読み込まない

    return yf.download(
        ticker,
        period=period,
        interval="1d",
        auto_adjust=False,
        progress=False,
        threads=False,
    )


def tidy_download(raw: pd.DataFrame, ticker: str) -> pd.DataFrame:
    """yfinance の戻り値を OHLCV（日付昇順・タイムゾーンなし）に整える。"""
    if raw is None or raw.empty:
        raise FetchError(f"{ticker} のデータが空でした（銘柄コードが存在しないか、通信に失敗した可能性があります）")
    df = raw.copy()
    # yfinance 0.2.4x 以降は 1銘柄でも (項目, 銘柄) の MultiIndex 列になることがある
    if isinstance(df.columns, pd.MultiIndex):
        level = next(
            (i for i in range(df.columns.nlevels) if set(REQUIRED_COLUMNS) <= set(df.columns.get_level_values(i))),
            None,
        )
        if level is None:
            raise FetchError(f"{ticker} の列構成を解釈できませんでした")
        df.columns = df.columns.get_level_values(level)
        df = df.loc[:, ~df.columns.duplicated()]
    df.index = pd.to_datetime(df.index)
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)
    df.index.name = "Date"
    try:
        df = validate_prices(df)
    except ValueError as e:
        raise FetchError(f"{ticker} のデータ形式が不正です: {e}") from e
    df = df.dropna(subset=["Close"])
    if df.empty:
        raise FetchError(f"{ticker} の有効な終値がありませんでした")
    return df


def fetch_prices(ticker: str, period: str = DEFAULT_PERIOD, downloader: Downloader | None = None) -> pd.DataFrame:
    """銘柄の日足 OHLCV を取得する。失敗時は FetchError / ValueError を送出。"""
    if period not in VALID_PERIODS:
        raise ValueError(f"期間は {VALID_PERIODS} のいずれかを指定してください: {period!r}")
    t = normalize_ticker(ticker)
    download = downloader or _yfinance_download
    try:
        raw = download(t, period)
    except Exception as e:  # ネットワーク不通・yfinance 内部エラーなど
        raise FetchError(f"{t} の取得に失敗しました: {e}") from e
    return tidy_download(raw, t)


def load_prices(ticker: str, period: str = DEFAULT_PERIOD, downloader: Downloader | None = None) -> PriceResult:
    """取得を試み、失敗したら同梱サンプルデータにフォールバックする（画面用）。"""
    try:
        t = normalize_ticker(ticker)
        prices = fetch_prices(t, period, downloader=downloader)
        return PriceResult(prices=prices, ticker=t, source="yfinance")
    except (FetchError, ValueError) as e:
        return PriceResult(
            prices=load_sample_prices(),
            ticker=(ticker or "").strip().upper(),
            source="sample",
            message=f"{e}。代わりにサンプルデータ（架空銘柄・合成データ）を表示します。",
        )
