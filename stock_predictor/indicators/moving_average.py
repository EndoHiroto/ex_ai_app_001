"""① 移動平均（SMA / EMA）とゴールデンクロス・デッドクロスの検出。

- SMA（単純移動平均）: 直近 N 日の終値の平均。
- EMA（指数移動平均）: 直近の値ほど重みを大きくした平均。SMA より早く反応する。
- ゴールデンクロス: 短期線が長期線を下から上へ抜けること（上昇トレンド入りのサイン）。
- デッドクロス: 短期線が長期線を上から下へ抜けること（下降トレンド入りのサイン）。

いずれも各日の値はその日までのデータのみで計算する（リークなし）。
"""

from __future__ import annotations

from typing import Literal

import pandas as pd

MAKind = Literal["sma", "ema"]

CROSS_GOLDEN = 1
CROSS_DEAD = -1
CROSS_NONE = 0


def _check_window(window: int) -> None:
    if not isinstance(window, int) or window < 1:
        raise ValueError(f"window は1以上の整数で指定してください: {window!r}")


def sma(series: pd.Series, window: int) -> pd.Series:
    """単純移動平均。データが window 日分そろうまでは NaN。"""
    _check_window(window)
    return series.rolling(window=window, min_periods=window).mean()


def ema(series: pd.Series, window: int) -> pd.Series:
    """指数移動平均（span=window, adjust=False）。最初の window-1 日は NaN。"""
    _check_window(window)
    out = series.ewm(span=window, adjust=False).mean()
    out.iloc[: window - 1] = float("nan")
    return out


def _ma(series: pd.Series, window: int, kind: MAKind) -> pd.Series:
    if kind == "sma":
        return sma(series, window)
    if kind == "ema":
        return ema(series, window)
    raise ValueError(f"kind は 'sma' か 'ema' を指定してください: {kind!r}")


def detect_crosses(short: pd.Series, long: pd.Series) -> pd.Series:
    """短期線と長期線のクロスを検出する。

    戻り値は各日について 1（ゴールデンクロス）/ -1（デッドクロス）/ 0（なし）。
    前日と当日の大小関係だけで判定するため、当日までのデータで確定する。
    どちらかが NaN の日はクロスなしとする。
    """
    diff = short - long
    prev = diff.shift(1)
    valid = diff.notna() & prev.notna()
    golden = valid & (prev <= 0) & (diff > 0)
    dead = valid & (prev >= 0) & (diff < 0)
    out = pd.Series(CROSS_NONE, index=short.index, dtype="int64")
    out[golden] = CROSS_GOLDEN
    out[dead] = CROSS_DEAD
    return out


def add_moving_averages(
    prices: pd.DataFrame,
    short_window: int = 25,
    long_window: int = 75,
    kind: MAKind = "sma",
) -> pd.DataFrame:
    """OHLCV に短期・長期の移動平均とクロス列を追加したコピーを返す。

    追加する列: ``MA_short``, ``MA_long``, ``MA_cross``（1/-1/0）。
    既定値の 25日・75日は日本株でよく使われる組み合わせ。
    """
    if short_window >= long_window:
        raise ValueError("short_window は long_window より小さくしてください")
    out = prices.copy()
    close = out["Close"]
    out["MA_short"] = _ma(close, short_window, kind)
    out["MA_long"] = _ma(close, long_window, kind)
    out["MA_cross"] = detect_crosses(out["MA_short"], out["MA_long"])
    return out


def cross_events(df: pd.DataFrame) -> pd.DataFrame:
    """``add_moving_averages`` の結果からクロスが起きた日だけを抜き出す。"""
    hits = df[df["MA_cross"] != CROSS_NONE]
    return pd.DataFrame(
        {
            "種類": hits["MA_cross"].map(
                {CROSS_GOLDEN: "ゴールデンクロス", CROSS_DEAD: "デッドクロス"}
            ),
            "終値": hits["Close"],
            "短期線": hits["MA_short"],
            "長期線": hits["MA_long"],
        },
        index=hits.index,
    )


def describe_ma_status(df: pd.DataFrame) -> str:
    """最新日の移動平均の状況を、根拠付きの日本語の文章で返す。"""
    last = df.iloc[-1]
    if pd.isna(last["MA_short"]) or pd.isna(last["MA_long"]):
        return "移動平均を計算するにはデータが不足しています。"

    close, s, lg = last["Close"], last["MA_short"], last["MA_long"]
    if s > lg:
        order = "短期線が長期線の上にあり、中期的には上昇基調です"
    elif s < lg:
        order = "短期線が長期線の下にあり、中期的には下降基調です"
    else:
        order = "短期線と長期線が重なっており、方向感がはっきりしません"

    if close > s and close > lg:
        pos = "終値は両方の移動平均を上回っています"
    elif close < s and close < lg:
        pos = "終値は両方の移動平均を下回っています"
    else:
        pos = "終値は2本の移動平均の間にあります"

    sentences = [f"{order}（短期 {s:,.2f} / 長期 {lg:,.2f}）。{pos}（終値 {close:,.2f}）。"]

    events = df.index[df["MA_cross"] != CROSS_NONE]
    if len(events):
        last_date = events[-1]
        kind = df.at[last_date, "MA_cross"]
        name = "ゴールデンクロス" if kind == CROSS_GOLDEN else "デッドクロス"
        days_ago = len(df.loc[last_date:]) - 1
        when = "本日" if days_ago == 0 else f"{days_ago}営業日前"
        sentences.append(
            f"直近のクロスは {last_date:%Y-%m-%d}（{when}）の{name}です。"
        )
    else:
        sentences.append("表示期間内にクロスは発生していません。")
    return "".join(sentences)
