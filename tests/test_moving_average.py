from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from stock_predictor.data import load_csv
from stock_predictor.indicators import (
    CROSS_DEAD,
    CROSS_GOLDEN,
    CROSS_NONE,
    add_moving_averages,
    cross_events,
    describe_ma_status,
    detect_crosses,
    ema,
    sma,
)

FIXTURE = Path(__file__).parent / "fixtures" / "sample_prices.csv"


def _series(values):
    idx = pd.bdate_range("2025-01-01", periods=len(values))
    return pd.Series(values, index=idx, dtype=float)


def _prices(close):
    s = _series(close)
    return pd.DataFrame(
        {"Open": s, "High": s, "Low": s, "Close": s, "Volume": 1000.0}, index=s.index
    )


def test_sma_values():
    out = sma(_series([1, 2, 3, 4, 5]), 3)
    assert out.iloc[:2].isna().all()
    assert out.iloc[2:].tolist() == [2.0, 3.0, 4.0]


def test_ema_matches_recursive_formula():
    values = [10, 11, 12, 11, 13, 14]
    out = ema(_series(values), 3)
    alpha = 2 / (3 + 1)
    expected = [values[0]]
    for v in values[1:]:
        expected.append(alpha * v + (1 - alpha) * expected[-1])
    assert out.iloc[:2].isna().all()
    np.testing.assert_allclose(out.iloc[2:].to_numpy(), expected[2:])


@pytest.mark.parametrize("bad", [0, -1, 2.5])
def test_invalid_window(bad):
    with pytest.raises(ValueError):
        sma(_series([1, 2, 3]), bad)


def test_detect_crosses_golden_and_dead():
    short = _series([1, 1, 3, 3, 1, 1])
    long = _series([2, 2, 2, 2, 2, 2])
    out = detect_crosses(short, long)
    assert out.tolist() == [0, 0, CROSS_GOLDEN, 0, CROSS_DEAD, 0]


def test_detect_crosses_touch_then_break_counts_once():
    # 一度ぴったり重なってから上抜け → クロスは上抜けした日に1回だけ
    short = _series([1, 2, 3])
    long = _series([2, 2, 2])
    assert detect_crosses(short, long).tolist() == [0, 0, CROSS_GOLDEN]


def test_detect_crosses_ignores_nan():
    short = _series([np.nan, 3, 1])
    long = _series([2, 2, 2])
    assert detect_crosses(short, long).tolist() == [0, 0, CROSS_DEAD]


def test_add_moving_averages_on_trend_reversal():
    # 下落 → 上昇 → 下落 のV字・逆V字で、ゴールデン→デッドの順にクロスが出る
    close = list(range(100, 70, -1)) + list(range(70, 120)) + list(range(120, 80, -1))
    df = add_moving_averages(_prices(close), short_window=5, long_window=20)
    events = cross_events(df)
    assert events["種類"].tolist() == ["ゴールデンクロス", "デッドクロス"]
    assert set(df.columns) >= {"MA_short", "MA_long", "MA_cross"}


def test_add_moving_averages_validates_args():
    df = _prices(range(30))
    with pytest.raises(ValueError):
        add_moving_averages(df, short_window=20, long_window=5)
    with pytest.raises(ValueError):
        add_moving_averages(df, kind="wma")


@pytest.mark.parametrize("kind", ["sma", "ema"])
def test_no_lookahead(kind):
    """途中までのデータで計算した値が、全期間で計算した値と一致する（未来を使っていない）。"""
    prices = load_csv(FIXTURE)
    full = add_moving_averages(prices, 25, 75, kind=kind)
    cut = 150
    partial = add_moving_averages(prices.iloc[:cut], 25, 75, kind=kind)
    cols = ["MA_short", "MA_long", "MA_cross"]
    pd.testing.assert_frame_equal(partial[cols], full[cols].iloc[:cut])


def test_does_not_modify_input():
    prices = load_csv(FIXTURE)
    before = prices.copy()
    add_moving_averages(prices)
    pd.testing.assert_frame_equal(prices, before)


def test_describe_status_texts():
    close = list(range(100, 70, -1)) + list(range(70, 120))
    df = add_moving_averages(_prices(close), short_window=5, long_window=20)
    text = describe_ma_status(df)
    assert "上昇基調" in text
    assert "ゴールデンクロス" in text

    short_df = add_moving_averages(_prices(range(10)), short_window=5, long_window=20)
    assert "データが不足" in describe_ma_status(short_df)


def test_describe_status_no_cross():
    df = add_moving_averages(_prices(range(1, 60)), short_window=5, long_window=20)
    assert (df["MA_cross"] == CROSS_NONE).all()
    assert "クロスは発生していません" in describe_ma_status(df)
