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

## 2026-12-23
**やったこと**
- ステップ4：① 移動平均とゴールデンクロス・デッドクロス検出を `stock_predictor/indicators/moving_average.py` に実装。
  - `sma` / `ema`、`add_moving_averages`（既定は25日・75日、SMA/EMA切替）、`detect_crosses`（1/-1/0）、`cross_events`（クロス日一覧）
  - `describe_ma_status`：最新日の並び（短期線と長期線の上下）・終値の位置・直近クロスを根拠付きの日本語の文章で返す
- 画面（app.py）は未マージの PR #2 が大きく書き換えているため、今回は触らず計算モジュールとテストのみ追加。

**確認方法**
- `pytest -q` → 23件成功（新規15件）。SMA/EMAの値、クロス判定（重なってから抜けるケース・NaN）、
  V字・逆V字データでのゴールデン→デッドの順序、途中までのデータと全期間で値が一致すること（未来データを使っていない）を確認。ネットワーク不要。
- `streamlit run app.py --server.headless true` で `/_stcore/health` が 200。

**次にやるとよいこと**
- PR #2 がマージされたら、チャートに移動平均線とクロス位置のマーカー、`describe_ma_status` の文章を表示する（ステップ9の先取り）。
- ステップ5：② RSI を `stock_predictor/indicators/` に追加。
