"""stock_predictor.fetch のテスト（yfinance はモックし、ネットワークは使わない）。"""

from pathlib import Path

import pandas as pd
import pytest

from stock_predictor.data import REQUIRED_COLUMNS, load_csv
from stock_predictor.fetch import (
    FetchError,
    fetch_prices,
    load_prices,
    normalize_ticker,
    tidy_download,
)

FIXTURE = Path(__file__).parent / "fixtures" / "sample_prices.csv"


def _raw_like_yfinance(ticker: str = "7203.T", multiindex: bool = True, tz: bool = True) -> pd.DataFrame:
    """yfinance.download の戻り値に似せたデータを fixture から作る。"""
    df = load_csv(FIXTURE).head(30).copy()
    df.insert(4, "Adj Close", df["Close"] * 0.99)
    df = df.iloc[::-1]  # 降順で来ても昇順に整うことを確認するため
    if tz:
        df.index = df.index.tz_localize("Asia/Tokyo")
    if multiindex:
        df.columns = pd.MultiIndex.from_product([df.columns, [ticker]], names=["Price", "Ticker"])
    return df


class FakeDownloader:
    def __init__(self, result=None, exc=None):
        self.result, self.exc, self.calls = result, exc, []

    def __call__(self, ticker, period):
        self.calls.append((ticker, period))
        if self.exc:
            raise self.exc
        return self.result


@pytest.mark.parametrize(
    "given, expected",
    [("7203", "7203.T"), (" aapl ", "AAPL"), ("^n225", "^N225"), ("BRK-B", "BRK-B"), ("6758.t", "6758.T")],
)
def test_normalize_ticker(given, expected):
    assert normalize_ticker(given) == expected


@pytest.mark.parametrize("bad", ["", "   ", "AA PL", "トヨタ", "A;rm -rf", "X" * 30])
def test_normalize_ticker_rejects_invalid(bad):
    with pytest.raises(ValueError):
        normalize_ticker(bad)


@pytest.mark.parametrize("multiindex", [True, False])
def test_tidy_download_formats(multiindex):
    out = tidy_download(_raw_like_yfinance(multiindex=multiindex), "7203.T")
    assert list(out.columns) == REQUIRED_COLUMNS
    assert out.index.tz is None
    assert out.index.is_monotonic_increasing
    assert len(out) == 30
    expected = load_csv(FIXTURE).head(30)
    assert out["Close"].tolist() == pytest.approx(expected["Close"].tolist())


def test_tidy_download_empty_raises():
    with pytest.raises(FetchError, match="空"):
        tidy_download(pd.DataFrame(), "ZZZZ")


def test_fetch_prices_uses_downloader_with_normalized_ticker():
    fake = FakeDownloader(result=_raw_like_yfinance())
    out = fetch_prices("7203", "6mo", downloader=fake)
    assert fake.calls == [("7203.T", "6mo")]
    assert len(out) == 30


def test_fetch_prices_rejects_bad_period():
    with pytest.raises(ValueError, match="期間"):
        fetch_prices("AAPL", "3w", downloader=FakeDownloader(result=_raw_like_yfinance()))


def test_fetch_prices_wraps_network_error():
    fake = FakeDownloader(exc=ConnectionError("no network"))
    with pytest.raises(FetchError, match="取得に失敗"):
        fetch_prices("AAPL", downloader=fake)


def test_load_prices_success():
    res = load_prices("7203", "1y", downloader=FakeDownloader(result=_raw_like_yfinance()))
    assert res.source == "yfinance"
    assert not res.is_sample
    assert res.ticker == "7203.T"
    assert res.message == ""


@pytest.mark.parametrize(
    "fake",
    [FakeDownloader(exc=ConnectionError("no network")), FakeDownloader(result=pd.DataFrame())],
)
def test_load_prices_falls_back_to_sample(fake):
    res = load_prices("AAPL", downloader=fake)
    assert res.is_sample
    assert len(res.prices) == 260
    assert "サンプルデータ" in res.message


def test_load_prices_invalid_ticker_falls_back_without_download():
    fake = FakeDownloader(result=_raw_like_yfinance())
    res = load_prices("トヨタ", downloader=fake)
    assert res.is_sample
    assert fake.calls == []
    assert "形式" in res.message
