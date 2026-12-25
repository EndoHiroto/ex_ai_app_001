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

## 2026-12-25
**やったこと**
- 未マージのPRが3本（#2 Viewer改善、#3 ステップ4 移動平均、#4 ステップ2 yfinance取得）たまっているため、ルールに従い新しい機能の実装は見送った。

**確認方法**
- GitHub API で未マージPRを確認。3本とも main とコンフリクトなし（mergeable=clean）。
- 変更ファイルの重なり：#2 は `app.py`・`stock_predictor/charts.py`、#3 は `stock_predictor/indicators/`、#4 は `stock_predictor/fetch.py` で、コードの重なりはほぼない。共通して重なるのは `DEVLOG.md`・`README.md`・`ROADMAP.md` の追記部分のみ。

**次にやるとよいこと**
- オーナーによる #4 → #3 → #2 の順のレビュー・マージ（ROADMAPの番号順。DEVLOG/README/ROADMAP の追記は後続PRで小さなコンフリクトになる可能性あり）。
- マージ後：ステップ3（サイドバーで銘柄・期間選択、#2のローソク足と #4 の取得処理をつなぐ）またはステップ5（RSI）。

## 2026-12-26
**やったこと**
- 未マージのPRが引き続き3本（#2、#3、#4）あるため、ルールに従い新しい機能の実装は見送った（2日連続）。

**確認方法**
- GitHub API で未マージPRを確認。3本とも mergeable=clean、レビューコメントなし。

**次にやるとよいこと**
- オーナーによる #4 → #3 → #2 の順のレビュー・マージ。マージされるまで新機能の開発は止まったまま。
- マージ後：ステップ3（サイドバーで銘柄・期間選択）またはステップ5（RSI）。
