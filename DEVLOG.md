# DEVLOG

## 2026-12-22（追加：Viewer の見た目改善）
**やったこと**
- オーナーの依頼で画面デザインを先行して改善（ROADMAP ステップ3の一部を前倒し）。
  - ダークテーマ（`.streamlit/config.toml`）とカスタムCSS（ヘッダー、DEMOバッジ、注意書きバナー、指標カード）
  - Plotly でローソク足＋出来高の2段チャート（上昇=赤／下落=青緑、土日を詰めて表示）
  - サイドバーで表示期間（1ヶ月〜全期間）を選択、主要数値5つ（最新終値・期間騰落率・高値・安値・平均出来高）
  - 「チャート」「データ」タブ
  - `stock_predictor/charts.py` に期間の絞り込み・集計・チャート作成を分離
- Streamlit の非推奨引数 `use_container_width` を `width="stretch"` に置き換え。

**確認方法**
- `pytest -q` → 19件成功（期間ごとの画面描画、集計値、チャート構成、注意書きの上部・フッター表示）。
- Streamlit を起動し、Playwright でスクリーンショットを撮って表示崩れがないことを目視確認。

**次にやるとよいこと**
- ステップ2：yfinance での実データ取得と銘柄コード入力（失敗時はサンプルにフォールバック）。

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
