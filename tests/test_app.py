"""Streamlit 画面のスモークテスト（ネットワーク不要）。"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from stock_predictor.charts import PERIODS
from stock_predictor.disclaimer import DISCLAIMER

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def _run():
    return AppTest.from_file(APP, default_timeout=30).run()


def test_app_runs_without_exception():
    at = _run()
    assert not at.exception
    assert any("株価予想アプリ" in m.value for m in at.markdown)


def test_disclaimer_always_shown():
    at = _run()
    shown = [m.value for m in at.markdown if DISCLAIMER in m.value]
    assert len(shown) >= 2  # 上部バナーとフッター


@pytest.mark.parametrize("period", list(PERIODS))
def test_each_period_renders(period):
    at = _run()
    at.sidebar.radio(key="period").set_value(period).run()
    assert not at.exception
    assert len(at.metric) == 5


def test_disclaimer_text():
    assert "投資助言ではありません" in DISCLAIMER
    assert "ご自身の責任" in DISCLAIMER


# --- ステップ3：サイドバーの銘柄コード入力（yfinance はモックし、ネットワーク不要） ---

import pandas as pd  # noqa: E402

import stock_predictor.fetch as fetch  # noqa: E402
from stock_predictor.data import load_sample_prices  # noqa: E402


@pytest.fixture(autouse=True)
def _clear_cache():
    import streamlit as st

    st.cache_data.clear()
    yield
    st.cache_data.clear()


def _select_yahoo(at, ticker="7203"):
    at.sidebar.radio(key="source").set_value("Yahoo Finance（実データ）").run()
    at.sidebar.text_input[0].set_value(ticker).run()
    return at


def test_sample_mode_has_no_ticker_input():
    at = _run()
    assert len(at.sidebar.text_input) == 0
    assert any("DEMO・サンプルデータ" in m.value for m in at.markdown)


def test_yahoo_mode_shows_fetched_ticker(monkeypatch):
    calls = []

    def fake_download(ticker, period):
        calls.append((ticker, period))
        return load_sample_prices().tail(300) * 1.0

    monkeypatch.setattr(fetch, "_yfinance_download", fake_download)
    at = _select_yahoo(_run(), "6758")
    assert not at.exception
    assert ("6758.T", "2y") in calls
    assert any("6758.T・Yahoo Finance" in m.value for m in at.markdown)
    assert len(at.info) == 0
    assert len(at.metric) == 5


def test_yahoo_failure_falls_back_to_sample(monkeypatch):
    def broken(ticker, period):
        raise ConnectionError("network unreachable")

    monkeypatch.setattr(fetch, "_yfinance_download", broken)
    at = _select_yahoo(_run(), "AAPL")
    assert not at.exception
    assert any("サンプルデータ" in i.value for i in at.info)
    assert any("DEMO・サンプルデータ" in m.value for m in at.markdown)
    shown = [m.value for m in at.markdown if DISCLAIMER in m.value]
    assert len(shown) >= 2


def test_invalid_ticker_does_not_download(monkeypatch):
    def must_not_call(ticker, period):
        raise AssertionError("不正な銘柄コードでダウンロードしてはいけない")

    monkeypatch.setattr(fetch, "_yfinance_download", must_not_call)
    at = _select_yahoo(_run(), "<script>")
    assert not at.exception
    assert any("形式が正しくありません" in i.value for i in at.info)
    # 入力値がそのまま HTML として埋め込まれないこと
    assert not any("<script>" in m.value for m in at.markdown)


def test_too_little_data_shows_warning(monkeypatch):
    def one_row(ticker, period):
        return load_sample_prices().tail(1)

    monkeypatch.setattr(fetch, "_yfinance_download", one_row)
    at = _select_yahoo(_run(), "AAPL")
    assert not at.exception
    assert len(at.warning) == 1
    assert len(at.metric) == 0
