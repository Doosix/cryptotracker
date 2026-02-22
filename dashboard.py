"""
Simple Web Dashboard for Crypto Price Tracker.
Provides a live view of tracked coins - accessible via Coolify.
"""
import json
import threading
import time
from datetime import datetime, timezone, timedelta
from flask import Flask, render_template_string

import config
from utils import format_inr, format_inr_short

app = Flask(__name__)

IST = timezone(timedelta(hours=5, minutes=30))

# Cache for latest prices
_cache = {
    "coins": [],
    "fng": None,
    "last_updated": None,
}
_cache_lock = threading.Lock()


def update_cache():
    """Background thread to update prices every 5 minutes."""
    while True:
        try:
            from price_fetcher import fetch_prices, fetch_fear_greed_index
            coins = fetch_prices()
            fng = fetch_fear_greed_index()

            with _cache_lock:
                if coins:
                    _cache["coins"] = coins
                if fng:
                    _cache["fng"] = fng
                _cache["last_updated"] = datetime.now(IST).strftime("%I:%M %p IST")
        except Exception as e:
            print(f"Cache update error: {e}")

        time.sleep(300)  # Update every 5 minutes


DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="refresh" content="300">
    <title>Crypto Tracker Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Inter', sans-serif;
            background: #0a0a1a;
            color: #e0e0e0;
            min-height: 100vh;
            padding: 20px;
        }
        .header {
            text-align: center;
            padding: 30px 0;
        }
        .header h1 {
            font-size: 28px;
            background: linear-gradient(135deg, #f0b90b, #f7931a);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 8px;
        }
        .header .subtitle {
            color: #888;
            font-size: 14px;
        }
        .fng-bar {
            text-align: center;
            margin: 20px auto;
            max-width: 400px;
        }
        .fng-bar .value {
            font-size: 42px;
            font-weight: 700;
        }
        .fng-bar .label {
            font-size: 16px;
            color: #aaa;
            margin-top: 4px;
        }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
            gap: 16px;
            max-width: 1200px;
            margin: 0 auto;
        }
        .coin-card {
            background: linear-gradient(135deg, #1a1a2e, #16213e);
            border: 1px solid #2a2a4a;
            border-radius: 16px;
            padding: 24px;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        .coin-card:hover {
            transform: translateY(-4px);
            box-shadow: 0 8px 30px rgba(240, 185, 11, 0.1);
        }
        .coin-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 16px;
        }
        .coin-name {
            font-size: 18px;
            font-weight: 600;
        }
        .coin-symbol {
            color: #f0b90b;
            font-weight: 700;
            font-size: 14px;
            background: rgba(240, 185, 11, 0.1);
            padding: 4px 10px;
            border-radius: 8px;
        }
        .price {
            font-size: 28px;
            font-weight: 700;
            color: #fff;
            margin-bottom: 16px;
        }
        .price .rupee { color: #f0b90b; }
        .changes {
            display: grid;
            grid-template-columns: 1fr 1fr 1fr;
            gap: 8px;
            margin-bottom: 16px;
        }
        .change-item {
            text-align: center;
            padding: 8px;
            border-radius: 8px;
            background: rgba(255,255,255,0.03);
        }
        .change-item .period {
            font-size: 11px;
            color: #888;
            margin-bottom: 4px;
        }
        .change-item .value {
            font-size: 16px;
            font-weight: 600;
        }
        .positive { color: #00c853; }
        .negative { color: #ff1744; }
        .details {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 8px;
            font-size: 13px;
        }
        .detail-item {
            padding: 6px 0;
        }
        .detail-item .label { color: #888; font-size: 11px; }
        .detail-item .val { font-weight: 500; }
        .holdings-badge {
            margin-top: 12px;
            padding: 10px;
            background: rgba(240, 185, 11, 0.08);
            border: 1px solid rgba(240, 185, 11, 0.2);
            border-radius: 10px;
            font-size: 13px;
        }
        .holdings-badge .total { font-weight: 700; color: #f0b90b; font-size: 16px; }
        .portfolio-bar {
            text-align: center;
            margin: 30px auto;
            max-width: 400px;
            padding: 20px;
            background: linear-gradient(135deg, #1a2a0e, #0e2a1a);
            border: 1px solid #2a4a2a;
            border-radius: 16px;
        }
        .portfolio-bar .label { color: #aaa; font-size: 14px; }
        .portfolio-bar .value {
            font-size: 32px;
            font-weight: 700;
            color: #00c853;
            margin-top: 4px;
        }
        .footer {
            text-align: center;
            padding: 30px 0;
            color: #555;
            font-size: 12px;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>Crypto Price Tracker</h1>
        <div class="subtitle">Last updated: {{ last_updated or 'Loading...' }} | Auto-refresh: 5 min</div>
    </div>

    {% if fng %}
    <div class="fng-bar">
        <div class="value" style="color: {{ '#00c853' if fng.value >= 50 else '#ff1744' if fng.value <= 25 else '#f0b90b' }}">
            {{ fng.value }}/100
        </div>
        <div class="label">Fear & Greed Index: {{ fng.classification }}</div>
    </div>
    {% endif %}

    {% if total_portfolio > 0 %}
    <div class="portfolio-bar">
        <div class="label">Total Portfolio Value</div>
        <div class="value">&#8377;{{ total_portfolio_fmt }}</div>
    </div>
    {% endif %}

    <div class="grid">
        {% for coin in coins %}
        <div class="coin-card">
            <div class="coin-header">
                <span class="coin-name">{{ coin.name }}</span>
                <span class="coin-symbol">{{ coin.symbol }}</span>
            </div>
            <div class="price">
                <span class="rupee">&#8377;</span>{{ coin.price_fmt }}
            </div>
            <div class="changes">
                <div class="change-item">
                    <div class="period">24h</div>
                    <div class="value {{ 'positive' if coin.change_24h >= 0 else 'negative' }}">
                        {{ '%+.2f' % coin.change_24h }}%
                    </div>
                </div>
                <div class="change-item">
                    <div class="period">7 days</div>
                    <div class="value {{ 'positive' if coin.change_7d >= 0 else 'negative' }}">
                        {{ '%+.2f' % coin.change_7d }}%
                    </div>
                </div>
                <div class="change-item">
                    <div class="period">30 days</div>
                    <div class="value {{ 'positive' if coin.change_30d >= 0 else 'negative' }}">
                        {{ '%+.2f' % coin.change_30d }}%
                    </div>
                </div>
            </div>
            <div class="details">
                <div class="detail-item">
                    <div class="label">24h High</div>
                    <div class="val">&#8377;{{ coin.high_fmt }}</div>
                </div>
                <div class="detail-item">
                    <div class="label">24h Low</div>
                    <div class="val">&#8377;{{ coin.low_fmt }}</div>
                </div>
                <div class="detail-item">
                    <div class="label">Market Cap</div>
                    <div class="val">&#8377;{{ coin.mcap_fmt }}</div>
                </div>
                <div class="detail-item">
                    <div class="label">Volume 24h</div>
                    <div class="val">&#8377;{{ coin.vol_fmt }}</div>
                </div>
            </div>
            {% if coin.holdings_qty > 0 %}
            <div class="holdings-badge">
                {{ coin.holdings_qty }} {{ coin.symbol }} = <span class="total">&#8377;{{ coin.holdings_fmt }}</span>
            </div>
            {% endif %}
        </div>
        {% endfor %}
    </div>

    <div class="footer">
        Crypto Price Tracker | Data from CoinGecko | Prices in INR
    </div>
</body>
</html>
"""


@app.route("/")
def dashboard():
    with _cache_lock:
        coins_data = _cache["coins"]
        fng = _cache["fng"]
        last_updated = _cache["last_updated"]

    # Format coins for template
    coins = []
    total_portfolio = 0

    for c in coins_data:
        qty = config.HOLDINGS.get(c["symbol"], 0)
        value = qty * c["price_inr"] if qty else 0
        total_portfolio += value

        coins.append({
            "name": c["name"],
            "symbol": c["symbol"],
            "price_fmt": format_inr(c["price_inr"]),
            "change_24h": c["change_24h"],
            "change_7d": c.get("change_7d", 0),
            "change_30d": c.get("change_30d", 0),
            "high_fmt": format_inr(c.get("high_24h_inr", 0)),
            "low_fmt": format_inr(c.get("low_24h_inr", 0)),
            "mcap_fmt": format_inr_short(c.get("market_cap_inr", 0)),
            "vol_fmt": format_inr_short(c.get("volume_inr", 0)),
            "holdings_qty": qty,
            "holdings_fmt": format_inr(value),
        })

    return render_template_string(
        DASHBOARD_HTML,
        coins=coins,
        fng=fng,
        last_updated=last_updated,
        total_portfolio=total_portfolio,
        total_portfolio_fmt=format_inr(total_portfolio),
    )


@app.route("/health")
def health():
    return {"status": "ok", "coins_tracked": len(_cache["coins"])}


def start_dashboard(port=8080):
    """Start the dashboard with background price updates."""
    # Start cache updater in background
    updater = threading.Thread(target=update_cache, daemon=True)
    updater.start()

    # Start Flask
    app.run(host="0.0.0.0", port=port, debug=False)


if __name__ == "__main__":
    start_dashboard()
