"""
Crypto Daily Price Tracker -> Google Sheets + Telegram

Fetches prices for multiple crypto coins daily and saves to Google Sheets.
Run manually or schedule with Windows Task Scheduler.
"""

import sys
import logging
from datetime import datetime, timezone, timedelta

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

import config
from price_fetcher import fetch_prices, fetch_btc_price
from sheets_manager import SheetsManager
from telegram_alert import TelegramAlert

# --- Setup ----
console = Console()

# Logging for scheduled runs (file output)
logging.basicConfig(
    filename="btc_tracker.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# IST Timezone
IST = timezone(timedelta(hours=5, minutes=30))


def get_ist_now():
    """Get current time in IST."""
    return datetime.now(IST)


def fmt(num):
    """Format large numbers with commas."""
    if isinstance(num, float):
        return f"{num:,.2f}"
    return f"{num:,}"


def display_banner():
    """Show a beautiful banner in the console."""
    coins_str = ", ".join(c.upper() for c in config.COINS)
    console.print()
    console.print(
        Panel.fit(
            f"[bold yellow]Crypto Daily Price Tracker[/bold yellow]\n"
            f"[dim]{get_ist_now().strftime('%A, %B %d, %Y | %I:%M %p IST')}[/dim]\n"
            f"[dim]Tracking: {coins_str}[/dim]",
            border_style="yellow",
            padding=(1, 4),
        )
    )
    console.print()


def display_multi_coin_summary(coins_data: list, saved: bool, telegram_results: dict = None):
    """Display a summary table for all coins."""
    table = Table(
        title="Crypto Market Summary",
        border_style="cyan",
        show_header=True,
        header_style="bold cyan",
    )
    table.add_column("Coin", style="bold white", min_width=10)
    table.add_column("Price (INR)", justify="right", min_width=15)
    table.add_column("24h Change", justify="right", min_width=10)
    table.add_column("24h High (INR)", justify="right", min_width=15)
    table.add_column("24h Low (INR)", justify="right", min_width=15)

    for coin in coins_data:
        change = coin["change_24h"]
        change_color = "green" if change >= 0 else "red"

        table.add_row(
            f"{coin['name']} ({coin['symbol']})",
            f"[yellow]Rs.{fmt(coin['price_inr'])}[/yellow]",
            f"[{change_color}]{change:+.2f}%[/{change_color}]",
            f"Rs.{fmt(coin.get('high_24h_inr', 0))}",
            f"Rs.{fmt(coin.get('low_24h_inr', 0))}",
        )

    console.print()
    console.print(table)

    # Status table
    status_table = Table(border_style="dim", show_header=False, padding=(0, 2))
    status_table.add_column("Service", style="white")
    status_table.add_column("Status", style="bold")

    status_table.add_row(
        "Google Sheets",
        "[green]Saved[/green]" if saved else "[red]Failed[/red]",
    )

    if telegram_results:
        if not telegram_results.get("enabled"):
            status_table.add_row("Telegram", "[dim]Disabled[/dim]")
        else:
            # Show per-coin send status
            coin_updates = telegram_results.get("coin_updates", [])
            sent_count = sum(1 for u in coin_updates if u["sent"])
            total = len(coin_updates)
            if sent_count == total and total > 0:
                tg_status = f"[green]Sent ({sent_count}/{total} coins)[/green]"
            elif sent_count > 0:
                tg_status = f"[yellow]Partial ({sent_count}/{total} coins)[/yellow]"
            else:
                tg_status = "[red]Failed[/red]"
            status_table.add_row("Telegram", tg_status)

        for alert in telegram_results.get("price_alerts", []):
            alert_label = f"  Alert: {alert['coin']} ({alert['type']})"
            alert_status = "[green]Sent[/green]" if alert["sent"] else "[red]Failed[/red]"
            status_table.add_row(alert_label, alert_status)

    console.print(status_table)
    console.print()


def run_tracker():
    """Main tracker function - fetch all coin prices and save to Google Sheets."""
    display_banner()
    now = get_ist_now()

    # -- Step 1: Fetch Prices (do this first so we know which coins to create tabs for) --
    coins_list = ", ".join(c.upper() for c in config.COINS)
    console.print(f"[bold]Step 1:[/bold] Fetching prices for {coins_list}...")
    coins_data = fetch_prices()

    if not coins_data:
        logger.error("Failed to fetch crypto prices")
        console.print("\n[red]Failed to fetch prices. Check your internet connection.[/red]")
        sys.exit(1)

    # -- Step 2: Setup Google Sheets (creates per-coin tabs) --
    console.print(f"\n[bold]Step 2:[/bold] Connecting to Google Sheets...")
    sheets = SheetsManager()
    if not sheets.setup(coins_data=coins_data):
        logger.error("Google Sheets setup failed")
        console.print("\n[red]Failed to connect to Google Sheets. Check your credentials.[/red]")
        sys.exit(1)

    # -- Step 3: Prepare Row Data for Each Coin (no Coin/Symbol - each has its own tab) --
    coins_rows = []
    for coin in coins_data:
        row = [
            now.strftime("%Y-%m-%d"),                       # Date
            now.strftime("%I:%M %p"),                       # Time
            f"{coin['price_inr']:,.2f}",                    # Price (INR)
            f"{coin['change_24h']:+.2f}%",                  # 24h Change
            f"{coin.get('high_24h_inr', 0):,.2f}",          # 24h High (INR)
            f"{coin.get('low_24h_inr', 0):,.2f}",           # 24h Low (INR)
            f"{coin.get('market_cap_inr', 0):,.0f}",        # Market Cap (INR)
            f"{coin.get('volume_inr', 0):,.0f}",            # Volume (INR)
        ]
        coins_rows.append({"symbol": coin["symbol"], "row": row})

    # -- Step 4: Save to Google Sheets (each coin to its own tab) --
    console.print(f"\n[bold]Step 3:[/bold] Saving to Google Sheets (separate tabs)...")
    saved = sheets.save_all_coins(coins_rows)

    # -- Step 5: Send Telegram Alerts --
    console.print(f"\n[bold]Step 4:[/bold] Sending Telegram alerts...")
    telegram = TelegramAlert()
    telegram_results = telegram.check_and_send_alerts(
        coins_data,
        date_str=now.strftime("%Y-%m-%d"),
        time_str=now.strftime("%I:%M %p IST"),
    )

    # -- Step 6: Display Summary --
    display_multi_coin_summary(coins_data, saved, telegram_results)

    # -- Logging --
    coin_updates = telegram_results.get("coin_updates", [])
    tg_sent = sum(1 for u in coin_updates if u["sent"])
    tg_ok = f"TG:{tg_sent}/{len(coin_updates)}"
    for coin in coins_data:
        logger.info(
            f"{coin['symbol']}: Rs.{coin['price_inr']:,.2f} | "
            f"24h: {coin['change_24h']:+.2f}%"
        )
    logger.info(f"Saved: {'OK' if saved else 'FAIL'} | {tg_ok} | Coins: {len(coins_data)}")

    if saved:
        console.print("[green]Done! Prices tracked, saved, and alerts sent.[/green]\n")
    else:
        console.print("[yellow]Prices fetched but failed to save to sheets.[/yellow]\n")


def test_mode():
    """Test mode - fetch prices without saving to sheets."""
    display_banner()
    console.print("[bold yellow]TEST MODE[/bold yellow] - Fetching prices without saving\n")

    coins_data = fetch_prices()
    if coins_data:
        display_multi_coin_summary(coins_data, saved=False)
        console.print("[green]API is working! Set up Google Sheets to start tracking.[/green]\n")
    else:
        console.print("[red]API test failed. Check your internet.[/red]\n")


def test_telegram():
    """Test Telegram alerts - sends a test message."""
    display_banner()
    console.print("[bold yellow]TELEGRAM TEST[/bold yellow] - Sending test alert\n")

    telegram = TelegramAlert()
    if not telegram.enabled:
        console.print("[red]Telegram not configured![/red]")
        console.print("   Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env\n")
        console.print("   How to get these:")
        console.print("   1. Message @BotFather on Telegram -> /newbot")
        console.print("   2. Copy the bot token -> TELEGRAM_BOT_TOKEN")
        console.print("   3. Message @userinfobot -> get your Chat ID")
        console.print("   4. Set TELEGRAM_CHAT_ID in .env\n")
        return

    coins_data = fetch_prices()
    if coins_data:
        now = get_ist_now()
        console.print(f"Sending {len(coins_data)} coin(s) one by one...\n")
        for i, coin in enumerate(coins_data):
            if i > 0:
                import time; time.sleep(1)
            sent = telegram.send_single_coin_update(
                coin,
                date_str=now.strftime("%Y-%m-%d"),
                time_str=now.strftime("%I:%M %p IST"),
            )
            status = "Sent" if sent else "Failed"
            console.print(f"  {coin['name']} ({coin['symbol']}): {status}")
        console.print("\n[green]Test messages sent! Check your Telegram.[/green]\n")
    else:
        console.print("[red]API test failed. Check your internet.[/red]\n")


def list_coins():
    """List popular coins and their CoinGecko IDs."""
    console.print()
    console.print(
        Panel.fit(
            "[bold]Popular Crypto Coins - CoinGecko IDs[/bold]\n"
            "[dim]Use these IDs in your .env COINS setting[/dim]",
            border_style="cyan",
        )
    )

    table = Table(border_style="cyan", show_header=True, header_style="bold cyan")
    table.add_column("Coin", min_width=15)
    table.add_column("CoinGecko ID", min_width=15, style="green")
    table.add_column("Symbol", min_width=8)

    popular = [
        ("Bitcoin", "bitcoin", "BTC"),
        ("Ethereum", "ethereum", "ETH"),
        ("Solana", "solana", "SOL"),
        ("Cardano", "cardano", "ADA"),
        ("XRP (Ripple)", "ripple", "XRP"),
        ("Dogecoin", "dogecoin", "DOGE"),
        ("Polkadot", "polkadot", "DOT"),
        ("Polygon", "matic-network", "MATIC"),
        ("Avalanche", "avalanche-2", "AVAX"),
        ("Chainlink", "chainlink", "LINK"),
        ("Litecoin", "litecoin", "LTC"),
        ("Uniswap", "uniswap", "UNI"),
        ("Shiba Inu", "shiba-inu", "SHIB"),
        ("Toncoin", "the-open-network", "TON"),
        ("BNB", "binancecoin", "BNB"),
        ("Tron", "tron", "TRX"),
        ("Sui", "sui", "SUI"),
    ]

    for name, cg_id, symbol in popular:
        table.add_row(name, cg_id, symbol)

    console.print(table)

    console.print("\n[bold]How to add coins:[/bold]")
    console.print("  Edit .env and set:")
    console.print("  [green]COINS=bitcoin,ethereum,solana[/green]\n")
    console.print("  Find more IDs at: https://www.coingecko.com/\n")

    # Show current config
    current = ", ".join(config.COINS)
    console.print(f"  [dim]Currently tracking: {current}[/dim]\n")


# --- Entry Point ------------------------------------------
if __name__ == "__main__":
    if "--test" in sys.argv:
        test_mode()
    elif "--test-telegram" in sys.argv:
        test_telegram()
    elif "--list-coins" in sys.argv:
        list_coins()
    else:
        run_tracker()
