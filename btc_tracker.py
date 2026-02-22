"""
Crypto Daily Price Tracker -> Google Sheets + Telegram

Tracks multiple crypto coins daily with:
- INR prices in Indian format (lakhs, crores)
- Portfolio value tracking
- 7-day and 30-day price changes
- Fear & Greed Index
- Price target alerts
- Weekly summaries (Sundays)
"""

import sys
import logging
from datetime import datetime, timezone, timedelta

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

import config
from utils import format_inr, format_inr_short
from price_fetcher import fetch_prices, fetch_fear_greed_index
from sheets_manager import SheetsManager
from telegram_alert import TelegramAlert
from database import DBManager

# --- Setup ----
console = Console()

logging.basicConfig(
    filename="btc_tracker.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

IST = timezone(timedelta(hours=5, minutes=30))


def get_ist_now():
    return datetime.now(IST)


def display_banner():
    """Show a beautiful banner in the console."""
    coins_str = ", ".join(c.upper() for c in config.COINS)
    schedule_str = ", ".join(f"{h:02d}:{m:02d}" for h, m in config.SCHEDULE_TIMES)
    console.print()
    console.print(
        Panel.fit(
            f"[bold yellow]Crypto Daily Price Tracker[/bold yellow]\n"
            f"[dim]{get_ist_now().strftime('%A, %B %d, %Y | %I:%M %p IST')}[/dim]\n"
            f"[dim]Tracking: {coins_str}[/dim]\n"
            f"[dim]Schedule: {schedule_str} IST[/dim]",
            border_style="yellow",
            padding=(1, 4),
        )
    )
    console.print()


def display_multi_coin_summary(coins_data: list, sheets_saved: bool, db_saved: bool = False,
                               telegram_results: dict = None, fng: dict = None):
    """Display a summary table for all coins with INR formatting."""
    table = Table(
        title="Crypto Market Summary (INR)",
        border_style="cyan",
        show_header=True,
        header_style="bold cyan",
    )
    table.add_column("Coin", style="bold white", min_width=10)
    table.add_column("Price (INR)", justify="right", min_width=15)
    table.add_column("24h", justify="right", min_width=8)
    table.add_column("7d", justify="right", min_width=8)
    table.add_column("30d", justify="right", min_width=8)

    # Add portfolio column if holdings exist
    has_portfolio = bool(config.HOLDINGS)
    if has_portfolio:
        table.add_column("Holdings Value", justify="right", min_width=15)

    total_portfolio = 0

    for coin in coins_data:
        change_24h = coin["change_24h"]
        change_7d = coin.get("change_7d", 0)
        change_30d = coin.get("change_30d", 0)

        c24 = "green" if change_24h >= 0 else "red"
        c7 = "green" if change_7d >= 0 else "red"
        c30 = "green" if change_30d >= 0 else "red"

        row = [
            f"{coin['name']} ({coin['symbol']})",
            f"[yellow]{format_inr(coin['price_inr'])}[/yellow]",
            f"[{c24}]{change_24h:+.2f}%[/{c24}]",
            f"[{c7}]{change_7d:+.2f}%[/{c7}]",
            f"[{c30}]{change_30d:+.2f}%[/{c30}]",
        ]

        if has_portfolio:
            qty = config.HOLDINGS.get(coin["symbol"], 0)
            if qty > 0:
                value = qty * coin["price_inr"]
                total_portfolio += value
                row.append(f"[green]{format_inr(value)}[/green]")
            else:
                row.append("[dim]-[/dim]")

        table.add_row(*row)

    console.print()
    console.print(table)

    # Portfolio total
    if total_portfolio > 0:
        console.print(
            f"\n  [bold yellow]Total Portfolio:[/bold yellow] "
            f"[bold green]Rs.{format_inr(total_portfolio)}[/bold green]"
        )

    # Fear & Greed Index
    if fng:
        val = fng["value"]
        color = "green" if val >= 50 else "red" if val <= 25 else "yellow"
        console.print(
            f"  [bold]Fear & Greed Index:[/bold] "
            f"[{color}]{val}/100 ({fng['classification']})[/{color}]"
        )

    # Status table
    status_table = Table(border_style="dim", show_header=False, padding=(0, 2))
    status_table.add_column("Service", style="white")
    status_table.add_column("Status", style="bold")

    status_table.add_row(
        "Local Database",
        "[green]Saved[/green]" if db_saved else "[red]Failed/Disabled[/red]",
    )

    status_table.add_row(
        "Google Sheets",
        "[green]Saved[/green]" if sheets_saved else "[red]Failed[/red]",
    )

    if telegram_results:
        if not telegram_results.get("enabled"):
            status_table.add_row("Telegram", "[dim]Disabled[/dim]")
        else:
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

            if telegram_results.get("portfolio_sent"):
                status_table.add_row("  Portfolio", "[green]Sent[/green]")

            if telegram_results.get("weekly_sent"):
                status_table.add_row("  Weekly Summary", "[green]Sent[/green]")

        for alert in telegram_results.get("price_alerts", []):
            alert_label = f"  Alert: {alert['coin']} ({alert['type']})"
            alert_status = "[green]Sent[/green]" if alert["sent"] else "[red]Failed[/red]"
            status_table.add_row(alert_label, alert_status)

    console.print(status_table)
    console.print()


def run_tracker():
    """Main tracker function - fetch all coin prices and save."""
    display_banner()
    now = get_ist_now()
    
    # Reports trigger at 9 AM IST by default, or immediately if running ad-hoc outside of HOURLY loop
    is_hourly_mode = (len(config.SCHEDULE_TIMES) == 1 and config.SCHEDULE_TIMES[0] == (-1, -1))
    is_report_time = now.hour == 9 or not is_hourly_mode

    is_daily = is_report_time
    is_weekly = is_report_time and now.weekday() == 6  # 6 = Sunday
    is_monthly = is_report_time and now.day == 1
    is_quarterly = is_report_time and now.day == 1 and now.month in [1, 4, 7, 10]
    is_biannual = is_report_time and now.day == 1 and now.month in [1, 7]

    # -- Step 1: Fetch Prices --
    coins_list = ", ".join(c.upper() for c in config.COINS)
    console.print(f"[bold]Step 1:[/bold] Fetching prices for {coins_list}...")
    coins_data = fetch_prices()

    if not coins_data:
        logger.error("Failed to fetch crypto prices")
        console.print("\n[red]Failed to fetch prices. Check your internet connection.[/red]")
        sys.exit(1)

    # Fetch Fear & Greed Index
    console.print("  [cyan]~[/cyan] Fetching Fear & Greed Index...")
    fng = fetch_fear_greed_index()
    if fng:
        console.print(f"  [green]>[/green] Fear & Greed: {fng['value']}/100 ({fng['classification']})")

    # -- Step 2: Save to Local DB --
    console.print(f"\n[bold]Step 2:[/bold] Saving to Local Database...")
    db = DBManager()
    db_saved = db.save_prices(coins_data, now)
    db.close()

    # -- Step 3: Setup Google Sheets --
    console.print(f"\n[bold]Step 3:[/bold] Connecting to Google Sheets...")
    sheets = SheetsManager()
    if not sheets.setup(coins_data=coins_data):
        logger.error("Google Sheets setup failed")
        console.print("\n[red]Failed to connect to Google Sheets. Check your credentials.[/red]")
        sys.exit(1)

    # -- Step 4: Save to Sheets --
    coins_rows = []
    for coin in coins_data:
        row = [
            now.strftime("%Y-%m-%d"),
            now.strftime("%I:%M %p"),
            format_inr(coin["price_inr"]),
            f"{coin['change_24h']:+.2f}%",
            f"{coin.get('change_7d', 0):+.2f}%",
            f"{coin.get('change_30d', 0):+.2f}%",
            format_inr(coin.get("high_24h_inr", 0)),
            format_inr(coin.get("low_24h_inr", 0)),
            format_inr_short(coin.get("market_cap_inr", 0)),
            format_inr_short(coin.get("volume_inr", 0)),
        ]
        coins_rows.append({"symbol": coin["symbol"], "row": row})

    console.print(f"\n[bold]Step 4:[/bold] Saving to Google Sheets (separate tabs)...")
    sheets_saved = sheets.save_all_coins(coins_rows)

    # -- Step 5: Telegram Alerts --
    console.print(f"\n[bold]Step 5:[/bold] Sending Telegram alerts...")
    telegram = TelegramAlert()
    telegram_results = telegram.check_and_send_alerts(
        coins_data,
        date_str=now.strftime("%Y-%m-%d"),
        time_str=now.strftime("%I:%M %p IST"),
        fng=fng,
        is_daily=is_daily,
        is_weekly=is_weekly,
        is_monthly=is_monthly,
        is_quarterly=is_quarterly,
        is_biannual=is_biannual,
    )

    # -- Step 6: Display Summary --
    display_multi_coin_summary(coins_data, sheets_saved, db_saved, telegram_results, fng)

    # -- Logging --
    coin_updates = telegram_results.get("coin_updates", [])
    tg_sent = sum(1 for u in coin_updates if u["sent"])
    tg_ok = f"TG:{tg_sent}/{len(coin_updates)}"

    for coin in coins_data:
        logger.info(
            f"{coin['symbol']}: Rs.{format_inr(coin['price_inr'])} | "
            f"24h: {coin['change_24h']:+.2f}% | "
            f"7d: {coin.get('change_7d', 0):+.2f}% | "
            f"30d: {coin.get('change_30d', 0):+.2f}%"
        )

    if fng:
        logger.info(f"Fear & Greed: {fng['value']}/100 ({fng['classification']})")

    logger.info(f"Saved to DB: {'OK' if db_saved else 'FAIL'} | Sheets: {'OK' if sheets_saved else 'FAIL'} | {tg_ok} | Coins: {len(coins_data)}")

    if sheets_saved and db_saved:
        console.print("[green]Done! Prices tracked, saved globally, and alerts sent.[/green]\n")
    else:
        console.print("[yellow]Finished with some warnings. Check logs for details.[/yellow]\n")


def test_mode():
    """Test mode - fetch prices without saving."""
    display_banner()
    console.print("[bold yellow]TEST MODE[/bold yellow] - Fetching prices without saving\n")

    coins_data = fetch_prices()
    fng = fetch_fear_greed_index()

    if coins_data:
        db = DBManager()
        db_saved = db.save_prices(coins_data, get_ist_now())
        db.close()
        
        display_multi_coin_summary(coins_data, sheets_saved=False, db_saved=db_saved, fng=fng)
        console.print("[green]API is working and saved to local DB! Set up Google Sheets to start tracking.[/green]\n")
    else:
        console.print("[red]API test failed. Check your internet.[/red]\n")


def test_telegram():
    """Test Telegram alerts."""
    display_banner()
    console.print("[bold yellow]TELEGRAM TEST[/bold yellow] - Sending test alert\n")

    telegram = TelegramAlert()
    if not telegram.enabled:
        console.print("[red]Telegram not configured![/red]")
        console.print("   Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env\n")
        return

    coins_data = fetch_prices()
    fng = fetch_fear_greed_index()

    if coins_data:
        now = get_ist_now()
        console.print(f"Sending {len(coins_data)} coin(s) one by one...\n")
        for i, coin in enumerate(coins_data):
            if i > 0:
                import time; time.sleep(1)
            coin_fng = fng if i == 0 else None
            sent = telegram.send_single_coin_update(
                coin,
                date_str=now.strftime("%Y-%m-%d"),
                time_str=now.strftime("%I:%M %p IST"),
                fng=coin_fng,
            )
            status = "Sent" if sent else "Failed"
            console.print(f"  {coin['name']} ({coin['symbol']}): {status}")

        # Portfolio
        if config.HOLDINGS:
            import time; time.sleep(1)
            telegram.send_portfolio_summary(
                coins_data,
                date_str=now.strftime("%Y-%m-%d"),
                time_str=now.strftime("%I:%M %p IST"),
            )
            console.print("  Portfolio Summary: Sent")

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
        ("Tether", "tether", "USDT"),
        ("Solana", "solana", "SOL"),
        ("Cardano", "cardano", "ADA"),
        ("XRP (Ripple)", "ripple", "XRP"),
        ("Dogecoin", "dogecoin", "DOGE"),
        ("TRON", "tron", "TRX"),
        ("Shiba Inu", "shiba-inu", "SHIB"),
        ("Pepe", "pepe", "PEPE"),
        ("Pi Network", "pi-network", "PI"),
        ("Polkadot", "polkadot", "DOT"),
        ("Polygon", "matic-network", "MATIC"),
        ("Avalanche", "avalanche-2", "AVAX"),
        ("Chainlink", "chainlink", "LINK"),
        ("Litecoin", "litecoin", "LTC"),
        ("BNB", "binancecoin", "BNB"),
        ("Sui", "sui", "SUI"),
        ("Uniswap", "uniswap", "UNI"),
        ("Toncoin", "the-open-network", "TON"),
    ]

    for name, cg_id, symbol in popular:
        table.add_row(name, cg_id, symbol)

    console.print(table)
    console.print("\n[bold]Current config:[/bold]")
    console.print(f"  COINS: {', '.join(config.COINS)}")
    if config.HOLDINGS:
        console.print(f"  HOLDINGS: {config.HOLDINGS}")
    if config.PRICE_TARGETS:
        console.print(f"  TARGETS: {config.PRICE_TARGETS}")
    console.print()


# --- Entry Point ---
if __name__ == "__main__":
    if "--test" in sys.argv:
        test_mode()
    elif "--test-telegram" in sys.argv:
        test_telegram()
    elif "--list-coins" in sys.argv:
        list_coins()
    else:
        run_tracker()
