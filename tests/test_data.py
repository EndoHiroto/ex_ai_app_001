from pathlib import Path

import pandas as pd
import pytest

from stock_predictor.data import REQUIRED_COLUMNS, load_csv, load_sample_prices, validate_prices

FIXTURE = Path(__file__).parent / "fixtures" / "sample_prices.csv"


def test_load_fixture_csv():
    df = load_csv(FIXTURE)
    assert list(df.columns) == REQUIRED_COLUMNS
    assert isinstance(df.index, pd.DatetimeIndex)
    assert df.index.is_monotonic_increasing
    assert len(df) == 260
    assert (df["High"] >= df["Low"]).all()


def test_load_sample_prices_bundled():
    df = load_sample_prices()
    assert not df.empty
    assert df.isna().sum().sum() == 0


def test_validate_sorts_and_dedups():
    idx = pd.to_datetime(["2025-01-03", "2025-01-02", "2025-01-03"])
    df = pd.DataFrame(
        {c: [1.0, 2.0, 3.0] for c in REQUIRED_COLUMNS}, index=idx
    )
    out = validate_prices(df)
    assert list(out.index) == list(pd.to_datetime(["2025-01-02", "2025-01-03"]))
    assert out.loc["2025-01-03", "Close"] == 3.0  # 重複は後勝ち


def test_validate_missing_column():
    df = pd.DataFrame({"Close": [1.0]}, index=pd.to_datetime(["2025-01-02"]))
    with pytest.raises(ValueError, match="必要な列"):
        validate_prices(df)


def test_validate_requires_datetime_index():
    df = pd.DataFrame({c: [1.0] for c in REQUIRED_COLUMNS})
    with pytest.raises(ValueError, match="DatetimeIndex"):
        validate_prices(df)
