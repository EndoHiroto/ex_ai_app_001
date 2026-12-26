# ex_ai_app_001 — 株価予想アプリ

ブラウザで見られる株価予想・分析アプリです。機械学習と5つのテクニカル指標（移動平均・RSI・MACD・ボリンジャーバンド・出来高系）を使い、
ベテラントレーダーの視点で「有望銘柄」「買い時」「売り時」を根拠付きで表示することを目指して、少しずつ開発しています。

> ⚠️ 本アプリは学習・分析目的のツールであり、投資助言ではありません。投資判断はご自身の責任で行ってください
>
> 実際の売買・発注や資金移動を行う機能はありません（今後も作りません）。

## 技術スタック
- Python 3.10 以上（3.13 で動作確認）
- UI：Streamlit（ダークテーマ）＋ Plotly（ローソク足・出来高チャート）
- データ処理・機械学習：pandas / NumPy / scikit-learn（必要に応じて LightGBM を追加予定）
- 株価取得：yfinance（`stock_predictor/fetch.py`。取得結果は `st.cache_data` で1時間キャッシュ。取得できないときは同梱サンプルデータにフォールバック）
- テスト：pytest（Streamlit の `AppTest` で画面のスモークテスト）

## 起動方法
```bash
pip install -r requirements.txt   # 環境によっては --break-system-packages が必要
streamlit run app.py
```
ブラウザで http://localhost:8501 を開きます。

### 画面の使い方
- サイドバーの「データ」で「サンプル（オフライン）」か「Yahoo Finance（実データ）」を選びます（既定はサンプル）。
- Yahoo Finance を選ぶと「銘柄コード」欄が出ます。例：`7203`（4桁の数字は東証 `.T` を自動補完）、`AAPL`、`^N225`。
- 実データは直近2年分を取得し、「表示期間」で絞り込みます（「全期間」＝取得した2年分）。
- 通信できない・銘柄コードが不正などで取得できないときは、理由を表示してサンプルデータに切り替えます。

## テスト
```bash
pytest -q
```
テストは `tests/fixtures/` のサンプルデータで動き、ネットワーク接続は不要です。

## 構成
```
.streamlit/config.toml     画面テーマ
app.py                     Streamlit 画面
stock_predictor/
  disclaimer.py            注意書き
  data.py                  株価データの読み込み・検証
  charts.py                期間の絞り込み・集計・チャート作成
  fetch.py                 yfinance での取得（失敗時はサンプルにフォールバック）
  indicators/              テクニカル指標（① 移動平均・クロス検出 実装済み）
  sample_data/             オフライン用サンプルデータ（架空銘柄・合成データ）
tests/                     pytest（fixtures/ にテスト用データ）
ROADMAP.md                 開発計画
DEVLOG.md                  開発日誌
```

## 秘密情報
APIキー等は `.env` に書きます（`.gitignore` 済み）。雛形は `.env.example` を参照してください。現時点で必須のキーはありません。
