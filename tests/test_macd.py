from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from stock_predictor.data import load_csv
from stock_predictor.indicators.macd import (
    CROSS_DEAD,
    CROSS_GOLDEN,
    add_macd,
    describe_macd_status,
    macd,
)

FIXTURE = Path(__file__).parent / "fixtures" / "sample_prices.csv"


def _series(values):
    idx = pd.bdate_range("2024-01-01", periods=len(values))
    return pd.Series(np.asarray(values, dtype=float), index=idx)


def _prices(values):
    close = _series(values)
    return pd.DataFrame(
        {"Open": close, "High": close + 1, "Low": close - 1, "Close": close, "Volume": 1000},
        index=close.index,
    )


def test_macd_values_match_manual_calculation():
    rng = np.random.default_rng(0)
    close = _series(100 + rng.normal(0, 1, 120).cumsum())
    m = macd(close)

    expected_line = close.ewm(span=12, adjust=False).mean() - close.ewm(span=26, adjust=False).mean()
    assert m["MACD"].iloc[:25].isna().all()
    np.testing.assert_allclose(m["MACD"].iloc[25:], expected_line.iloc[25:])

    # シグナル線: MACD線が出そろった日（25日目）から漸化式で計算した EMA(9)
    alpha = 2 / (9 + 1)
    s = m["MACD"].iloc[25]
    manual = [s]
    for v in m["MACD"].iloc[26:]:
        s = alpha * v + (1 - alpha) * s
        manual.append(s)
    manual = pd.Series(manual, index=close.index[25:])
    assert m["MACD_signal"].iloc[: 25 + 8].isna().all()
    np.testing.assert_allclose(m["MACD_signal"].iloc[33:], manual.iloc[8:])
    np.testing.assert_allclose(m["MACD_hist"].dropna(), (m["MACD"] - m["MACD_signal"]).dropna())


def test_macd_has_no_lookahead():
    df = load_csv(FIXTURE)
    full = macd(df["Close"])
    for cut in (40, 100, len(df) - 1):
        part = macd(df["Close"].iloc[:cut])
        pd.testing.assert_frame_equal(part, full.iloc[:cut])


def test_macd_sign_follows_trend():
    up = macd(_series(np.linspace(100, 200, 80)))
    down = macd(_series(np.linspace(200, 100, 80)))
    assert (up["MACD"].dropna() > 0).all()
    assert (down["MACD"].dropna() < 0).all()


def test_buy_and_sell_signals_on_v_and_inverted_v():
    v = add_macd(_prices(np.r_[np.linspace(200, 100, 60), np.linspace(100, 200, 60)]))
    buys = v.index[v["MACD_cross"] == CROSS_GOLDEN]
    assert len(buys) >= 1 and buys[0] > v.index[59]

    inv = add_macd(_prices(np.r_[np.linspace(100, 200, 60), np.linspace(200, 100, 60)]))
    sells = inv.index[inv["MACD_cross"] == CROSS_DEAD]
    assert len(sells) >= 1 and sells[0] > inv.index[59]


def test_short_data_gives_nan_signal():
    m = macd(_series(range(30)))
    assert m["MACD_signal"].isna().all()
    assert m["MACD"].notna().sum() == 5


@pytest.mark.parametrize(
    "kwargs", [{"fast": 26, "slow": 12}, {"fast": 0}, {"signal": 0}, {"slow": 2.5}]
)
def test_invalid_params(kwargs):
    with pytest.raises(ValueError):
        macd(_series(range(100)), **kwargs)


def test_add_macd_keeps_original_columns():
    df = load_csv(FIXTURE)
    out = add_macd(df)
    assert list(out.columns[: len(df.columns)]) == list(df.columns)
    assert {"MACD", "MACD_signal", "MACD_hist", "MACD_cross"} <= set(out.columns)
    assert "MACD" not in df.columns


def test_describe_insufficient_data():
    assert "不足" in describe_macd_status(add_macd(_prices(range(20))))


def test_describe_uptrend_after_v_bottom():
    df = add_macd(_prices(np.r_[np.linspace(200, 100, 60), np.linspace(100, 200, 60)]))
    text = describe_macd_status(df)
    assert "上昇の勢いが優勢" in text
    assert "買いシグナル" in text


def test_describe_weakening_momentum():
    # 加速しながら上昇したあと等速になり、ヒストグラムが縮小するケース
    accel = 100 + 0.02 * np.arange(60) ** 2
    slope = accel[-1] - accel[-2]
    close = np.r_[accel, accel[-1] + slope * np.arange(1, 6)]
    df = add_macd(_prices(close))
    text = describe_macd_status(df)
    assert "買い方向の勢いが弱まっています" in text and "転換に注意" in text


def test_describe_fixture_runs():
    text = describe_macd_status(add_macd(load_csv(FIXTURE)))
    assert text.startswith("MACD線は")
    assert "クロス" in text
