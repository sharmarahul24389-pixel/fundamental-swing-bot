"""
indicators.py — Envelope(200, 14%) and Knox Divergence(RSI 16, Mom 20)

Envelope:
  - Simple (non-exponential) 200-period SMA
  - Upper band = SMA * 1.14  (14% above)
  - Lower band = SMA * 0.86  (14% below)

Knox Divergence:
  - RSI(16) and Momentum(20) as oscillators
  - Pivot detection: 5 bars left, 5 bars right
  - Bullish divergence: price makes lower low, RSI or Mom makes higher low
  - Bearish divergence: price makes higher high, RSI or Mom makes lower high
  - Only signals if the 2nd (confirming) pivot is within last 10 bars
"""

import numpy as np
import pandas as pd

from config import (
    ENV_PERIOD, ENV_PCT,
    RSI_PERIOD, MOM_PERIOD,
    PIVOT_LEFT, PIVOT_RIGHT,
    DIV_LOOKBACK, DIV_MAX_AGE, DIV_MIN_RSI, DIV_MIN_MOM_PCT,
)


# ── Envelope ──────────────────────────────────────────────────────────────────

def envelope(close: pd.Series) -> tuple[pd.Series, pd.Series, pd.Series]:
    """
    Returns (upper, mid, lower).
    mid   = SMA(200)
    upper = mid * 1.14
    lower = mid * 0.86
    """
    mid   = close.rolling(ENV_PERIOD).mean()
    upper = mid * (1 + ENV_PCT)
    lower = mid * (1 - ENV_PCT)
    return upper, mid, lower


# ── RSI ───────────────────────────────────────────────────────────────────────

def rsi(close: pd.Series, period: int = RSI_PERIOD) -> pd.Series:
    """Wilder RSI using EWM (matches most platforms)."""
    delta = close.diff()
    gain  = delta.clip(lower=0)
    loss  = (-delta).clip(lower=0)
    ag = gain.ewm(com=period - 1, min_periods=period).mean()
    al = loss.ewm(com=period - 1, min_periods=period).mean()
    rs = ag / al.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


# ── Momentum ─────────────────────────────────────────────────────────────────

def momentum(close: pd.Series, period: int = MOM_PERIOD) -> pd.Series:
    """Knox momentum = Close - Close[n periods ago]."""
    return close - close.shift(period)


# ── Pivot detection ───────────────────────────────────────────────────────────

def _pivot_lows(arr: np.ndarray, left: int, right: int) -> list[int]:
    """
    Return iloc positions of confirmed swing lows.
    Position i is a pivot low if:
      - arr[i] is the minimum of arr[i-left .. i+right]
      - arr[i] < arr[i-1]  (one bar before is higher)
      - arr[i] < arr[i+1]  (one bar after is higher)
    """
    n = len(arr)
    lows = []
    for i in range(left, n - right):
        window = arr[i - left: i + right + 1]
        if arr[i] == window.min() and arr[i] < arr[i - 1] and arr[i] < arr[i + 1]:
            lows.append(i)
    return lows


def _pivot_highs(arr: np.ndarray, left: int, right: int) -> list[int]:
    """Return iloc positions of confirmed swing highs."""
    n = len(arr)
    highs = []
    for i in range(left, n - right):
        window = arr[i - left: i + right + 1]
        if arr[i] == window.max() and arr[i] > arr[i - 1] and arr[i] > arr[i + 1]:
            highs.append(i)
    return highs


# ── Knox divergence ───────────────────────────────────────────────────────────

def knox_divergence(
    close: pd.Series,
    rsi_s: pd.Series,
    mom_s: pd.Series,
) -> dict:
    """
    Detect Knox-style divergence between price and RSI(16) + Momentum(20).

    Returns dict:
      bullish      : bool   — bullish divergence within last DIV_MAX_AGE bars
      bearish      : bool   — bearish divergence within last DIV_MAX_AGE bars
      bull_age     : int    — bars since confirming low pivot (999 if not found)
      bear_age     : int    — bars since confirming high pivot (999 if not found)
      bull_detail  : str    — human-readable description
      bear_detail  : str    — human-readable description
    """
    n     = len(close)
    start = max(0, n - DIV_LOOKBACK)
    c  = close.iloc[start:].values.astype(float)
    r  = rsi_s.iloc[start:].values.astype(float)
    mo = mom_s.iloc[start:].values.astype(float)
    last = len(c) - 1

    # ── Bullish: lower price low + RSI higher low (RSI required; Mom shown if also present) ──
    pl = _pivot_lows(c, PIVOT_LEFT, PIVOT_RIGHT)
    bull_result = {
        "bullish": False, "bull_age": 999,
        "bull_detail": "No bullish divergence found",
    }
    if len(pl) >= 2:
        i1, i2 = pl[-2], pl[-1]        # i1 = older pivot, i2 = more recent
        price_lower = c[i2] < c[i1]
        rsi_higher  = r[i2]  > r[i1] + DIV_MIN_RSI   # RSI divergence required
        mom_min     = DIV_MIN_MOM_PCT / 100 * abs(c[i2])
        mom_higher  = mo[i2] > mo[i1] + mom_min       # shown in detail only
        if price_lower and rsi_higher:
            age = last - i2
            oscillator = [f"RSI {r[i2]:.1f} > {r[i1]:.1f}"]
            if mom_higher:
                oscillator.append(f"Mom {mo[i2]:.2f} > {mo[i1]:.2f}")
            detail = (
                f"Price: {c[i1]:.2f} -> {c[i2]:.2f} (lower low) | "
                + " | ".join(oscillator)
            )
            bull_result = {
                "bullish":     age <= DIV_MAX_AGE,
                "bull_age":    age,
                "bull_detail": detail,
            }

    # ── Bearish: higher price high + RSI lower high (RSI required; Mom shown if also present) ──
    ph = _pivot_highs(c, PIVOT_LEFT, PIVOT_RIGHT)
    bear_result = {
        "bearish": False, "bear_age": 999,
        "bear_detail": "No bearish divergence found",
    }
    if len(ph) >= 2:
        i1, i2 = ph[-2], ph[-1]
        price_higher = c[i2] > c[i1]
        rsi_lower    = r[i2]  < r[i1] - DIV_MIN_RSI   # RSI divergence required
        mom_min      = DIV_MIN_MOM_PCT / 100 * abs(c[i2])
        mom_lower    = mo[i2] < mo[i1] - mom_min       # shown in detail only
        if price_higher and rsi_lower:
            age = last - i2
            oscillator = [f"RSI {r[i2]:.1f} < {r[i1]:.1f}"]
            if mom_lower:
                oscillator.append(f"Mom {mo[i2]:.2f} < {mo[i1]:.2f}")
            detail = (
                f"Price: {c[i1]:.2f} -> {c[i2]:.2f} (higher high) | "
                + " | ".join(oscillator)
            )
            bear_result = {
                "bearish":     age <= DIV_MAX_AGE,
                "bear_age":    age,
                "bear_detail": detail,
            }

    return {**bull_result, **bear_result}
