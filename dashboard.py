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
    """Background thread to update prices every 5 minutes from the local DB."""
    while True:
        try:
            from database import DBManager
            from price_fetcher import fetch_fear_greed_index
            
            db = DBManager()
            coins = db.get_latest_prices()
            db.close()
            
            # Still fetch fear/greed because it's a completely free open API
            fng = fetch_fear_greed_index()

            with _cache_lock:
                if coins:
                    _cache["coins"] = coins
                    # Use timestamp from latest DB entry if available
                    if coins[0].get("timestamp"):
                        # Format SQLite timestamp nicely
                        dt = datetime.strptime(coins[0]["timestamp"], "%Y-%m-%d %H:%M:%S")
                        _cache["last_updated"] = dt.strftime("%I:%M %p")
                    else:
                        _cache["last_updated"] = datetime.now(IST).strftime("%I:%M %p IST")
                
                if fng:
                    _cache["fng"] = fng
                    
        except Exception as e:
            print(f"Cache update error: {e}")

        time.sleep(300)  # Check DB for updates every 5 minutes


DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="refresh" content="3600">
    <title>Crypto Tracker Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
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
            gap: 20px;
            max-width: 1200px;
            margin: 0 auto;
        }
        .coin-card {
            background: linear-gradient(135deg, #1a1a2e, #16213e);
            border: 1px solid #2a2a4a;
            border-radius: 16px;
            padding: 24px;
            transition: transform 0.2s, box-shadow 0.2s;
            position: relative;
            overflow: hidden;
        }
        .coin-card:hover {
            transform: translateY(-4px);
            box-shadow: 0 8px 30px rgba(240, 185, 11, 0.1);
        }
        .coin-header {
            display: flex;
            align-items: center;
            margin-bottom: 16px;
        }
        .coin-logo {
            width: 32px;
            height: 32px;
            margin-right: 12px;
            border-radius: 50%;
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
            margin-left: auto;
        }
        .price {
            font-size: 28px;
            font-weight: 700;
            color: #fff;
            margin-bottom: 6px;
        }
        .price .rupee { color: #f0b90b; }
        .chart-container {
            height: 60px;
            margin: 16px 0;
            width: 100%;
        }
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
            margin-top: 16px;
            padding: 12px;
            background: rgba(240, 185, 11, 0.05);
            border: 1px solid rgba(240, 185, 11, 0.2);
            border-radius: 12px;
            font-size: 13px;
        }
        .holdings-header {
            display: flex;
            justify-content: space-between;
            color: #aaa;
            margin-bottom: 4px;
            font-size: 12px;
        }
        .holdings-value {
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .holdings-total { font-weight: 700; color: #fff; font-size: 16px; }
        .pnl-badge {
            font-weight: 600;
            font-size: 13px;
            padding: 2px 6px;
            border-radius: 4px;
        }
        .pnl-positive { background: rgba(0,200,83,0.1); color: #00c853; }
        .pnl-negative { background: rgba(255,23,68,0.1); color: #ff1744; }

        .portfolio-bar {
            text-align: center;
            margin: 30px auto;
            max-width: 500px;
            padding: 24px;
            background: linear-gradient(135deg, #1a2a0e, #0e2a1a);
            border: 1px solid #2a4a2a;
            border-radius: 20px;
            box-shadow: 0 10px 30px rgba(0,200,83,0.05);
        }
        .portfolio-bar .label { color: #aaa; font-size: 14px; text-transform: uppercase; letter-spacing: 1px;}
        .portfolio-bar .value {
            font-size: 38px;
            font-weight: 700;
            color: #fff;
            margin: 8px 0;
        }
        .portfolio-bar .pnl {
            font-size: 16px;
            font-weight: 600;
        }
        .portfolio-bar .pnl.positive { color: #00c853; }
        .portfolio-bar .pnl.negative { color: #ff1744; }
        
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
        <div class="subtitle">Last updated: {{ last_updated or 'Loading...' }} | Auto-refresh: 1 hour</div>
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
        {% if total_invested > 0 %}
            <div class="pnl {{ 'positive' if total_pnl >= 0 else 'negative' }}">
                Profit/Loss: {{ '%+.2f' % total_pnl_pct }}% (&#8377;{{ total_pnl_fmt }})
            </div>
        {% endif %}
    </div>
    {% endif %}

    <div class="grid">
        {% for coin in coins %}
        <div class="coin-card">
            <div class="coin-header">
                {% if coin.image %}
                <img src="{{ coin.image }}" alt="{{ coin.name }}" class="coin-logo">
                {% endif %}
                <span class="coin-name">{{ coin.name }}</span>
                <span class="coin-symbol">{{ coin.symbol }}</span>
            </div>
            <div class="price">
                <span class="rupee">&#8377;</span>{{ coin.price_fmt }}
            </div>
            
            <div class="chart-container">
                <canvas id="chart-{{ coin.symbol }}"></canvas>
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
                <div class="holdings-header">
                    <span>Your Holdings ({{ coin.holdings_qty }} {{ coin.symbol }})</span>
                    {% if coin.pnl_pct %}
                    <span class="pnl-badge {{ 'pnl-positive' if coin.pnl_val >= 0 else 'pnl-negative' }}">
                        {{ '%+.1f' % coin.pnl_pct }}%
                    </span>
                    {% endif %}
                </div>
                <div class="holdings-value">
                    <span class="holdings-total">&#8377;{{ coin.holdings_fmt }}</span>
                    {% if coin.pnl_val %}
                    <span class="{{ 'positive' if coin.pnl_val >= 0 else 'negative' }}" style="font-size:13px; font-weight:600;">
                        {{ '+' if coin.pnl_val >= 0 else '' }}&#8377;{{ coin.pnl_val_fmt }}
                    </span>
                    {% endif %}
                </div>
            </div>
            {% endif %}
        </div>
        {% endfor %}
    </div>

    <div class="footer">
        Crypto Price Tracker | Data from CoinGecko | Prices in INR
    </div>

    <script>
        // Render Charts
        const chartData = {{ chart_data | safe }};
        
        // Disable default styling for charts to keep them clean
        Chart.defaults.color = '#888';
        Chart.defaults.font.family = 'Inter';
        
        for (const symbol in chartData) {
            const data = chartData[symbol].prices;
            const isPositive = chartData[symbol].change >= 0;
            const lineColor = isPositive ? '#00c853' : '#ff1744';
            const bgColor = isPositive ? 'rgba(0, 200, 83, 0.1)' : 'rgba(255, 23, 68, 0.1)';

            if (document.getElementById(`chart-${symbol}`)) {
                new Chart(document.getElementById(`chart-${symbol}`), {
                    type: 'line',
                    data: {
                        labels: data.map((_, i) => i), // dummy labels
                        datasets: [{
                            data: data,
                            borderColor: lineColor,
                            backgroundColor: bgColor,
                            borderWidth: 2,
                            pointRadius: 0,
                            pointHoverRadius: 4,
                            fill: true,
                            tension: 0.4
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: { legend: { display: false }, tooltip: { enabled: false } },
                        scales: {
                            x: { display: false },
                            y: { display: false }
                        },
                        interaction: { intersect: false, mode: 'index' }
                    }
                });
            }
        }
    </script>
</body>
</html>
"""


@app.route("/")
def dashboard():
    with _cache_lock:
        coins_data = _cache["coins"]
        fng = _cache["fng"]
        last_updated = _cache["last_updated"]

    coins = []
    chart_data = {}
    
    total_portfolio = 0
    total_invested = 0

    for c in coins_data:
        sym = c["symbol"]
        qty = config.HOLDINGS.get(sym, 0)
        curr_value = qty * c["price_inr"] if qty else 0
        total_portfolio += curr_value
        
        # P&L Calculation per coin
        buy_price = config.BUY_PRICES.get(sym, 0)
        pnl_val = 0
        pnl_pct = 0
        
        if qty > 0 and buy_price > 0:
            invested = qty * buy_price
            total_invested += invested
            pnl_val = curr_value - invested
            pnl_pct = (pnl_val / invested) * 100 if invested > 0 else 0

        coins.append({
            "name": c["name"],
            "symbol": sym,
            "image": c.get("image", ""),
            "price_fmt": format_inr(c["price_inr"]),
            "change_24h": c["change_24h"],
            "change_7d": c.get("change_7d", 0),
            "change_30d": c.get("change_30d", 0),
            "high_fmt": format_inr(c.get("high_24h_inr", 0)),
            "low_fmt": format_inr(c.get("low_24h_inr", 0)),
            "mcap_fmt": format_inr_short(c.get("market_cap_inr", 0)),
            "vol_fmt": format_inr_short(c.get("volume_inr", 0)),
            "holdings_qty": qty,
            "holdings_fmt": format_inr(curr_value),
            "pnl_val": pnl_val,
            "pnl_val_fmt": format_inr(abs(pnl_val)),
            "pnl_pct": pnl_pct
        })
        
        # Prepare chart data for JS
        if c.get("sparkline"):
            chart_data[sym] = {
                "prices": c["sparkline"],
                "change": c.get("change_7d", c["change_24h"])
            }

    # Total P&L
    total_pnl = total_portfolio - total_invested
    total_pnl_pct = (total_pnl / total_invested) * 100 if total_invested > 0 else 0

    return render_template_string(
        DASHBOARD_HTML,
        coins=coins,
        fng=fng,
        last_updated=last_updated,
        total_portfolio=total_portfolio,
        total_portfolio_fmt=format_inr(total_portfolio),
        total_invested=total_invested,
        total_pnl=total_pnl,
        total_pnl_fmt=format_inr(abs(total_pnl)),
        total_pnl_pct=total_pnl_pct,
        chart_data=json.dumps(chart_data)
    )


@app.route("/health")
def health():
    return {"status": "ok", "coins_tracked": len(_cache["coins"])}


def start_dashboard(port=8080):
    """Start the dashboard with background price updates."""
    updater = threading.Thread(target=update_cache, daemon=True)
    updater.start()
    app.run(host="0.0.0.0", port=port, debug=False)


if __name__ == "__main__":
    start_dashboard()
