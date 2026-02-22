"""
Configuration for Crypto Price Tracker
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ─── Google Sheets ────────────────────────────────────────────
CREDENTIALS_FILE = os.getenv("GOOGLE_SHEETS_CREDENTIALS_FILE", "credentials.json")
SPREADSHEET_NAME = os.getenv("SPREADSHEET_NAME", "Crypto Price Tracker")
WORKSHEET_NAME = os.getenv("WORKSHEET_NAME", "Daily Prices")

# ─── API ──────────────────────────────────────────────────────
COINGECKO_API_URL = os.getenv("COINGECKO_API_URL", "https://api.coingecko.com/api/v3")

# ─── Timezone ─────────────────────────────────────────────────
TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")

# ─── Coins to Track ─────────────────────────────────────────
# Comma-separated CoinGecko IDs (find IDs at https://www.coingecko.com/)
# Examples: bitcoin, ethereum, solana, cardano, ripple, dogecoin, polkadot
COINS_RAW = os.getenv("COINS", "bitcoin")
COINS = [c.strip().lower() for c in COINS_RAW.split(",") if c.strip()]

# ─── Alert Thresholds ────────────────────────────────────────
ALERT_DROP_THRESHOLD = float(os.getenv("ALERT_DROP_THRESHOLD", -5))
ALERT_RISE_THRESHOLD = float(os.getenv("ALERT_RISE_THRESHOLD", 5))

# ─── Telegram Bot ────────────────────────────────────────────
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# ─── Currencies to Track ─────────────────────────────────────
CURRENCIES = ["usd", "inr"]

# ─── Sheet Headers ───────────────────────────────────────────
SHEET_HEADERS = [
    "Date",
    "Time",
    "Coin",
    "Symbol",
    "Price (INR)",
    "24h Change (%)",
    "24h High (INR)",
    "24h Low (INR)",
    "Market Cap (INR)",
    "Volume (INR)",
]
