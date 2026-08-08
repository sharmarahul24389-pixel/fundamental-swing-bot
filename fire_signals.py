#!/usr/bin/env python3
"""
fire_signals.py — Run a live scan RIGHT NOW and send the top 3 signals to Telegram.

Usage:
  cd fundamental_swing_bot
  python fire_signals.py
"""

import os, sys
sys.path.insert(0, os.path.dirname(__file__))

import logging
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("fire_signals")

from scanner import scan_all
from notifier import send_signal, _send


def main():
    logger.info("=== Live scan starting (SMA slope filter ON) ===")

    results = scan_all()

    if not results:
        logger.info("No signals found today.")
        _send("📊 Swing scan complete — no setups right now (all within bands or no Knox divergence)")
        return

    # Sort by signal strength score (highest first)
    results.sort(key=lambda r: r["score"], reverse=True)

    logger.info(f"Found {len(results)} signal(s) total. Sending top 3.")

    top3 = results[:3]
    for i, r in enumerate(top3, 1):
        logger.info(
            f"  #{i}  {r['ticker']}  {r['direction']}  "
            f"score={r['score']}  price={r['close']}  "
            f"sma_slope={r['sma_slope_pct']:+.2f}%  "
            f"age={r['bull_age'] if r['direction']=='BUY' else r['bear_age']}"
        )
        send_signal(r)

    if len(results) > 3:
        others = ", ".join(r["ticker"] for r in results[3:])
        _send(f"📋 {len(results) - 3} more setup(s) below top-3 threshold: {others}")

    logger.info("=== Done ===")


if __name__ == "__main__":
    main()
