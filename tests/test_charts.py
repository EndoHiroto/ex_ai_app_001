from pathlib import Path

import pytest

from stock_predictor.charts import PERIODS, price_volume_chart, slice_period, summarize
from stock_predictor.data import load_csv

FIXTURE = Path(__file__).parent / "fixtures" / "sample_prices.csv"


@pytest.fixture
def prices():
    return load_csv(FIXTURE)


def test_slice_period_lengths(prices):
    assert len(slice_period(prices, "1ヶ月")) == 21
    assert len(slice_period(prices, "1年")) == 252
    assert len(slice_period(prices, "全期間")) == len(prices)
    # 直近側が残る
    assert slice_period(prices, "3ヶ月").index[-1] == prices.index[-1]


def test_slice_period_unknown(prices):
    with pytest.raises(ValueError):
        slice_period(prices, "10年")


def test_summarize_values(prices):
    p = slice_period(prices, "6ヶ月")
    s = summarize(p)
    close = p["Close"]
    assert s.last_close == pytest.approx(close.iloc[-1])
    assert s.period_change_pct == pytest.approx((close.iloc[-1] / close.iloc[0] - 1) * 100)
    assert s.day_change_pct == pytest.approx((close.iloc[-1] / close.iloc[-2] - 1) * 100)
    assert s.period_low <= s.last_close <= s.period_high


def test_summarize_needs_two_rows(prices):
    with pytest.raises(ValueError):
        summarize(prices.tail(1))


def test_chart_has_candles_and_volume(prices):
    fig = price_volume_chart(prices)
    kinds = [t.type for t in fig.data]
    assert kinds == ["candlestick", "bar"]
    assert len(fig.data[0].x) == len(prices)


def test_periods_are_ordered():
    finite = [v for v in PERIODS.values() if v is not None]
    assert finite == sorted(finite)
