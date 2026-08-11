import os

# Telegram
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID", "")

# Timezone
TIMEZONE = "America/New_York"

# Indicator parameters (match TradingView screenshots)
ENV_PERIOD   = 200    # SMA length for Envelope
ENV_PCT      = 0.14   # 14% bands (upper = SMA * 1.14, lower = SMA * 0.86)
RSI_PERIOD   = 16     # Knox RSI period
MOM_PERIOD   = 20     # Knox Momentum period
PIVOT_LEFT   = 5      # bars left of pivot for confirmation
PIVOT_RIGHT  = 5      # bars right of pivot for confirmation
DIV_LOOKBACK = 200    # max bars to search for divergence
DIV_MAX_AGE  = 7      # 2nd pivot must be within this many bars to be fresh
                      # Min confirmed age = PIVOT_RIGHT (5), so age 5/6/7 = 3 days of signal life
DIV_MIN_RSI  = 2.0    # RSI must differ by at least this many points to count as divergence
DIV_MIN_MOM_PCT = 1.0 # Momentum must differ by at least this % of price to count as divergence
