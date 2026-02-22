# 🪙 BTC Daily Price Tracker → Google Sheets

A Python script that **automatically tracks Bitcoin price daily at 9:00 AM IST** and saves it to Google Sheets.

## 📊 What Gets Tracked

| Column | Example |
|--------|---------|
| Date | 2026-02-22 |
| Time | 09:00 AM |
| BTC Price (USD) | $97,500.00 |
| BTC Price (INR) | ₹82,50,000.00 |
| 24h Change (%) | +2.35% |
| 24h High (USD) | $98,200.00 |
| 24h Low (USD) | $95,800.00 |
| Market Cap (USD) | 1,920,000,000,000 |
| Volume (USD) | 45,000,000,000 |

---

## 🚀 Setup Guide (One-Time)

### Step 1: Install Python Dependencies

```bash
cd "c:\Users\mohan\Downloads\New folder (4)\btc price"
pip install -r requirements.txt
```

### Step 2: Create Google Service Account (for Sheets access)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select existing)
3. Enable these APIs:
   - **Google Sheets API** → [Enable here](https://console.cloud.google.com/apis/library/sheets.googleapis.com)
   - **Google Drive API** → [Enable here](https://console.cloud.google.com/apis/library/drive.googleapis.com)
4. Go to **APIs & Services → Credentials**
5. Click **Create Credentials → Service Account**
   - Name: `btc-tracker`
   - Click **Done**
6. Click on the created service account
7. Go to **Keys** tab → **Add Key → Create new key → JSON**
8. Download the JSON file and **rename it to `credentials.json`**
9. Place `credentials.json` in this project folder

### Step 3: Create & Share Google Sheet

1. Go to [Google Sheets](https://sheets.google.com)
2. Create a new spreadsheet named: **`BTC Price Tracker`**
3. Share it with the service account email (found in `credentials.json` → `client_email` field)
   - Give **Editor** access
   - This email looks like: `btc-tracker@your-project.iam.gserviceaccount.com`

### Step 4: Set Up Telegram Bot (for Alerts)

1. Open Telegram and message **[@BotFather](https://t.me/BotFather)**
2. Send `/newbot` → Give it a name (e.g., `BTC Price Tracker`)
3. Copy the **Bot Token** (looks like `1234567890:ABCdefGhIjKlMnOpQrStUvWxYz`)
4. **Start a chat with your new bot** (click the link BotFather gives you, then press Start)
5. Get your **Chat ID**:
   - Message **[@userinfobot](https://t.me/userinfobot)** on Telegram
   - It will reply with your Chat ID (a number like `123456789`)
6. Set both values in your `.env` file

### Step 5: Configure Environment

```bash
copy .env.example .env
```

Edit `.env` and fill in your values:

```
TELEGRAM_BOT_TOKEN=1234567890:ABCdefGhIjKlMnOpQrStUvWxYz
TELEGRAM_CHAT_ID=123456789
```

---

## ▶️ Usage

### Test API (no Google Sheets or Telegram needed)

```bash
python btc_tracker.py --test
```

### Test Telegram Alert

```bash
python btc_tracker.py --test-telegram
```

Sends a test BTC price message to your Telegram. Great for verifying the bot works.

### Run Full Tracker (Sheets + Telegram)

```bash
python btc_tracker.py
```

### Schedule Daily at 9:00 AM (Windows Task Scheduler)

**Option A: Automatic setup (recommended)**

Right-click `setup_scheduler.bat` → **Run as Administrator**

**Option B: Manual setup**

1. Open **Task Scheduler** (search in Start menu)
2. Click **Create Basic Task**
3. Name: `BTC Daily Price Tracker`
4. Trigger: **Daily** at **9:00 AM**
5. Action: **Start a program**
   - Program: `python`
   - Arguments: `"c:\Users\mohan\Downloads\New folder (4)\btc price\btc_tracker.py"`
   - Start in: `"c:\Users\mohan\Downloads\New folder (4)\btc price"`
6. Click **Finish**

---

## 📲 Telegram Alert Types

### 1. Daily Update (every run)
Sends a formatted message with current BTC price, 24h change, high/low, market cap, and volume.

### 2. 🔴 Drop Alert (when 24h change ≤ -5%)
Special urgent alert when BTC drops significantly.

### 3. � Surge Alert (when 24h change ≥ +5%)
Special alert when BTC rises significantly.

> **Customize thresholds** in `.env`:
> ```
> ALERT_DROP_THRESHOLD=-5
> ALERT_RISE_THRESHOLD=5
> ```

---

## �📁 Project Structure

```
btc price/
├── btc_tracker.py      # Main script (entry point)
├── price_fetcher.py    # CoinGecko API integration
├── sheets_manager.py   # Google Sheets operations
├── telegram_alert.py   # Telegram bot alerts
├── config.py           # Configuration
├── requirements.txt    # Python dependencies
├── setup_scheduler.bat # Windows Task Scheduler setup
├── .env.example        # Environment template
├── .env                # Your local config (create from .env.example)
├── credentials.json    # Google service account key (you create this)
├── btc_tracker.log     # Auto-generated log file
└── README.md           # This file
```

---

## 🛠️ Troubleshooting

| Issue | Solution |
|-------|----------|
| `credentials.json not found` | Follow Step 2 to create a Google Service Account |
| `SpreadsheetNotFound` | Make sure the sheet name matches and is shared with the service account |
| `Rate limited (429)` | CoinGecko free API has limits. Wait 1 minute and retry |
| `No internet connection` | Check your internet and try again |
| Scheduled task not running | Verify in Task Scheduler, ensure PC is on at 9 AM |
| Telegram: `Unauthorized` | Check your bot token is correct |
| Telegram: `Chat not found` | Make sure you started a chat with your bot first |
| Telegram disabled | Set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in `.env` |

---

## 📝 Logs

All runs are logged to `btc_tracker.log`:

```
2026-02-22 09:00:05 | INFO | BTC: $97,500.00 | ₹82,50,000.00 | 24h: +2.35% | Saved ✓ | TG ✓
2026-02-23 09:00:03 | INFO | BTC: $96,800.00 | ₹81,90,000.00 | 24h: -0.72% | Saved ✓ | TG ✓
```

