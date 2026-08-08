"""
scanner.py — Bulk-download daily bars for the S&P 500 universe, run indicators,
             return BUY / SELL results.

Performance: downloads in batches of 100 tickers (one yf.download call per batch)
so ~500 stocks complete in ~2-4 minutes instead of 10+ minutes per-ticker.

Signal logic (same as the chart):
  BUY  — price is currently BELOW the lower envelope band AND Knox bullish divergence
  SELL — price is currently ABOVE the upper envelope band AND Knox bearish divergence
"""

import logging
from typing import Optional

import pandas as pd
import yfinance as yf

from config import ENV_PERIOD, PIVOT_RIGHT
from indicators import envelope, rsi, momentum, knox_divergence
from universe import get_universe

logger = logging.getLogger(__name__)

_MIN_BARS  = ENV_PERIOD + PIVOT_RIGHT + 10   # ≈ 215 bars
_BATCH_SZ  = 100                              # tickers per yf.download call


# ── Single-ticker analysis (called per ticker from a pre-downloaded batch) ────

def _analyse(ticker: str, close: pd.Series) -> Optional[dict]:
    """
    Run Envelope + Knox Divergence on a Close price series.
    Returns a result dict with direction=BUY/SELL, or None if no setup.
    """
    close = close.dropna()
    if len(close) < _MIN_BARS:
        logger.debug(f"{ticker}: only {len(close)} bars, need {_MIN_BARS} — skip")
        return None

    upper, mid, lower = envelope(close)
    rsi_s = rsi(close)
    mom_s = momentum(close)

    curr = float(close.iloc[-1])
    u    = float(upper.iloc[-1])
    m    = float(mid.iloc[-1])
    lo   = float(lower.iloc[-1])
    r    = float(rsi_s.iloc[-1])

    below_lower = curr < lo
    above_upper = curr > u

    div = knox_divergence(close, rsi_s, mom_s)

    direction: Optional[str] = None
    if below_lower and div["bullish"]:
        direction = "BUY"
    elif above_upper and div["bearish"]:
        direction = "SELL"

    if direction is None:
        return None

    return {
        "ticker":      ticker,
        "name":        ticker,          # enriched with company name after scan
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


# ── Batch download + scan ──────────────────────────────────────────────────────

def _scan_batch(tickers: list[str]) -> list[dict]:
    """Download one batch and analyse each ticker."""
    try:
        raw = yf.download(
            tickers,
            period="3y",
            interval="1d",
            auto_adjust=True,
            progress=False,
            threads=True,
        )
    except Exception as exc:
        logger.warning(f"Batch download failed ({tickers[0]}…): {exc}")
        return []

    if raw is None or raw.empty:
        return []

    signals = []
    for ticker in tickers:
        try:
            # yf.download with multiple tickers returns MultiIndex columns
            if isinstance(raw.columns, pd.MultiIndex):
                if ticker not in raw.columns.get_level_values(1):
                    continue
                close = raw["Close"][ticker]
            else:
                # Single ticker returned flat columns
                close = raw["Close"]

            result = _analyse(ticker, close)
            if result:
                signals.append(result)
                logger.info(
                    f"  {ticker}: {result['direction']}  "
                    f"price={result['close']}  lower={result['lower']}  "
                    f"upper={result['upper']}  bull_div={result['bull_div']}  "
                    f"bear_div={result['bear_div']}  age={result['bull_age'] if result['direction']=='BUY' else result['bear_age']}"
                )
        except Exception as exc:
            logger.warning(f"{ticker}: {exc}")

    return signals


# ── Name enrichment ────────────────────────────────────────────────────────────

def _enrich_names(signals: list[dict]) -> None:
    """Fetch company longName for each signal ticker (usually 0-5 per day)."""
    for r in signals:
        try:
            info = yf.Ticker(r["ticker"]).info
            r["name"] = info.get("longName") or info.get("shortName") or r["ticker"]
        except Exception:
            pass   # leave name as ticker symbol


# ── Public API ────────────────────────────────────────────────────────────────

def scan_all() -> list[dict]:
    """
    Scan the full S&P 500 universe.
    Returns list of results that have a BUY or SELL signal.
    """
    universe = get_universe()
    logger.info(f"Scanning {len(universe)} tickers in batches of {_BATCH_SZ}…")

    all_signals: list[dict] = []
    for i in range(0, len(universe), _BATCH_SZ):
        batch = universe[i: i + _BATCH_SZ]
        batch_signals = _scan_batch(batch)
        all_signals.extend(batch_signals)
        logger.info(
            f"  Batch {i // _BATCH_SZ + 1}/{-(-len(universe) // _BATCH_SZ)}: "
            f"{len(batch)} tickers → {len(batch_signals)} signal(s)"
        )

    _enrich_names(all_signals)
    logger.info(f"Scan complete: {len(all_signals)} signal(s) from {len(universe)} tickers")
    return all_signals
