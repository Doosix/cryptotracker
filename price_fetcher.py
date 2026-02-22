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
    Fetch current price and market data for all configured coins from CoinGecko.
    Returns INR prices with 7d and 30d change percentages.
    """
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
        console.print(f"  [cyan]~[/cyan] Fetching prices with sparklines for: [bold]{coins_str}[/bold]")

        data = _api_get(url, params)

        if not data:
            console.print("  [red]x[/red] No data returned from CoinGecko")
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

            change = price_data["change_24h"]
            change_color = "green" if change >= 0 else "red"

            console.print(
                f"  [green]>[/green] {name} ({symbol}): "
                f"[bold yellow]Rs.{price_data['price_inr']:,.2f}[/bold yellow] | "
                f"[{change_color}]{change:+.2f}%[/{change_color}]"
            )

            results.append(price_data)

        console.print(f"  [green]>[/green] Fetched {len(results)} coin(s) successfully")
        return results

    except requests.exceptions.Timeout:
        console.print("  [red]x[/red] Request timed out. CoinGecko may be slow.")
        return None
    except requests.exceptions.HTTPError as e:
        if hasattr(e, 'response') and e.response is not None and e.response.status_code == 429:
            console.print("  [red]x[/red] Rate limited by CoinGecko. Try again in a minute.")
        else:
            console.print(f"  [red]x[/red] HTTP Error: {e}")
        return None
    except requests.exceptions.ConnectionError:
        console.print("  [red]x[/red] No internet connection.")
        return None
    except Exception as e:
        console.print(f"  [red]x[/red] Unexpected error: {e}")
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
