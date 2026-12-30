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

## 2026-12-30
**やったこと**
- 未マージのPRが3本（#5 ステップ3 銘柄コード選択、#6 ステップ5 RSI、#7 ステップ6 MACD）たまっているため、ルールに従い新しい機能の実装は見送った。

**確認方法**
- GitHub API で未マージPRを確認。3本とも mergeable=clean、レビューコメントなし。
- 変更ファイルの重なり：#5 は `app.py`・`stock_predictor/fetch.py`・`README.md`、#6 は `stock_predictor/indicators/rsi.py`・`__init__.py`、#7 は `stock_predictor/indicators/macd.py`。コードの重なりはなく、共通するのは `DEVLOG.md`・`ROADMAP.md` の追記部分のみ。

**次にやるとよいこと**
- オーナーによる #5 → #6 → #7 の順のレビュー・マージ（ROADMAPの番号順。DEVLOG/ROADMAP の追記は後続PRで小さなコンフリクトになる可能性あり）。
- マージ後：ステップ7（④ ボリンジャーバンド）、または RSI・MACD・移動平均を画面に表示する作業（ステップ9の先取り）。

## 2026-12-31
**やったこと**
- 未マージのPRが引き続き3本（#5 ステップ3、#6 ステップ5 RSI、#7 ステップ6 MACD）あるため、ルールに従い新しい機能の実装は見送った（2日連続）。
- この記録は 2026-12-30 の記録（ブランチ `daily/2026-12-30`、PR未作成）に続けて `daily/2026-12-31` ブランチに追記。未マージPRを増やさないよう、今回もPRは作成していない。

**確認方法**
- GitHub API で未マージPRを確認。3本とも mergeable_state=clean、コメント・レビューコメントなし、12-28以降更新なし。

**次にやるとよいこと**
- オーナーによる #5 → #6 → #7 の順のレビュー・マージ。マージされれば次回の実行で開発を再開できる。
- 再開後：ステップ7（④ ボリンジャーバンド）、または RSI・MACD・移動平均を画面に表示する作業（ステップ9の先取り）。
