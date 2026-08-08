"""
scanner.py — Download daily bars, run indicators, generate BUY/SELL/WAIT result.
"""

import logging
from typing import Optional

import pandas as pd
import yfinance as yf

from config import ENV_PERIOD, PIVOT_RIGHT
from indicators import envelope, rsi, momentum, knox_divergence
from watchlist import WATCHLIST

logger = logging.getLogger(__name__)

# Minimum bars needed: ENV_PERIOD bars for SMA + PIVOT_RIGHT for last pivot
_MIN_BARS = ENV_PERIOD + PIVOT_RIGHT + 10


def _flatten(df: pd.DataFrame) -> pd.DataFrame:
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df


def scan_ticker(ticker: str) -> Optional[dict]:
    """
    Analyse one ticker.
    Returns a result dict (direction = BUY / SELL / None if no setup).
    """
    try:
        df = yf.download(ticker, period="3y", interval="1d",
                         auto_adjust=True, progress=False)
        if df is None or df.empty:
            return None
        df    = _flatten(df)
        close = df["Close"].squeeze().dropna()
        if len(close) < _MIN_BARS:
            logger.warning(f"{ticker}: only {len(close)} bars, need {_MIN_BARS}")
            return None

        # ── Indicators ────────────────────────────────────────────────────────
        upper, mid, lower = envelope(close)
        rsi_s = rsi(close)
        mom_s = momentum(close)

        # ── Current values ────────────────────────────────────────────────────
        curr = float(close.iloc[-1])
        u    = float(upper.iloc[-1])
        m    = float(mid.iloc[-1])
        lo   = float(lower.iloc[-1])
        r    = float(rsi_s.iloc[-1])

        below_lower = curr < lo
        above_upper = curr > u

        # ── Knox divergence ───────────────────────────────────────────────────
        div = knox_divergence(close, rsi_s, mom_s)

        # ── Signal logic ──────────────────────────────────────────────────────
        direction: Optional[str] = None
        if below_lower and div["bullish"]:
            direction = "BUY"
        elif above_upper and div["bearish"]:
            direction = "SELL"

        return {
            "ticker":      ticker,
            "name":        WATCHLIST[ticker]["name"],
            "close":       round(curr, 2),
            "upper":       round(u, 2),
            "mid":         round(m, 2),
            "lower":       round(lo, 2),
            "rsi":         round(r, 1),
            "below_lower": below_lower,
            "above_upper": above_upper,
            "bull_div":    div["bullish"],
            "bear_div":    div["bearish"],
            "bull_age":    div["bull_age"],
            "bear_age":    div["bear_age"],
            "bull_detail": div["bull_detail"],
            "bear_detail": div["bear_detail"],
            "direction":   direction,
        }

    except Exception as exc:
        logger.warning(f"scan_ticker {ticker}: {exc}")
        return None


def scan_all() -> list[dict]:
    """Scan entire watchlist. Returns list of results with a direction."""
    signals = []
    for ticker in WATCHLIST:
        result = scan_ticker(ticker)
        if result and result["direction"]:
            signals.append(result)
            logger.info(f"  {ticker}: {result['direction']}  "
                        f"RSI={result['rsi']}  below={result['below_lower']}  "
                        f"above={result['above_upper']}  "
                        f"bull_div={result['bull_div']}  bear_div={result['bear_div']}")
        else:
            logger.debug(f"  {ticker}: no setup")
    return signals
