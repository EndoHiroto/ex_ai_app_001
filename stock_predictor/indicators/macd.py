"""③ MACD（移動平均収束拡散法）。

- MACD線: 短期EMA（既定12日）− 長期EMA（既定26日）。0より上なら短期の勢いが強い（上昇基調）。
- シグナル線: MACD線のEMA（既定9日）。
- ヒストグラム: MACD線 − シグナル線。0をまたぐ日が売買シグナル。
  - MACD線がシグナル線を下から上へ抜ける → 買いシグナル（MACDゴールデンクロス）
  - MACD線がシグナル線を上から下へ抜ける → 売りシグナル（MACDデッドクロス）
- ヒストグラムが縮小しているときは、勢いが弱まっている（転換が近い）可能性がある。

各日の値はその日までのデータだけで計算する（リークなし）。
"""

from __future__ import annotations

import pandas as pd

from .moving_average import CROSS_DEAD, CROSS_GOLDEN, CROSS_NONE, detect_crosses, ema


def macd(
    close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9
) -> pd.DataFrame:
    """MACD線・シグナル線・ヒストグラムを返す。

    戻り値の列: ``MACD``, ``MACD_signal``, ``MACD_hist``。
    MACD線は slow 日分、シグナル線は slow + signal - 1 日分のデータがそろうまで NaN。
    """
    for name, v in (("fast", fast), ("slow", slow), ("signal", signal)):
        if not isinstance(v, int) or v < 1:
            raise ValueError(f"{name} は1以上の整数で指定してください: {v!r}")
    if fast >= slow:
        raise ValueError("fast は slow より小さくしてください")

    line = ema(close, fast) - ema(close, slow)
    valid = line.dropna()
    sig = pd.Series(float("nan"), index=close.index)
    if len(valid) >= signal:
        s = valid.ewm(span=signal, adjust=False).mean()
        s.iloc[: signal - 1] = float("nan")
        sig.loc[s.index] = s
    return pd.DataFrame(
        {"MACD": line, "MACD_signal": sig, "MACD_hist": line - sig},
        index=close.index,
    )


def add_macd(
    prices: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9
) -> pd.DataFrame:
    """OHLCV に MACD の列と ``MACD_cross``（1=買い / -1=売り / 0=なし）を追加したコピーを返す。"""
    out = prices.copy()
    m = macd(out["Close"], fast, slow, signal)
    out[m.columns] = m
    out["MACD_cross"] = detect_crosses(out["MACD"], out["MACD_signal"])
    return out


def describe_macd_status(df: pd.DataFrame, lookback: int = 3) -> str:
    """最新日の MACD の状況を、根拠付きの日本語の文章で返す。

    ``lookback`` 日分のヒストグラムで勢いが強まっているか弱まっているかを判定する。
    """
    last = df.iloc[-1]
    if pd.isna(last["MACD"]) or pd.isna(last["MACD_signal"]):
        return "MACD を計算するにはデータが不足しています。"

    line, sig, hist = last["MACD"], last["MACD_signal"], last["MACD_hist"]
    base = "0より上で、上昇の勢いが優勢です" if line > 0 else (
        "0より下で、下降の勢いが優勢です" if line < 0 else "ちょうど0で、方向感がありません"
    )
    if hist > 0:
        rel = "MACD線がシグナル線を上回っており、買い方向です"
    elif hist < 0:
        rel = "MACD線がシグナル線を下回っており、売り方向です"
    else:
        rel = "MACD線とシグナル線が重なっています"
    sentences = [
        f"MACD線は{base}（MACD {line:,.2f} / シグナル {sig:,.2f}）。{rel}（ヒストグラム {hist:,.2f}）。"
    ]

    recent = df["MACD_hist"].dropna().iloc[-lookback:]
    if len(recent) == lookback and hist != 0:
        mags = recent.abs()
        side = "買い" if hist > 0 else "売り"
        same_sign = (recent > 0).all() or (recent < 0).all()
        if same_sign and mags.is_monotonic_increasing and mags.iloc[-1] > mags.iloc[0]:
            sentences.append(f"ヒストグラムは直近{lookback}日で拡大しており、{side}方向の勢いが強まっています。")
        elif same_sign and mags.is_monotonic_decreasing and mags.iloc[-1] < mags.iloc[0]:
            sentences.append(
                f"ヒストグラムは直近{lookback}日で縮小しており、{side}方向の勢いが弱まっています（転換に注意）。"
            )

    events = df.index[df["MACD_cross"] != CROSS_NONE]
    if len(events):
        d = events[-1]
        name = "買いシグナル（MACD線がシグナル線を上抜け）" if df.at[d, "MACD_cross"] == CROSS_GOLDEN else (
            "売りシグナル（MACD線がシグナル線を下抜け）"
        )
        days_ago = len(df.loc[d:]) - 1
        when = "本日" if days_ago == 0 else f"{days_ago}営業日前"
        sentences.append(f"直近のクロスは {d:%Y-%m-%d}（{when}）の{name}です。")
    else:
        sentences.append("表示期間内に MACD のクロスは発生していません。")
    return "".join(sentences)


__all__ = ["CROSS_DEAD", "CROSS_GOLDEN", "CROSS_NONE", "add_macd", "describe_macd_status", "macd"]
