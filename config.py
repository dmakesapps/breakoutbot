# config.py

# ═══════════════════════════════════════════════════════════════
# BREAKOUT BOT CONFIGURATION
# ═══════════════════════════════════════════════════════════════

# ─────────────────────────────────────────────────────────────────
# API KEYS
# ─────────────────────────────────────────────────────────────────
TELEGRAM_BOT_TOKEN = "your_telegram_bot_token_here"
TELEGRAM_CHAT_ID = "your_chat_id_here"

ALPACA_API_KEY = "PKIYO5HV7CWXVXULBJGUG7BF34"
ALPACA_SECRET_KEY = "3c5V13t1pBziN6PUcRmCMBxw4t65S3HtrRiSi6yNpGVa"
ALPACA_BASE_URL = "https://paper-api.alpaca.markets"

# ─────────────────────────────────────────────────────────────────
# TEST MODE — Skip certain asset classes for faster testing
# ─────────────────────────────────────────────────────────────────
SKIP_CRYPTO = False    # Binance API (no key needed)
SKIP_STOCKS = False    # Alpaca API
SKIP_COMMODITIES = False  # Yahoo Finance

# ─────────────────────────────────────────────────────────────────
# PROXIMITY TIERS (percentage thresholds)
# ─────────────────────────────────────────────────────────────────
TIER_1_THRESHOLD = 5
TIER_2_THRESHOLD = 10
TIER_3_THRESHOLD = 15

# ─────────────────────────────────────────────────────────────────
# MOMENTUM SETTINGS
# ─────────────────────────────────────────────────────────────────
HIGHER_HIGHS_LOOKBACK = 5
EMA_PERIOD = 20
RSI_PERIOD = 14
RSI_BULLISH_MIN = 50
RSI_BULLISH_MAX = 70
RSI_BEARISH_MIN = 30
RSI_BEARISH_MAX = 50
VOLUME_AVERAGE_DAYS = 7

# ─────────────────────────────────────────────────────────────────
# LIQUIDITY TIERS (USD volume thresholds)
# ─────────────────────────────────────────────────────────────────
LIQUIDITY_HIGH_THRESHOLD = 10_000_000
LIQUIDITY_MEDIUM_THRESHOLD = 1_000_000
LIQUIDITY_LOW_THRESHOLD = 250_000

# Lower threshold for crypto (Binance.US has less volume than global Binance)
CRYPTO_LIQUIDITY_LOW_THRESHOLD = 1_000  # $1K minimum for crypto

# ─────────────────────────────────────────────────────────────────
# ASSET SETTINGS
# ─────────────────────────────────────────────────────────────────
CRYPTO_TOP_N = 2000

COMMODITIES = [
    "GC=F",   # Gold
    "SI=F",   # Silver
    "CL=F",   # Crude Oil WTI
    "BZ=F",   # Brent Crude
    "NG=F",   # Natural Gas
    "HG=F",   # Copper
    "PL=F",   # Platinum
    "PA=F",   # Palladium
    "ZC=F",   # Corn
    "ZW=F",   # Wheat
    "ZS=F",   # Soybeans
    "KC=F",   # Coffee
    "CT=F",   # Cotton
    "SB=F",   # Sugar
]

FOREX = [
    "EURUSD=X",
    "GBPUSD=X",
    "USDJPY=X",
    "USDCHF=X",
    "AUDUSD=X",
    "USDCAD=X",
    "NZDUSD=X",
    "EURGBP=X",
    "EURJPY=X",
    "GBPJPY=X",
]

# ─────────────────────────────────────────────────────────────────
# OUTPUT SETTINGS
# ─────────────────────────────────────────────────────────────────
LOG_DIRECTORY = "logs"
CACHE_FILE = "cache.json"

