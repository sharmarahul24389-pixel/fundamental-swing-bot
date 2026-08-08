"""
Fundamental Swing Bot — Standalone

Strategy  : Envelope(200, 14%) + Knox Divergence (RSI 16, Momentum 20)
Universe  : Full S&P 500 (~500 large-cap profitable US stocks)
Signal    : Telegram message

BUY  — price below lower Envelope band AND Knox bullish divergence
SELL — price above upper Envelope band AND Knox bearish divergence

Schedule  : Daily at 8:30 AM ET (Mon–Fri)
            Uses prior session's close — fires before market open so
            the user has the setup before the trading day begins.
"""

import json
import logging
from datetime import date
from pathlib import Path

import pytz
from apscheduler.schedulers.blocking import BlockingScheduler

from config import TIMEZONE
from notifier import send_startup, send_daily_summary, send_signal
from scanner import scan_all
from universe import get_universe

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)
_ET = pytz.timezone(TIMEZONE)

_STATE_FILE = Path(__file__).parent / "swing_state.json"
_last_signal: dict[str, dict] = {}   # {ticker: {direction, date}}


# ── State persistence (avoids duplicate signals on same day) ──────────────────

def _load_state() -> None:
    global _last_signal
    try:
        if _STATE_FILE.exists():
            _last_signal = json.loads(_STATE_FILE.read_text())
    except Exception:
        _last_signal = {}


def _save_state() -> None:
    try:
        _STATE_FILE.write_text(json.dumps(_last_signal))
    except Exception as exc:
        logger.warning(f"Could not save state: {exc}")


def _already_sent(ticker: str, direction: str) -> bool:
    prev = _last_signal.get(ticker, {})
    return prev.get("direction") == direction and prev.get("date") == str(date.today())


# ── Main scan ─────────────────────────────────────────────────────────────────

def run_scan() -> None:
    """Daily scan: check all S&P 500 stocks, send Telegram for any setup triggered."""
    _load_state()
    today_str = str(date.today())

    universe  = get_universe()
    n_stocks  = len(universe)
    logger.info(f"=== Swing scan starting — {n_stocks} stocks ===")
    results = scan_all()

    signals_sent = 0
    for r in results:
        ticker    = r["ticker"]
        direction = r["direction"]

        if _already_sent(ticker, direction):
            logger.info(f"  {ticker} {direction}: already sent today — skipped")
            continue

        send_signal(r)
        _last_signal[ticker] = {"direction": direction, "date": today_str}
        signals_sent += 1

    _save_state()

    send_daily_summary(scanned=n_stocks, signals=signals_sent)
    logger.info(f"=== Scan done: {signals_sent} signal(s) sent ===")


# ── Scheduler ─────────────────────────────────────────────────────────────────

def main() -> None:
    _load_state()
    send_startup(len(get_universe()))

    sched = BlockingScheduler(timezone=TIMEZONE)

    # Daily scan at 8:30 AM ET — uses prior close, signals ready before market opens
    sched.add_job(
        run_scan, "cron",
        day_of_week="mon-fri",
        hour=8, minute=30,
        id="daily_swing_scan",
        misfire_grace_time=300,
    )

    logger.info("Fundamental Swing Bot scheduler running — daily scan at 8:30 AM ET")

    try:
        sched.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped")


if __name__ == "__main__":
    main()
