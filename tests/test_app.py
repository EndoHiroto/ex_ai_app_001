"""Streamlit 画面のスモークテスト（ネットワーク不要）。"""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from stock_predictor.disclaimer import DISCLAIMER

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def test_app_runs_without_exception():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert at.title[0].value == "📈 株価予想アプリ"


def test_disclaimer_always_shown():
    at = AppTest.from_file(APP, default_timeout=30).run()
    warnings = [w.value for w in at.warning]
    assert any(DISCLAIMER in w for w in warnings)


def test_disclaimer_text():
    assert "投資助言ではありません" in DISCLAIMER
    assert "ご自身の責任" in DISCLAIMER
