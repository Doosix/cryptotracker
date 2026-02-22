"""
Configuration for Crypto Price Tracker
"""
import os
from dotenv import load_dotenv

load_dotenv(override=True)

# ─── Google Sheets ────────────────────────────────────────────
CREDENTIALS_FILE = os.getenv("GOOGLE_SHEETS_CREDENTIALS_FILE", "credentials.json")
SPREADSHEET_NAME = os.getenv("SPREADSHEET_NAME", "Crypto Price Tracker")
WORKSHEET_NAME = os.getenv("WORKSHEET_NAME", "Crypto INR")

# ─── API ──────────────────────────────────────────────────────
COINGECKO_API_URL = os.getenv("COINGECKO_API_URL", "https://api.coingecko.com/api/v3")

# ─── Timezone ─────────────────────────────────────────────────
TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")

# ─── Coins to Track ─────────────────────────────────────────
COINS_RAW = os.getenv("COINS", "bitcoin")
COINS = [c.strip().lower() for c in COINS_RAW.split(",") if c.strip()]

# ─── Alert Thresholds ────────────────────────────────────────
ALERT_DROP_THRESHOLD = float(os.getenv("ALERT_DROP_THRESHOLD", -5))
ALERT_RISE_THRESHOLD = float(os.getenv("ALERT_RISE_THRESHOLD", 5))

# ─── APIs ──────────────────────────────────────
COINGECKO_API_URL = "https://api.coingecko.com/api/v3"
COINMARKETCAP_API_KEY = os.getenv("COINMARKETCAP_API_KEY", "")

# ─── Telegram Bot ────────────────────────────────────────────
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# ─── Portfolio Holdings ──────────────────────────────────────
# Format: SYMBOL:AMOUNT,SYMBOL:AMOUNT (e.g., BTC:0.5,ETH:2,SOL:10)
HOLDINGS_RAW = os.getenv("HOLDINGS", "")
HOLDINGS = {}
if HOLDINGS_RAW:
    for item in HOLDINGS_RAW.split(","):
        if ":" in item:
            symbol, amount = item.strip().split(":", 1)
            try:
                HOLDINGS[symbol.strip().upper()] = float(amount.strip())
            except ValueError:
                pass

# ─── Buy Prices (INR) ────────────────────────────────────────
# Format: SYMBOL:PRICE,SYMBOL:PRICE (e.g., BTC:5000000,ETH:150000)
BUY_PRICES_RAW = os.getenv("BUY_PRICES", "")
BUY_PRICES = {}
if BUY_PRICES_RAW:
    for item in BUY_PRICES_RAW.split(","):
        if ":" in item:
            symbol, price = item.strip().split(":", 1)
            try:
                BUY_PRICES[symbol.strip().upper()] = float(price.strip())
            except ValueError:
                pass

# ─── Price Targets (INR) ────────────────────────────────────
# Format: SYMBOL:TARGET_INR,SYMBOL:TARGET_INR (e.g., BTC:7000000,ETH:200000)
PRICE_TARGETS_RAW = os.getenv("PRICE_TARGETS", "")
PRICE_TARGETS = {}
if PRICE_TARGETS_RAW:
    for item in PRICE_TARGETS_RAW.split(","):
        if ":" in item:
            symbol, target = item.strip().split(":", 1)
            try:
                PRICE_TARGETS[symbol.strip().upper()] = float(target.strip())
            except ValueError:
                pass

# ─── Schedule Times ──────────────────────────────────────────
# Comma-separated HH:MM times in IST (e.g., 09:00,21:00) or 'HOURLY'
SCHEDULE_TIMES_RAW = os.getenv("SCHEDULE_TIMES", "09:00")
SCHEDULE_TIMES = []
if SCHEDULE_TIMES_RAW.strip().upper() == "HOURLY":
    SCHEDULE_TIMES = [(-1, -1)]
else:
    for t in SCHEDULE_TIMES_RAW.split(","):
        t = t.strip()
        if ":" in t:
            try:
                h, m = t.split(":")
                SCHEDULE_TIMES.append((int(h), int(m)))
            except ValueError:
                pass
if not SCHEDULE_TIMES:
    SCHEDULE_TIMES = [(9, 0)]

# ─── Sheet Headers ───────────────────────────────────────────
SHEET_HEADERS = [
    "Date",
    "Time",
    "Price (INR)",
    "24h Change (%)",
    "7d Change (%)",
    "30d Change (%)",
    "24h High (INR)",
    "24h Low (INR)",
    "Market Cap (INR)",
    "Volume (INR)",
]
