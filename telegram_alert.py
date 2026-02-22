"""
Telegram Alert Manager - Sends individual crypto price alerts via Telegram Bot
"""
import time
import requests
from rich.console import Console

import config

console = Console()

TELEGRAM_API = "https://api.telegram.org/bot{token}"


class TelegramAlert:
    """Sends individual formatted crypto price alerts to Telegram."""

    def __init__(self):
        self.token = config.TELEGRAM_BOT_TOKEN
        self.chat_id = config.TELEGRAM_CHAT_ID
        self.enabled = bool(self.token and self.chat_id)

    def _send_message(self, text: str, parse_mode: str = "HTML") -> bool:
        """Send a message via Telegram Bot API."""
        if not self.enabled:
            console.print("  [dim]Telegram alerts disabled (no token/chat_id)[/dim]")
            return False

        url = f"{TELEGRAM_API.format(token=self.token)}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": parse_mode,
            "disable_web_page_preview": True,
        }

        try:
            response = requests.post(url, json=payload, timeout=15)
            response.raise_for_status()
            result = response.json()

            if result.get("ok"):
                return True
            else:
                console.print(f"  [red]x[/red] Telegram error: {result.get('description')}")
                return False

        except requests.exceptions.Timeout:
            console.print("  [red]x[/red] Telegram request timed out")
            return False
        except requests.exceptions.ConnectionError:
            console.print("  [red]x[/red] No internet for Telegram")
            return False
        except Exception as e:
            console.print(f"  [red]x[/red] Telegram error: {e}")
            return False

    def _fmt(self, num) -> str:
        """Format numbers with commas."""
        if isinstance(num, float):
            return f"{num:,.2f}"
        return f"{num:,}"

    def _get_coin_emoji(self, symbol: str) -> str:
        """Get an emoji/icon for common coins."""
        icons = {
            "BTC": "BTC",
            "ETH": "ETH",
            "SOL": "SOL",
            "ADA": "ADA",
            "XRP": "XRP",
            "DOGE": "DOGE",
            "DOT": "DOT",
            "MATIC": "MATIC",
            "AVAX": "AVAX",
            "LINK": "LINK",
            "LTC": "LTC",
            "BNB": "BNB",
            "TRX": "TRX",
            "SUI": "SUI",
            "SHIB": "SHIB",
            "TON": "TON",
            "UNI": "UNI",
        }
        return icons.get(symbol, symbol)

    def send_single_coin_update(self, coin: dict, date_str: str, time_str: str) -> bool:
        """Send an individual update message for one coin with emojis and INR values."""
        change = coin["change_24h"]
        trend_emoji = "\U0001f7e2" if change >= 0 else "\U0001f534"  # green/red circle
        arrow = "\u2197\ufe0f" if change >= 0 else "\u2198\ufe0f"  # arrows
        trend_sign = "+" if change >= 0 else ""

        message = (
            f"\U0001fa99 <b>{coin['name']} ({coin['symbol']})</b>\n"
            f"\U0001f4c5 {date_str} \u2022 {time_str}\n"
            f"\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\n\n"

            f"\U0001f4b0 <b>Price:</b>  <code>\u20b9{self._fmt(coin['price_inr'])}</code>\n\n"

            f"{trend_emoji} <b>24h Change:</b>  {arrow} <code>{trend_sign}{change:.2f}%</code>\n\n"

            f"\U0001f4c8 <b>24h High:</b>  <code>\u20b9{self._fmt(coin.get('high_24h_inr', 0))}</code>\n"
            f"\U0001f4c9 <b>24h Low:</b>   <code>\u20b9{self._fmt(coin.get('low_24h_inr', 0))}</code>\n\n"

            f"\U0001f3e6 <b>Market Cap:</b>  <code>\u20b9{self._fmt(coin.get('market_cap_inr', 0))}</code>\n"
            f"\U0001f4ca <b>Volume 24h:</b>  <code>\u20b9{self._fmt(coin.get('volume_inr', 0))}</code>\n\n"

            f"\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\n"
            f"\u2705 Saved to Google Sheets"
        )

        return self._send_message(message)

    def send_price_alert(self, coin: dict, alert_type: str) -> bool:
        """Send a special alert when a coin price crosses thresholds."""
        change = coin["change_24h"]
        name = coin["name"]
        symbol = coin["symbol"]

        if alert_type == "drop":
            message = (
                f"\U0001f6a8\U0001f534 <b>PRICE DROP ALERT!</b> \U0001f534\U0001f6a8\n"
                f"\U0001fa99 {name} ({symbol})\n\n"
                f"\U0001f4c9 Dropped <b>{change:.2f}%</b> in 24h!\n\n"
                f"\U0001f4b0 <b>Price:</b>  <code>\u20b9{self._fmt(coin['price_inr'])}</code>\n"
                f"\U0001f4c9 <b>24h Low:</b>  <code>\u20b9{self._fmt(coin.get('low_24h_inr', 0))}</code>\n\n"
                f"\u26a0\ufe0f Threshold: {config.ALERT_DROP_THRESHOLD}%\n"
                f"\U0001f4ca Actual: {change:+.2f}%"
            )
        elif alert_type == "rise":
            message = (
                f"\U0001f680\U0001f7e2 <b>PRICE SURGE ALERT!</b> \U0001f7e2\U0001f680\n"
                f"\U0001fa99 {name} ({symbol})\n\n"
                f"\U0001f4c8 Surged <b>+{change:.2f}%</b> in 24h!\n\n"
                f"\U0001f4b0 <b>Price:</b>  <code>\u20b9{self._fmt(coin['price_inr'])}</code>\n"
                f"\U0001f4c8 <b>24h High:</b>  <code>\u20b9{self._fmt(coin.get('high_24h_inr', 0))}</code>\n\n"
                f"\U0001f3af Threshold: +{config.ALERT_RISE_THRESHOLD}%\n"
                f"\U0001f4ca Actual: {change:+.2f}%"
            )
        else:
            return False

        return self._send_message(message)

    def check_and_send_alerts(self, coins_data: list, date_str: str, time_str: str) -> dict:
        """
        Send individual messages for each coin, one by one.
        Also checks thresholds and sends price alerts.

        Returns dict with status of all alerts sent.
        """
        results = {
            "coin_updates": [],
            "price_alerts": [],
            "enabled": self.enabled,
        }

        if not self.enabled:
            return results

        # Send individual message for each coin, one by one
        for i, coin in enumerate(coins_data):
            # Small delay between messages to avoid Telegram rate limits
            if i > 0:
                time.sleep(1)

            sent = self.send_single_coin_update(coin, date_str, time_str)
            results["coin_updates"].append({
                "coin": coin["symbol"],
                "sent": sent,
            })

            status = "[green]>[/green] Sent" if sent else "[red]x[/red] Failed"
            console.print(f"  {status}: {coin['name']} ({coin['symbol']})")

            # Check for threshold alerts
            change = coin["change_24h"]

            if change <= config.ALERT_DROP_THRESHOLD:
                time.sleep(0.5)
                console.print(
                    f"  [red]![/red] {coin['symbol']} dropped {change:+.2f}% "
                    f"(threshold: {config.ALERT_DROP_THRESHOLD}%)"
                )
                alert_sent = self.send_price_alert(coin, "drop")
                results["price_alerts"].append({
                    "coin": coin["symbol"], "type": "drop", "sent": alert_sent
                })

            elif change >= config.ALERT_RISE_THRESHOLD:
                time.sleep(0.5)
                console.print(
                    f"  [green]![/green] {coin['symbol']} surged {change:+.2f}% "
                    f"(threshold: +{config.ALERT_RISE_THRESHOLD}%)"
                )
                alert_sent = self.send_price_alert(coin, "rise")
                results["price_alerts"].append({
                    "coin": coin["symbol"], "type": "rise", "sent": alert_sent
                })

        return results
