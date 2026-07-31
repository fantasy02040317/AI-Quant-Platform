import os
from dotenv import load_dotenv

load_dotenv()

# API keys. V2.4 no longer uses Tiingo.
FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY", "")
APCA_API_KEY_ID = os.getenv("APCA_API_KEY_ID", os.getenv("ALPACA_API_KEY_ID", ""))
APCA_API_SECRET_KEY = os.getenv("APCA_API_SECRET_KEY", os.getenv("ALPACA_API_SECRET_KEY", ""))
APCA_DATA_BASE_URL = os.getenv("APCA_DATA_BASE_URL", "https://data.alpaca.markets")
ALPACA_DATA_FEED = os.getenv("ALPACA_DATA_FEED", "iex")

USE_ALPACA_FOR_LATEST_PRICE = os.getenv("USE_ALPACA_FOR_LATEST_PRICE", "true").lower() == "true"
USE_FINNHUB_FOR_LATEST_PRICE = os.getenv("USE_FINNHUB_FOR_LATEST_PRICE", "true").lower() == "true"
USE_ALPACA_FOR_HISTORY = os.getenv("USE_ALPACA_FOR_HISTORY", "true").lower() == "true"
USE_FINNHUB_FOR_HISTORY = os.getenv("USE_FINNHUB_FOR_HISTORY", "true").lower() == "true"

STARTING_CASH = float(os.getenv("STARTING_CASH", "100000"))

DB_PATH = "database/ai_quant.db"
STATE_PATH = "database/paper_state.json"
HISTORY_CACHE_DIR = os.getenv("HISTORY_CACHE_DIR", "database/history_cache")
HISTORY_YEARS = int(os.getenv("HISTORY_YEARS", "2"))
HISTORY_CACHE_MAX_AGE_HOURS = float(os.getenv("HISTORY_CACHE_MAX_AGE_HOURS", "18"))

# V2 Pro universe: AI infrastructure, software, space, data center, ETFs.
UNIVERSE = [
    "NVDA", "AVGO", "AMD", "MRVL", "ARM", "MU", "TSM", "ASML",
    "MSFT", "GOOGL", "AMZN", "META", "PLTR", "CRWD", "DDOG", "SNOW",
    "ANET", "VRT", "EQIX", "DELL", "SMCI",
    "RKLB", "ASTS", "LUNR", "NBIS",
    "NOK", "GLW",
    "QQQ", "SMH", "SOXX", "SPY"
]

CORE_HOLDINGS = ["AVGO", "NVDA", "MSFT", "PLTR", "RKLB"]

MA_FAST = 20
MA_SLOW = 50
RSI_PERIOD = 14

# Portfolio and risk controls
MAX_POSITION_PCT = 0.12
CORE_MIN_POSITION_PCT = 0.04
TARGET_INVESTED_PCT = 0.80
STOP_LOSS_PCT = 0.08
TAKE_PROFIT_PCT = 0.20
VOLUME_MULTIPLIER = 1.20

# V2 Pro accumulation logic
ACCUMULATE_MIN_SCORE = 75
BUY_MIN_SCORE = 82
PULLBACK_FROM_HIGH_MIN = 0.10
PULLBACK_FROM_HIGH_MAX = 0.35

MAX_DATA_STALENESS_DAYS = int(os.getenv("MAX_DATA_STALENESS_DAYS", "3"))
QUOTE_DIVERGENCE_WARNING_PCT = float(os.getenv("QUOTE_DIVERGENCE_WARNING_PCT", "0.05"))

# V2.2 quote and cash controls
MIN_CASH_RESERVE_PCT = float(os.getenv("MIN_CASH_RESERVE_PCT", "0.20"))
PRINT_QUOTE_DETAILS = os.getenv("PRINT_QUOTE_DETAILS", "true").lower() == "true"

# V2.5 test controls
EARNINGS_CALENDAR_PATH = os.getenv("EARNINGS_CALENDAR_PATH", "config/earnings_calendar.json")
EARNINGS_WARNING_DAYS = int(os.getenv("EARNINGS_WARNING_DAYS", "7"))
EARNINGS_BLOCK_DAYS = int(os.getenv("EARNINGS_BLOCK_DAYS", "3"))
TRADE_COOLDOWN_DAYS = int(os.getenv("TRADE_COOLDOWN_DAYS", "3"))
ENABLE_TRADE_COOLDOWN = os.getenv("ENABLE_TRADE_COOLDOWN", "true").lower() == "true"
POST_EARNINGS_OBSERVATION_DAYS = int(os.getenv("POST_EARNINGS_OBSERVATION_DAYS", "2"))
HIGH_SCORE_PROTECTION = int(os.getenv("HIGH_SCORE_PROTECTION", "88"))
