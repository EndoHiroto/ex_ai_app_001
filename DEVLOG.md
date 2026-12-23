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

## 2026-12-24
**やったこと**
- ステップ2：yfinance によるデータ取得を `stock_predictor/fetch.py` に実装。
  - `normalize_ticker`：銘柄コードの正規化と検証（4桁数字は東証 `.T` を補完、不正な文字列は拒否）
  - `fetch_prices`：日足 OHLCV を取得し、yfinance の MultiIndex 列・タイムゾーン付き日付・降順などを `validate_prices` で整形
  - `load_prices`：取得に失敗（通信不可・空データ・不正コード）したら同梱サンプルにフォールバックし、理由を `message` で返す
  - ダウンロード処理は `downloader` 引数で差し替え可能（テストはモック、ネットワーク不要）
- app.py は未マージの PR #2 が大きく書き換えているため今回は触らず、画面への接続（サイドバーの銘柄コード入力・`st.cache_data`）はステップ3で行う。

**確認方法**
- `pytest -q` → 29件成功（新規21件）。正規化・不正コード拒否、MultiIndex/単一列の両形式、通信エラーと空データ時のフォールバック、不正コード時にダウンロードしないことを確認。
- 作業環境では Yahoo Finance への接続が拒否されるため、実取得は「サンプルへのフォールバック」になることを確認（`load_prices('7203','1mo')` → source=sample）。
- `streamlit run app.py --server.headless true` で `/_stcore/health` が 200。

**次にやるとよいこと**
- PR #2 マージ後、ステップ3：サイドバーに銘柄コード入力を追加し、`load_prices` を `st.cache_data(ttl=3600)` でキャッシュして表示。フォールバック時は `message` を `st.info` で表示。
