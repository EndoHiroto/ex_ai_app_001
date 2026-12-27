from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from stock_predictor.data import load_csv
from stock_predictor.indicators import (
    ZONE_NEUTRAL,
    ZONE_OVERBOUGHT,
    ZONE_OVERSOLD,
    add_rsi,
    describe_rsi_status,
    rsi,
    rsi_zone,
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


def test_rsi_hand_calculated():
    # 差分 [_, +1, -1, +2]、window=2
    # 2日目: 平均上昇0.5 / 平均下落0.5 → 50
    # 3日目: 上昇(0.5+2)/2=1.25, 下落(0.5+0)/2=0.25 → RS=5 → 100-100/6
    out = rsi(_series([1, 2, 1, 3]), window=2)
    assert out.iloc[:2].isna().all()
    np.testing.assert_allclose(out.iloc[2:].to_numpy(), [50.0, 100 - 100 / 6])


def test_rsi_matches_naive_wilder_loop():
    prices = load_csv(FIXTURE)
    close = prices["Close"].to_numpy()
    n = 14
    d = np.diff(close)
    g, l = np.clip(d, 0, None), np.clip(-d, 0, None)
    ag, al = g[:n].mean(), l[:n].mean()
    expected = [100 - 100 / (1 + ag / al)]
    for i in range(n, len(d)):
        ag = (ag * (n - 1) + g[i]) / n
        al = (al * (n - 1) + l[i]) / n
        expected.append(100 - 100 / (1 + ag / al))
    out = rsi(prices["Close"], n)
    assert out.iloc[:n].isna().all()
    np.testing.assert_allclose(out.iloc[n:].to_numpy(), expected)


def test_rsi_extremes_and_range():
    up = rsi(_series(range(1, 31)))
    down = rsi(_series(range(30, 0, -1)))
    flat = rsi(_series([5.0] * 30))
    assert (up.dropna() == 100).all()
    assert (down.dropna() == 0).all()
    assert (flat.dropna() == 50).all()

    values = rsi(load_csv(FIXTURE)["Close"]).dropna()
    assert ((values >= 0) & (values <= 100)).all()


@pytest.mark.parametrize("bad", [0, 1, 2.5])
def test_invalid_window(bad):
    with pytest.raises(ValueError):
        rsi(_series(range(30)), bad)


def test_not_enough_data_is_all_nan():
    assert rsi(_series(range(10)), 14).isna().all()


def test_rsi_zone():
    zone = rsi_zone(_series([80, 70, 50, 30, 10, np.nan]))
    assert zone.tolist() == [
        ZONE_OVERBOUGHT,
        ZONE_OVERBOUGHT,
        ZONE_NEUTRAL,
        ZONE_OVERSOLD,
        ZONE_OVERSOLD,
        ZONE_NEUTRAL,
    ]
    with pytest.raises(ValueError):
        rsi_zone(_series([50]), overbought=30, oversold=70)


def test_no_lookahead():
    """途中までのデータで計算した値が、全期間で計算した値と一致する（未来を使っていない）。"""
    prices = load_csv(FIXTURE)
    full = add_rsi(prices)
    cut = 120
    partial = add_rsi(prices.iloc[:cut])
    cols = ["RSI", "RSI_zone"]
    pd.testing.assert_frame_equal(partial[cols], full[cols].iloc[:cut])


def test_add_rsi_does_not_modify_input():
    prices = load_csv(FIXTURE)
    before = prices.copy()
    out = add_rsi(prices)
    pd.testing.assert_frame_equal(prices, before)
    assert {"RSI", "RSI_zone"} <= set(out.columns)


def test_describe_overbought_and_oversold():
    up = add_rsi(_prices([100 + i + (i % 3 == 0) * -0.5 for i in range(40)]))
    assert "買われすぎ" in describe_rsi_status(up)
    down = add_rsi(_prices([100 - i + (i % 3 == 0) * 0.5 for i in range(40)]))
    assert "売られすぎ" in describe_rsi_status(down)


def test_describe_rebound_from_oversold():
    # 下落が続いて売られすぎ → 直近で急反発
    close = [100 - i for i in range(30)] + [71, 74, 78, 82]
    df = add_rsi(_prices(close))
    text = describe_rsi_status(df)
    assert "上抜け" in text and "反発" in text


def test_describe_not_enough_data():
    assert "データが不足" in describe_rsi_status(add_rsi(_prices(range(5))))
