# DEVLOG

## 2026-12-22
**やったこと**
- ROADMAP.md を作成（要件を20ステップに分割）。
- ステップ1：プロジェクトの雛形を実装。
  - `requirements.txt` / `.gitignore`（`.env` を除外）/ `.env.example` / `pytest.ini`
  - `stock_predictor/`：注意書き定数（`disclaimer.py`）、OHLCVデータの読み込み・検証（`data.py`）
  - 同梱サンプルデータ（架空銘柄・合成データ 260営業日）を `stock_predictor/sample_data/` と `tests/fixtures/` に配置
  - `app.py`：Streamlit の最小画面（注意書きを画面上部と下部に常時表示、終値チャート、主要数値、直近データ）

**確認方法**
- `pytest -q` → 8件成功（データ読み込み・検証、Streamlit AppTest による画面起動と注意書き表示の確認）。ネットワーク不要。
- `streamlit run app.py --server.headless true` を起動し、`/_stcore/health` が 200 を返すことを確認。

**次にやるとよいこと**
- ステップ2：yfinance でのデータ取得（失敗時はサンプルにフォールバック、`st.cache_data` でキャッシュ）。テストは yfinance をモックする。
