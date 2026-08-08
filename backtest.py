#!/usr/bin/env python3
"""
backtest.py — 5-year walkforward backtest of Envelope(200,14%) + Knox Divergence
              on the top 50 US large-cap stocks.

Strategy (LONG-ONLY mean-reversion):
  BUY signal  — close < lower band  AND Knox bullish div  -> ENTER LONG
  SELL signal — close > upper band  AND Knox bearish div  -> EXIT LONG (profit booking)

  SELL signals are profit-booking exits for open longs — NOT short entries.
  A SELL signal with no open long is ignored.

Exit waterfall:
  1. SELL signal fires    -> exit at next bar open  (profit booking)
  2. Intraday stop hit    -> exit at entry * (1 - STOP_PCT)
  3. 90-day max hold      -> exit at next bar open  (time-based cut)

Usage:
  cd fundamental_swing_bot && python backtest.py
"""

import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))

from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import yfinance as yf

from config import (
    ENV_PERIOD, ENV_PCT,
    RSI_PERIOD, MOM_PERIOD,
    PIVOT_LEFT, PIVOT_RIGHT,
    DIV_LOOKBACK, DIV_MAX_AGE,
)
from indicators import envelope, rsi, momentum, _pivot_lows, _pivot_highs

# ── Universe ──────────────────────────────────────────────────────────────────

TOP_50 = [
    "AAPL","MSFT","NVDA","AMZN","GOOGL","META","TSLA","AVGO","JPM","LLY",
    "V","UNH","XOM","MA","JNJ","PG","HD","COST","ABBV","MRK",
    "WMT","NFLX","ORCL","KO","BAC","CRM","AMD","PEP","CVX","ACN",
    "TMO","MCD","CSCO","ABT","WFC","LIN","ISRG","IBM","GS","GE",
    "QCOM","DHR","INTU","PM","TXN","VZ","AMGN","CAT","UNP","BRK-B",
]

# ── Backtest config ───────────────────────────────────────────────────────────

STOP_PCT   = 0.07     # 7% stop loss from entry price
MAX_HOLD   = 90       # max hold in trading days (3 months)
POS_SIZE   = 10_000   # notional $ per trade
START_YEAR = 5        # years to backtest


# ── Signal detection (no-lookahead) ──────────────────────────────────────────

def _knox_at(t, c, r, mo, all_pl, all_ph):
    """Knox signals visible at end of bar t (pivots confirmed only after PIVOT_RIGHT bars)."""
    cutoff   = t - PIVOT_RIGHT
    lb_start = max(0, t - DIV_LOOKBACK)

    vis_pl = [p for p in all_pl if lb_start <= p <= cutoff]
    vis_ph = [p for p in all_ph if lb_start <= p <= cutoff]

    bull = False
    if len(vis_pl) >= 2:
        i1, i2 = vis_pl[-2], vis_pl[-1]
        if c[i2] < c[i1] and (r[i2] > r[i1] or mo[i2] > mo[i1]):
            bull = (t - i2) <= DIV_MAX_AGE

    bear = False
    if len(vis_ph) >= 2:
        i1, i2 = vis_ph[-2], vis_ph[-1]
        if c[i2] > c[i1] and (r[i2] < r[i1] or mo[i2] < mo[i1]):
            bear = (t - i2) <= DIV_MAX_AGE

    return bull, bear


# ── Per-ticker backtest ────────────────────────────────────────────────────────

def backtest_ticker(ticker, df):
    df = df.dropna(subset=["Close", "Open", "High", "Low"])
    n  = len(df)
    if n < ENV_PERIOD + PIVOT_LEFT + PIVOT_RIGHT + MOM_PERIOD + 20:
        return []

    c   = df["Close"].values.astype(float)
    op  = df["Open"].values.astype(float)
    hi  = df["High"].values.astype(float)
    lo  = df["Low"].values.astype(float)
    dates = df.index

    env_u, env_m, env_lo = envelope(df["Close"])
    rsi_arr = rsi(df["Close"]).values.astype(float)
    mom_arr = momentum(df["Close"]).values.astype(float)
    u    = env_u.values.astype(float)
    m    = env_m.values.astype(float)
    l_b  = env_lo.values.astype(float)

    all_pl = _pivot_lows(c,  PIVOT_LEFT, PIVOT_RIGHT)
    all_ph = _pivot_highs(c, PIVOT_LEFT, PIVOT_RIGHT)

    trades   = []
    in_long  = False
    entry_px = 0.0
    entry_bar = 0
    warmup = ENV_PERIOD + PIVOT_LEFT + PIVOT_RIGHT + MOM_PERIOD + 5

    for t in range(warmup, n - 1):
        if np.isnan(u[t]) or np.isnan(l_b[t]) or np.isnan(m[t]):
            continue

        bull, bear = _knox_at(t, c, rsi_arr, mom_arr, all_pl, all_ph)

        if not in_long:
            # ── Entry: BUY signal ──────────────────────────────────────────
            if c[t] < l_b[t] and bull:
                entry_px  = op[t + 1]
                entry_bar = t + 1
                in_long   = True
        else:
            hold = t - entry_bar
            exit_px     = None
            exit_reason = None

            stop_px = entry_px * (1 - STOP_PCT)

            # Priority 1: stop loss (intraday)
            if lo[t] <= stop_px:
                exit_px     = stop_px
                exit_reason = "stop"

            # Priority 2: SELL signal (profit booking) — price overbought + bear div
            elif c[t] > u[t] and bear:
                exit_px     = op[t + 1] if t + 1 < n else c[t]
                exit_reason = "sell_signal"

            # Priority 3: max hold
            elif hold >= MAX_HOLD:
                exit_px     = op[t + 1] if t + 1 < n else c[t]
                exit_reason = "max_hold"

            if exit_px is not None:
                pnl_pct    = (exit_px - entry_px) / entry_px * 100
                pnl_dollar = pnl_pct / 100 * POS_SIZE
                trades.append({
                    "ticker":       ticker,
                    "entry_date":   str(dates[entry_bar].date()),
                    "exit_date":    str(dates[t].date()),
                    "entry_price":  round(entry_px, 2),
                    "exit_price":   round(exit_px, 2),
                    "hold_days":    hold,
                    "pnl_pct":     round(pnl_pct, 2),
                    "pnl_dollar":  round(pnl_dollar, 2),
                    "exit_reason":  exit_reason,
                })
                in_long = False

    return trades


