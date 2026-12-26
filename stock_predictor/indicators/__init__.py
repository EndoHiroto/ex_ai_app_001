"""テクニカル指標。

どの関数も、ある日の値はその日までのデータだけから計算する（未来のデータを使わない）。
"""

from .moving_average import (
    CROSS_DEAD,
    CROSS_GOLDEN,
    CROSS_NONE,
    add_moving_averages,
    cross_events,
    describe_ma_status,
    detect_crosses,
    ema,
    sma,
)

__all__ = [
    "CROSS_DEAD",
    "CROSS_GOLDEN",
    "CROSS_NONE",
    "add_moving_averages",
    "cross_events",
    "describe_ma_status",
    "detect_crosses",
    "ema",
    "sma",
]
