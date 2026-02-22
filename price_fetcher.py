"""
Crypto Price Fetcher - Fetches price data for multiple coins from CoinGecko API
"""
import requests
from rich.console import Console

import config

console = Console()


def fetch_prices() -> list[dict] | None:
    """
    Fetch current price and market data for all configured coins from CoinGecko.
    Uses the /coins/markets endpoint to get all coins in a single API call.

    Returns:
        list of dicts with price data for each coin, or None if request fails
    """
    import time

    coin_ids = ",".join(config.COINS)
    url = f"{config.COINGECKO_API_URL}/coins/markets"

    # Fetch INR prices directly
    params_inr = {
        "vs_currency": "inr",
        "ids": coin_ids,
        "order": "market_cap_desc",
        "per_page": 100,
        "page": 1,
        "sparkline": "false",
        "price_change_percentage": "24h",
    }

    try:
        coins_str = ", ".join(c.upper() for c in config.COINS)
        console.print(f"  [cyan]~[/cyan] Fetching prices for: [bold]{coins_str}[/bold]")

        # Fetch INR data
        response = requests.get(url, params=params_inr, timeout=30)

        # Handle rate limiting with retry
        if response.status_code == 429:
            console.print("  [yellow]~[/yellow] Rate limited, waiting 60s and retrying...")
            time.sleep(60)
            response = requests.get(url, params=params_inr, timeout=30)

        response.raise_for_status()
        data_inr = response.json()

        if not data_inr:
            console.print("  [red]x[/red] No data returned from CoinGecko")
            return None

        results = []
        for coin in data_inr:
            coin_id = coin.get("id", "")
            symbol = coin.get("symbol", "").upper()
            name = coin.get("name", "")

            price_data = {
                "id": coin_id,
                "symbol": symbol,
                "name": name,
                "price_inr": coin.get("current_price", 0) or 0,
                "change_24h": round(coin.get("price_change_percentage_24h", 0) or 0, 2),
                "high_24h_inr": coin.get("high_24h", 0) or 0,
                "low_24h_inr": coin.get("low_24h", 0) or 0,
                "market_cap_inr": coin.get("market_cap", 0) or 0,
                "volume_inr": coin.get("total_volume", 0) or 0,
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
        if e.response.status_code == 429:
            console.print(
                "  [red]x[/red] Rate limited by CoinGecko. Try again in a minute."
            )
        else:
            console.print(f"  [red]x[/red] HTTP Error: {e}")
        return None
    except requests.exceptions.ConnectionError:
        console.print("  [red]x[/red] No internet connection.")
        return None
    except Exception as e:
        console.print(f"  [red]x[/red] Unexpected error: {e}")
        return None


def _fetch_inr_prices(coin_ids: str) -> dict:
    """
    Fetch INR prices for the given coin IDs.
    Returns a dict mapping coin_id -> INR price.
    """
    url = f"{config.COINGECKO_API_URL}/simple/price"
    params = {
        "ids": coin_ids,
        "vs_currencies": "inr",
    }

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
        return {coin_id: info.get("inr", 0) for coin_id, info in data.items()}
    except Exception:
        return {}


# ─── Backward Compatibility ──────────────────────────────────
def fetch_btc_price() -> dict | None:
    """Legacy function: fetch only BTC price. Returns single dict."""
    results = fetch_prices()
    if results:
        # Find bitcoin in results
        for coin in results:
            if coin["id"] == "bitcoin":
                return coin
        # If bitcoin not in list, return first coin
        return results[0] if results else None
    return None
