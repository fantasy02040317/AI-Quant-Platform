import os
from dotenv import load_dotenv

load_dotenv()

TIINGO_API_TOKEN = os.getenv("TIINGO_API_TOKEN", "")
FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY", "")
APCA_API_KEY_ID = os.getenv("APCA_API_KEY_ID", os.getenv("ALPACA_API_KEY_ID", ""))
APCA_API_SECRET_KEY = os.getenv("APCA_API_SECRET_KEY", os.getenv("ALPACA_API_SECRET_KEY", ""))
APCA_DATA_BASE_URL = os.getenv("APCA_DATA_BASE_URL", "https://data.alpaca.markets")
ALPACA_DATA_FEED = os.getenv("ALPACA_DATA_FEED", "iex")
USE_ALPACA_FOR_LATEST_PRICE = os.getenv("USE_ALPACA_FOR_LATEST_PRICE", "true").lower() == "true"
STARTING_CASH = float(os.getenv("STARTING_CASH", "100000"))

DB_PATH = "database/ai_quant.db"
STATE_PATH = "database/paper_state.json"

# V2 Pro universe: AI infrastructure, software, space, data center, ETFs.
UNIVERSE = [
    "NVDA", "AVGO", "AMD", "MRVL", "ARM", "MU", "TSM", "ASML",
    "MSFT", "GOOGL", "AMZN", "META", "PLTR", "CRWD", "DDOG", "SNOW",
    "ANET", "VRT", "EQIX", "DELL", "SMCI",
    "RKLB", "ASTS", "LUNR", "NBIS",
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

MAX_DATA_STALENESS_DAYS = 3
QUOTE_DIVERGENCE_WARNING_PCT = 0.05
USE_FINNHUB_FOR_LATEST_PRICE = os.getenv("USE_FINNHUB_FOR_LATEST_PRICE", "true").lower() == "true"

# V2.2 quote and cash controls
# Keep part of the account in cash so the bot does not become 100% invested.
MIN_CASH_RESERVE_PCT = float(os.getenv("MIN_CASH_RESERVE_PCT", "0.20"))
# Print quote source/time for easier debugging of delayed pre-market/after-hours quotes.
PRINT_QUOTE_DETAILS = os.getenv("PRINT_QUOTE_DETAILS", "true").lower() == "true"
