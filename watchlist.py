"""
Fundamental watchlist — 21 large-cap US stocks.

Selection criteria:
  - Profitable with net income > $20M/year
  - Revenue CAGR > 12% over 5 years
  - Net Income CAGR > 15% over 5 years
  - ROCE > 20%
  - Net Debt / EBITDA < 2.0

15 passed all criteria; 6 added by user (V, MA, AAPL, AVGO, AMD, CRM).
"""

# ticker -> (company name, sector, reason if user-added)
WATCHLIST: dict[str, dict] = {
    # ── Passed all 5 fundamental criteria ─────────────────────────────────────
    "CRDO": {"name": "Credo Technology",    "sector": "Technology",           "ni_cagr": 805.0, "rev_cagr": 93.5,  "roce": 21.2},
    "APP":  {"name": "AppLovin",            "sector": "Comm. Services",       "ni_cagr": 206.4, "rev_cagr": 24.8,  "roce": 70.2},
    "NVDA": {"name": "NVIDIA",              "sector": "Technology",           "ni_cagr": 201.8, "rev_cagr": 100.0, "roce": 81.1},
    "TTD":  {"name": "The Trade Desk",      "sector": "Comm. Services",       "ni_cagr": 102.5, "rev_cagr": 22.4,  "roce": 20.4},
    "MELI": {"name": "MercadoLibre",        "sector": "Consumer Cyclical",    "ni_cagr": 60.6,  "rev_cagr": 38.9,  "roce": 21.4},
    "LLY":  {"name": "Eli Lilly",           "sector": "Healthcare",           "ni_cagr": 49.0,  "rev_cagr": 31.7,  "roce": 38.4},
    "META": {"name": "Meta Platforms",      "sector": "Comm. Services",       "ni_cagr": 37.6,  "rev_cagr": 19.9,  "roce": 26.9},
    "ANET": {"name": "Arista Networks",     "sector": "Technology",           "ni_cagr": 37.4,  "rev_cagr": 27.1,  "roce": 27.4},
    "DXCM": {"name": "DexCom",             "sector": "Healthcare",           "ni_cagr": 34.8,  "rev_cagr": 17.0,  "roce": 26.4},
    "NFLX": {"name": "Netflix",             "sector": "Comm. Services",       "ni_cagr": 34.7,  "rev_cagr": 12.6,  "roce": 30.3},
    "GOOGL":{"name": "Alphabet (Google)",   "sector": "Comm. Services",       "ni_cagr": 30.1,  "rev_cagr": 12.5,  "roce": 32.4},
    "FTNT": {"name": "Fortinet",            "sector": "Technology",           "ni_cagr": 29.3,  "rev_cagr": 15.5,  "roce": 43.0},
    "MSFT": {"name": "Microsoft",           "sector": "Technology",           "ni_cagr": 22.7,  "rev_cagr": 16.1,  "roce": 28.7},
    "BKNG": {"name": "Booking Holdings",    "sector": "Consumer Cyclical",    "ni_cagr": 20.9,  "rev_cagr": 16.3,  "roce": 67.2},
    "ASML": {"name": "ASML Holding",        "sector": "Technology",           "ni_cagr": 19.5,  "rev_cagr": 15.6,  "roce": 43.8},
    # ── Added by user ──────────────────────────────────────────────────────────
    "V":    {"name": "Visa",                "sector": "Payments",             "ni_cagr": None,  "rev_cagr": None,  "roce": None},
    "MA":   {"name": "Mastercard",          "sector": "Payments",             "ni_cagr": None,  "rev_cagr": None,  "roce": None},
    "AAPL": {"name": "Apple",              "sector": "Technology",           "ni_cagr": None,  "rev_cagr": None,  "roce": None},
    "AVGO": {"name": "Broadcom",           "sector": "Technology",           "ni_cagr": None,  "rev_cagr": None,  "roce": None},
    "AMD":  {"name": "AMD",                "sector": "Technology",           "ni_cagr": None,  "rev_cagr": None,  "roce": None},
    "CRM":  {"name": "Salesforce",         "sector": "Technology",           "ni_cagr": None,  "rev_cagr": None,  "roce": None},
}
