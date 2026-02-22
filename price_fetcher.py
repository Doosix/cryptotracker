"""
Crypto Price Fetcher - Fetches price data for multiple coins from CoinGecko API
Includes 7d/30d changes, Fear & Greed Index, and retry logic.
"""
import time
import requests
from rich.console import Console

import config
from utils import retry

console = Console()


@retry(max_retries=3, delay=5, backoff=2)
def _api_get(url, params, timeout=30):
    """Make a GET request with retry logic."""
    response = requests.get(url, params=params, timeout=timeout)

    if response.status_code == 429:
        console.print("  [yellow]~[/yellow] Rate limited, waiting 60s...")
        time.sleep(60)
        response = requests.get(url, params=params, timeout=timeout)

    response.raise_for_status()
    return response.json()


def fetch_prices() -> list[dict] | None:
    """
    Fetch current price and market data for all configured coins.
    Uses CoinMarketCap if API key is present in .env, otherwise defaults to CoinGecko.
    """
    if config.COINMARKETCAP_API_KEY:
        return _fetch_coinmarketcap()
    else:
        return _fetch_coingecko()

def _fetch_coingecko() -> list[dict] | None:
    """Fetch prices from CoinGecko API (Free, no key required)."""
    coin_ids = ",".join(config.COINS)
    url = f"{config.COINGECKO_API_URL}/coins/markets"

    params = {
        "vs_currency": "inr",
        "ids": coin_ids,
        "order": "market_cap_desc",
        "per_page": 100,
        "page": 1,
        "sparkline": "true",
        "price_change_percentage": "24h,7d,30d",
    }

    try:
        coins_str = ", ".join(c.upper() for c in config.COINS)
        console.print(f"  [cyan]~[/cyan] Fetching prices from CoinGecko for: [bold]{coins_str}[/bold]")
        data = _api_get(url, params)
        if not data:
            return None

        results = []
        for coin in data:
            coin_id = coin.get("id", "")
            symbol = coin.get("symbol", "").upper()
            name = coin.get("name", "")
            price_data = {
                "id": coin_id,
                "symbol": symbol,
                "name": name,
                "image": coin.get("image", ""),
                "price_inr": coin.get("current_price", 0) or 0,
                "change_24h": round(coin.get("price_change_percentage_24h", 0) or 0, 2),
                "change_7d": round(coin.get("price_change_percentage_7d_in_currency", 0) or 0, 2),
                "change_30d": round(coin.get("price_change_percentage_30d_in_currency", 0) or 0, 2),
                "high_24h_inr": coin.get("high_24h", 0) or 0,
                "low_24h_inr": coin.get("low_24h", 0) or 0,
                "market_cap_inr": coin.get("market_cap", 0) or 0,
                "volume_inr": coin.get("total_volume", 0) or 0,
                "sparkline": coin.get("sparkline_in_7d", {}).get("price", []),
            }
            results.append(price_data)
        return results
    except Exception as e:
        console.print(f"  [red]x[/red] CoinGecko API Error: {e}")
        return None

def _fetch_coinmarketcap() -> list[dict] | None:
    """Fetch prices from CoinMarketCap API using the user's Pro API Key."""
    # Map typical CoinGecko IDs to CoinMarketCap Slugs/Symbols
    id_to_symbol = {
        "bitcoin": "BTC", "ethereum": "ETH", "tether": "USDT", 
        "solana": "SOL", "tron": "TRX", "dogecoin": "DOGE", 
        "shiba-inu": "SHIB", "pepe": "PEPE", "pi-network": "PI"
    }
    
    symbols = [id_to_symbol.get(c, c.upper()) for c in config.COINS]
    
    url = "https://pro-api.coinmarketcap.com/v1/cryptocurrency/quotes/latest"
    headers = {"X-CMC_PRO_API_KEY": config.COINMARKETCAP_API_KEY}
    params = {"symbol": ",".join(symbols), "convert": "INR"}

    try:
        coins_str = ", ".join(symbols)
        console.print(f"  [cyan]~[/cyan] Fetching prices from CoinMarketCap API for: [bold]{coins_str}[/bold]")
        
        # Don't use the retry wrapper here because CMC doesn't rate limit like CG
        import requests
        resp = requests.get(url, headers=headers, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json().get("data", {})
        
        from database import DBManager
        db = DBManager()

        results = []
        for sym, item in data.items():
            if isinstance(item, list): item = item[0]
            
            quote = item.get("quote", {}).get("INR", {})
            
            # Fetch sparkline history from local DB since CMC basic API doesn't provide it
            sparkline = db.get_sparkline(sym, hours=168)

            price_data = {
                "id": item.get("slug", ""),
                "symbol": sym,
                "name": item.get("name", ""),
                "image": f"https://s2.coinmarketcap.com/static/img/coins/64x64/{item.get('id')}.png",
                "price_inr": quote.get("price", 0) or 0,
                "change_24h": round(quote.get("percent_change_24h", 0) or 0, 2),
                "change_7d": round(quote.get("percent_change_7d", 0) or 0, 2),
                "change_30d": round(quote.get("percent_change_30d", 0) or 0, 2),
                "high_24h_inr": quote.get("price", 0), # Not supported on free tier
                "low_24h_inr": quote.get("price", 0),  # Not supported on free tier
                "market_cap_inr": quote.get("market_cap", 0) or 0,
                "volume_inr": quote.get("volume_24h", 0) or 0,
                "sparkline": sparkline,
            }
            results.append(price_data)
        
        db.close()
            
        # Optional: Add console printing matching the original format
        for coin in results:
            change = coin["change_24h"]
            change_color = "green" if change >= 0 else "red"
            console.print(
                f"  [green]>[/green] {coin['name']} ({coin['symbol']}): "
                f"[bold yellow]Rs.{coin['price_inr']:,.2f}[/bold yellow] | "
                f"[{change_color}]{change:+.2f}%[/{change_color}]"
            )
            
        return results
    except Exception as e:
        console.print(f"  [red]x[/red] CoinMarketCap API Error: {e}")
        return None


def fetch_fear_greed_index() -> dict | None:
    """
    Fetch the Crypto Fear & Greed Index from alternative.me API.
    Returns dict with value (0-100) and classification.
    """
    url = "https://api.alternative.me/fng/"

    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        data = response.json()

        if data.get("data"):
            fng = data["data"][0]
            return {
                "value": int(fng.get("value", 0)),
                "classification": fng.get("value_classification", "Unknown"),
            }
    except Exception as e:
        console.print(f"  [dim]Fear & Greed Index unavailable: {e}[/dim]")

    return None
