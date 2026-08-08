"""
notifier.py — Format and send Telegram swing trade signals.
"""

import logging
import requests

from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

logger = logging.getLogger(__name__)
_BASE = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"


def _send(text: str) -> None:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        logger.warning("Telegram not configured — message not sent")
        return
    try:
        resp = requests.post(
            f"{_BASE}/sendMessage",
            json={"chat_id": TELEGRAM_CHAT_ID, "text": text},
            timeout=10,
        )
        if not resp.ok:
            logger.warning(f"Telegram error {resp.status_code}: {resp.text[:100]}")
    except Exception as exc:
        logger.warning(f"Telegram send failed: {exc}")


def format_signal(r: dict) -> str:
    """Format a scan result into a clean Telegram message."""
    direction = r["direction"]
    is_buy    = direction == "BUY"
    emoji     = "🟢" if is_buy else "🔴"

    # Position relative to band
    band_val    = r["lower"] if is_buy else r["upper"]
    pct_extreme = abs(r["close"] - band_val) / r["close"] * 100
    div_age     = r["bull_age"] if is_buy else r["bear_age"]
    div_detail  = r["bull_detail"] if is_buy else r["bear_detail"]
    div_label   = "Bullish" if is_buy else "Bearish"

    zone_line = (
        f"${r['close']} is {pct_extreme:.1f}% BELOW lower band — oversold extreme"
        if is_buy else
        f"${r['close']} is {pct_extreme:.1f}% ABOVE upper band — overbought extreme"
    )
    action = (
        "Setup: Mean reversion BUY — price expected to move back toward SMA(200)"
        if is_buy else
        "Setup: Mean reversion SELL — price expected to fall back toward SMA(200)"
    )

    return (
        f"{emoji} SWING {direction}: {r['ticker']} — {r['name']}\n"
        f"________________________\n"
        f"\n"
        f"Price      : ${r['close']}\n"
        f"Upper band : ${r['upper']}  (+14%)\n"
        f"SMA(200)   : ${r['mid']}\n"
        f"Lower band : ${r['lower']}  (-14%)\n"
        f"\n"
        f"RSI(16)    : {r['rsi']}\n"
        f"Knox       : {div_label} divergence  ({div_age} bars ago)\n"
        f"Detail     : {div_detail}\n"
        f"\n"
        f"{zone_line}\n"
        f"{action}\n"
        f"________________________\n"
        f"Strategy : Envelope(200,14%) + Knox Div(RSI 16, Mom 20)\n"
        f"Timeframe: Daily chart | Swing trade"
    )


def send_signal(r: dict) -> None:
    msg = format_signal(r)
    _send(msg)
    logger.info(f"Signal sent: {r['ticker']} {r['direction']}")


def send_startup(watchlist_size: int) -> None:
    _send(
        f"📊 Fundamental Swing Bot started\n"
        f"Watchlist: {watchlist_size} stocks\n"
        f"Strategy: Envelope(200,14%) + Knox Divergence\n"
        f"Scan: Daily at 8:30 AM ET"
    )


def send_daily_summary(scanned: int, signals: int) -> None:
    if signals == 0:
        _send(
            f"📊 Swing scan complete — no setups today\n"
            f"Scanned: {scanned} stocks\n"
            f"All prices within Envelope bands or no Knox divergence"
        )
    else:
        _send(f"📊 Swing scan complete — {signals} signal(s) sent above")
