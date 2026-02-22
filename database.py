"""
SQLite Database manager for local price storage.
Stores a complete history of coin prices.
"""
import sqlite3
import os
from datetime import datetime
from rich.console import Console

import config

console = Console()

DB_FILE = os.getenv("DB_FILE", "crypto_tracker.db")


class DBManager:
    def __init__(self, db_file=DB_FILE):
        self.db_file = db_file
        self.conn = None
        self._init_db()

    def _init_db(self):
        """Initialize the database schema if it doesn't exist."""
        try:
            # Ensure the directory exists before trying to connect
            db_dir = os.path.dirname(self.db_file)
            if db_dir:
                os.makedirs(db_dir, exist_ok=True)
                
            self.conn = sqlite3.connect(self.db_file, check_same_thread=False)
            cursor = self.conn.cursor()

            # Create the main prices table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS prices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    coin_id TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    name TEXT NOT NULL,
                    price_inr REAL NOT NULL,
                    volume_inr REAL,
                    market_cap_inr REAL,
                    change_24h REAL,
                    change_7d REAL,
                    change_30d REAL
                )
            """)

            # Create an index on timestamp for faster charting queries later
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON prices (timestamp)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_symbol ON prices (symbol)")

            self.conn.commit()
        except sqlite3.Error as e:
            console.print(f"  [red]x[/red] Database init error: {e}")

    def save_prices(self, coins_data: list, timestamp: datetime):
        """Save a batch of coin prices to the database."""
        if not self.conn or not coins_data:
            return False

        try:
            cursor = self.conn.cursor()
            
            # Use ISO format string for standard SQL datetime
            ts_str = timestamp.strftime("%Y-%m-%d %H:%M:%S")

            rows = []
            for coin in coins_data:
                rows.append((
                    ts_str,
                    coin["id"],
                    coin["symbol"],
                    coin["name"],
                    coin["price_inr"],
                    coin.get("volume_inr", 0),
                    coin.get("market_cap_inr", 0),
                    coin.get("change_24h", 0),
                    coin.get("change_7d", 0),
                    coin.get("change_30d", 0),
                ))

            cursor.executemany("""
                INSERT INTO prices (
                    timestamp, coin_id, symbol, name, price_inr, 
                    volume_inr, market_cap_inr, change_24h, change_7d, change_30d
                ) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, rows)

            self.conn.commit()
            console.print(f"  [green]>[/green] Saved {len(rows)} coin(s) to local SQLite DB")
            return True

        except sqlite3.Error as e:
            console.print(f"  [red]x[/red] Failed to save to local DB: {e}")
            return False

    def get_sparkline(self, symbol: str, hours=168) -> list:
        """Get chronological list of historical prices for a coin to build a chart."""
        if not self.conn:
            return []
            
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT price_inr FROM prices 
                WHERE symbol = ? 
                AND timestamp >= datetime('now', ?)
                ORDER BY timestamp ASC
            """, (symbol.upper(), f"-{hours} hours"))
            
            rows = cursor.fetchall()
            prices = [row[0] for row in rows]
            
            # Chart.js needs at least 2 points to draw a line.
            if len(prices) == 1:
                return [prices[0], prices[0]]
            return prices
        except sqlite3.Error:
            return []

    def get_latest_prices(self) -> list[dict]:
        """Get the most recent price data for all coins from the local database."""
        if not self.conn:
            return []
        try:
            cursor = self.conn.cursor()
            # Select the latest entry for each symbol using GROUP BY or subquery
            cursor.execute("""
                SELECT p.coin_id, p.symbol, p.name, p.price_inr, 
                       p.volume_inr, p.market_cap_inr, 
                       p.change_24h, p.change_7d, p.change_30d, p.timestamp
                FROM prices p
                INNER JOIN (
                    SELECT symbol, MAX(timestamp) as max_ts
                    FROM prices
                    GROUP BY symbol
                ) latest ON p.symbol = latest.symbol AND p.timestamp = latest.max_ts
            """)
            
            rows = cursor.fetchall()
            results = []
            for row in rows:
                sym = row[1]
                # Default minimal image format (can be improved)
                image_url = f"https://s2.coinmarketcap.com/static/img/coins/64x64/{row[0]}.png" if row[0].isdigit() else ""
                if not image_url:
                    # Best effort fallback based on standard coinmarketcap ids if possible, but keep empty for now.
                    pass

                price_data = {
                    "id": row[0],
                    "symbol": sym,
                    "name": row[2],
                    "image": f"https://s2.coinmarketcap.com/static/img/coins/64x64/1.png" if sym == 'BTC' else "", # Simplistic fallback
                    "price_inr": row[3],
                    "volume_inr": row[4],
                    "market_cap_inr": row[5],
                    "change_24h": row[6],
                    "change_7d": row[7],
                    "change_30d": row[8],
                    "high_24h_inr": row[3], # Not available in basic DB, fallback to current
                    "low_24h_inr": row[3],
                    "sparkline": self.get_sparkline(sym, hours=168),
                    "timestamp": row[9] # Pass the DB timestamp
                }
                
                # Manual map block to restore images if they are known (CMC ids)
                id_map = {"BTC": "1", "ETH": "1027", "USDT": "825", "SOL": "5426", "TRX": "1958", "DOGE": "74", "SHIB": "5994", "PEPE": "24478", "PI": "3077"}
                if sym in id_map:
                    price_data["image"] = f"https://s2.coinmarketcap.com/static/img/coins/64x64/{id_map[sym]}.png"
                
                results.append(price_data)
            return results
        except sqlite3.Error as e:
            console.print(f"  [red]x[/red] Database get error: {e}")
            return []

    def close(self):
        """Close the database connection."""
        if self.conn:
            self.conn.close()
