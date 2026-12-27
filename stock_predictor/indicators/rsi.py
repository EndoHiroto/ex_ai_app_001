"""② RSI（相対力指数, Relative Strength Index）。

- 直近 N 日（既定14日）の値上がり幅と値下がり幅の比から、0〜100 で「買われすぎ・売られすぎ」を表す。
- 一般に 70 以上は買われすぎ（反落に注意）、30 以下は売られすぎ（反発の可能性）とされる。
- 平滑化は考案者 Wilder の方法（最初の N 日は単純平均、以降は alpha = 1/N の指数平滑）を使う。

各日の値はその日までのデータのみで計算する（リークなし）。
"""

from __future__ import annotations

import numpy as np
import pandas as pd

OVERBOUGHT = 70.0
OVERSOLD = 30.0

ZONE_OVERBOUGHT = 1
ZONE_OVERSOLD = -1
ZONE_NEUTRAL = 0


def _wilder_average(values: pd.Series, window: int) -> pd.Series:
    """Wilder の平滑化（RMA）。最初の値は window 個の単純平均、以降は
    ``avg = (前日avg * (window-1) + 当日値) / window``。先頭の NaN は飛ばす。
    """
    arr = values.to_numpy(dtype=float)
    out = np.full(arr.shape, np.nan)
    valid = np.flatnonzero(~np.isnan(arr))
    if len(valid) < window:
        return pd.Series(out, index=values.index)
    start = valid[0]
    seed = start + window - 1
    if np.isnan(arr[start : seed + 1]).any():
        raise ValueError("途中に欠損値がある系列には対応していません")
    out[seed] = arr[start : seed + 1].mean()
    for i in range(seed + 1, len(arr)):
        out[i] = (out[i - 1] * (window - 1) + arr[i]) / window
    return pd.Series(out, index=values.index)


def rsi(close: pd.Series, window: int = 14) -> pd.Series:
    """Wilder 方式の RSI。最初の window 日（差分が window 個そろうまで）は NaN。

    値下がりが一度もない区間は 100、値上がりが一度もない区間は 0、
    まったく値動きがない区間は 50 とする。
    """
    if not isinstance(window, int) or window < 2:
        raise ValueError(f"window は2以上の整数で指定してください: {window!r}")
    delta = close.astype(float).diff()
    avg_gain = _wilder_average(delta.clip(lower=0), window)
    avg_loss = _wilder_average(-delta.clip(upper=0), window)

    out = 100 - 100 / (1 + avg_gain / avg_loss)
    out[(avg_loss == 0) & (avg_gain > 0)] = 100.0
    out[(avg_loss == 0) & (avg_gain == 0)] = 50.0
    out[avg_gain.isna() | avg_loss.isna()] = float("nan")
    return out.rename("RSI")


def rsi_zone(values: pd.Series, overbought: float = OVERBOUGHT, oversold: float = OVERSOLD) -> pd.Series:
    """各日の RSI を 1（買われすぎ）/ -1（売られすぎ）/ 0（中立・NaN）に分類する。"""
    if not oversold < overbought:
        raise ValueError("oversold は overbought より小さくしてください")
    out = pd.Series(ZONE_NEUTRAL, index=values.index, dtype="int64")
    out[values >= overbought] = ZONE_OVERBOUGHT
    out[values <= oversold] = ZONE_OVERSOLD
    return out


def add_rsi(prices: pd.DataFrame, window: int = 14) -> pd.DataFrame:
    """OHLCV に ``RSI`` と ``RSI_zone`` 列を追加したコピーを返す。"""
    out = prices.copy()
    out["RSI"] = rsi(out["Close"], window)
    out["RSI_zone"] = rsi_zone(out["RSI"])
    return out


def describe_rsi_status(df: pd.DataFrame, lookback: int = 5) -> str:
    """最新日の RSI の状況を、根拠付きの日本語の文章で返す。

    ``lookback`` 営業日前からの変化で、ゾーンからの脱出（反発・反落の初動）も伝える。
    """
    values = df["RSI"].dropna()
    if values.empty:
        return "RSI を計算するにはデータが不足しています。"

    now = values.iloc[-1]
    if now >= OVERBOUGHT:
        state = f"RSI は {now:.1f} で買われすぎの水準（{OVERBOUGHT:.0f}以上）です。短期的な過熱感があり、高値掴みや反落に注意が必要です"
    elif now <= OVERSOLD:
        state = f"RSI は {now:.1f} で売られすぎの水準（{OVERSOLD:.0f}以下）です。反発の可能性がありますが、下落トレンド中は売られすぎが続くこともあります"
    elif now >= 50:
        state = f"RSI は {now:.1f} で中立圏の上側にあり、買いの勢いがやや優勢です"
    else:
        state = f"RSI は {now:.1f} で中立圏の下側にあり、売りの勢いがやや優勢です"

    sentences = [state + "。"]
    if len(values) > lookback:
        before = values.iloc[-1 - lookback]
        recent = values.iloc[-1 - lookback:]
        if recent.min() <= OVERSOLD < now:
            sentences.append(f"直近{lookback}営業日で売られすぎ圏から上抜けており、反発の初動の可能性があります。")
        elif recent.max() >= OVERBOUGHT > now:
            sentences.append(f"直近{lookback}営業日で買われすぎ圏から下抜けており、反落の初動の可能性があります。")
        diff = now - before
        trend = "上昇" if diff > 0 else "低下" if diff < 0 else "横ばい"
        sentences.append(f"{lookback}営業日前（{before:.1f}）から{abs(diff):.1f}ポイント{trend}しています。")
    return "".join(sentences)
