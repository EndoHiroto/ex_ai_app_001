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
    at.sidebar.radio[0].set_value(period).run()
    assert not at.exception
    assert len(at.metric) == 5


def test_disclaimer_text():
    assert "投資助言ではありません" in DISCLAIMER
    assert "ご自身の責任" in DISCLAIMER