# ── Statistics ────────────────────────────────────────────────────────────────

def stats(trades):
    if not trades:
        return {}
    df   = pd.DataFrame(trades)
    wins = df[df["pnl_dollar"] > 0]
    loss = df[df["pnl_dollar"] <= 0]
    gw   = wins["pnl_dollar"].sum()
    gl   = abs(loss["pnl_dollar"].sum())
    return {
        "n_trades":    len(df),
        "n_wins":      len(wins),
        "n_losses":    len(loss),
        "win_rate":    round(len(wins) / len(df) * 100, 1),
        "avg_win_pct": round(wins["pnl_pct"].mean(), 2) if len(wins) else 0,
        "avg_loss_pct":round(loss["pnl_pct"].mean(), 2) if len(loss) else 0,
        "avg_hold":    round(df["hold_days"].mean(), 1),
        "total_pnl":   round(df["pnl_dollar"].sum(), 2),
        "profit_factor": round(gw / gl, 2) if gl > 0 else 999,
    }


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print(f"\n{'='*62}")
    print(f"  Backtest: Envelope(200,14%) + Knox Divergence  [LONG-ONLY]")
    print(f"  Entry : BUY signal (price < lower band + Knox bull div)")
    print(f"  Exit  : SELL signal (price > upper band + Knox bear div)")
    print(f"          OR -7% stop  |  90-day max hold")
    print(f"  Size  : ${POS_SIZE:,}/trade | 50 stocks | 5 years")
    print(f"{'='*62}\n")

    end   = datetime.today()
    start = end - timedelta(days=365 * (START_YEAR + 1))

    print(f"Downloading data ({start.date()} to {end.date()}) ...")
    raw = yf.download(
        TOP_50,
        start=start.strftime("%Y-%m-%d"),
        end=end.strftime("%Y-%m-%d"),
        interval="1d",
        auto_adjust=True,
        progress=True,
        threads=True,
    )
    print("Done.\n")

    cutoff     = end - timedelta(days=365 * START_YEAR)
    all_trades = []
    per_ticker = {}

    for ticker in TOP_50:
        try:
            if isinstance(raw.columns, pd.MultiIndex):
                df_t = raw.xs(ticker, axis=1, level=1).dropna(how="all")
            else:
                df_t = raw.copy()

            trades = backtest_ticker(ticker, df_t)
            trades = [tr for tr in trades
                      if pd.Timestamp(tr["entry_date"]) >= pd.Timestamp(cutoff)]

            per_ticker[ticker] = trades
            all_trades.extend(trades)

            if trades:
                s = stats(trades)
                print(f"  {ticker:8s}  {s['n_trades']:2d} trades  "
                      f"WR {s['win_rate']:5.1f}%  "
                      f"PF {s['profit_factor']:5.2f}  "
                      f"PnL ${s['total_pnl']:>8,.0f}")
            else:
                print(f"  {ticker:8s}  0 trades")

        except Exception as exc:
            print(f"  {ticker:8s}  ERROR: {exc}")

    print(f"\n{'='*62}")
    print("  OVERALL RESULTS")
    print(f"{'='*62}")

    if all_trades:
        s = stats(all_trades)
        print(f"  Total trades    : {s['n_trades']}")
        print(f"  Win rate        : {s['win_rate']}%")
        print(f"  Avg win         : +{s['avg_win_pct']}%")
        print(f"  Avg loss        : {s['avg_loss_pct']}%")
        print(f"  Profit factor   : {s['profit_factor']}")
        print(f"  Avg hold        : {s['avg_hold']} days")
        print(f"  Total PnL       : ${s['total_pnl']:,.0f}  "
              f"({s['n_trades']} trades x ${POS_SIZE:,})")

        df_all = pd.DataFrame(all_trades)
        print(f"\n  Exit breakdown:")
        for reason, grp in df_all.groupby("exit_reason"):
            wr = (grp["pnl_dollar"] > 0).mean() * 100
            print(f"    {reason:15s}  {len(grp):2d} trades  "
                  f"WR {wr:.0f}%  Avg PnL ${grp['pnl_dollar'].mean():,.0f}")

        out_csv  = os.path.join(os.path.dirname(__file__), "backtest_results.csv")
        out_json = os.path.join(os.path.dirname(__file__), "backtest_results.json")
        df_all.to_csv(out_csv, index=False)
        with open(out_json, "w") as f:
            json.dump({
                "overall": s,
                "per_ticker": {t: stats(trs) for t, trs in per_ticker.items() if trs},
                "trades": all_trades,
            }, f, indent=2)
        print(f"\n  Saved -> {out_csv}")

    print(f"\n{'='*62}\n")


if __name__ == "__main__":
    main()
