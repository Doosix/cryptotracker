"""
Telegram Alert Manager - Sends individual crypto price alerts via Telegram Bot
Supports portfolio tracking, Fear & Greed Index, price targets, and weekly summaries.
"""
import time
import requests
from rich.console import Console

import config
from utils import format_inr, format_inr_short

console = Console()

TELEGRAM_API = "https://api.telegram.org/bot{token}"


class TelegramAlert:
    """Sends individual formatted crypto price alerts to Telegram."""

    def __init__(self):
        self.token = config.TELEGRAM_BOT_TOKEN
        self.chat_id = config.TELEGRAM_CHAT_ID
        self.enabled = bool(self.token and self.chat_id)

    def _send_message(self, text: str, parse_mode: str = "HTML", photo_url: str = None) -> bool:
        """Send a message or photo via Telegram Bot API."""
        if not self.enabled:
            return False

        if photo_url:
            url = f"{TELEGRAM_API.format(token=self.token)}/sendPhoto"
            payload = {
                "chat_id": self.chat_id,
                "photo": photo_url,
                "caption": text,
                "parse_mode": parse_mode,
            }
        else:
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
            return result.get("ok", False)
        except Exception as e:
            console.print(f"  [red]x[/red] Telegram error: {e}")
            return False

    def _generate_chart_url(self, coin: dict) -> str:
        """Generate a QuickChart URL for the coin's sparkline."""
        sparkline = coin.get("sparkline", [])
        if not sparkline:
            return None
            
        is_positive = coin.get("change_7d", coin["change_24h"]) >= 0
        color = "rgb(0,200,83)" if is_positive else "rgb(255,23,68)"
        bg_color = "rgba(0,200,83,0.1)" if is_positive else "rgba(255,23,68,0.1)"
        
        # Build minimal Chart.js config for QuickChart
        chart_config = {
            "type": "line",
            "data": {
                "labels": [""] * len(sparkline),
                "datasets": [{
                    "data": sparkline,
                    "borderColor": color,
                    "backgroundColor": bg_color,
                    "borderWidth": 3,
                    "fill": True,
                    "pointRadius": 0,
                }]
            },
            "options": {
                "legend": {"display": False},
                "scales": {
                    "xAxes": [{"display": False}],
                    "yAxes": [{"display": False}]
                },
                "layout": {"padding": 10},
            }
        }
        
        import json
        import urllib.parse
        config_str = json.dumps(chart_config)
        encoded_config = urllib.parse.quote(config_str)
        return f"https://quickchart.io/chart?w=600&h=200&c={encoded_config}&bkg=rgb(10,10,26)"

    def _change_arrow(self, change):
        """Get trend arrow for a change value."""
        if change >= 5:
            return "\U0001f680"  # rocket
        elif change >= 0:
            return "\u2197\ufe0f"  # up-right arrow
        elif change > -5:
            return "\u2198\ufe0f"  # down-right arrow
        else:
            return "\U0001f4c9"  # chart down

    def _change_emoji(self, change):
        """Get color circle for change."""
        return "\U0001f7e2" if change >= 0 else "\U0001f534"

    def send_single_coin_update(self, coin: dict, date_str: str, time_str: str,
                                 fng: dict = None) -> bool:
        """Send an individual update message for one coin with INR in Indian format."""
        change_24h = coin["change_24h"]
        change_7d = coin.get("change_7d", 0)
        change_30d = coin.get("change_30d", 0)

        # Holdings info
        holdings_qty = config.HOLDINGS.get(coin["symbol"], 0)
        holdings_value = holdings_qty * coin["price_inr"] if holdings_qty else 0

        # Build message
        lines = [
            f"\U0001fa99 <b>{coin['name']} ({coin['symbol']})</b>",
            f"\U0001f4c5 {date_str} \u2022 {time_str}",
            f"\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500",
            "",
            f"\U0001f4b0 <b>Price:</b>  <code>\u20b9{format_inr(coin['price_inr'])}</code>",
            "",
            f"{self._change_emoji(change_24h)} <b>24h:</b>  {self._change_arrow(change_24h)} <code>{change_24h:+.2f}%</code>",
            f"{self._change_emoji(change_7d)} <b>7d:</b>   {self._change_arrow(change_7d)} <code>{change_7d:+.2f}%</code>",
            f"{self._change_emoji(change_30d)} <b>30d:</b>  {self._change_arrow(change_30d)} <code>{change_30d:+.2f}%</code>",
            "",
            f"\U0001f4c8 <b>24h High:</b>  <code>\u20b9{format_inr(coin.get('high_24h_inr', 0))}</code>",
            f"\U0001f4c9 <b>24h Low:</b>   <code>\u20b9{format_inr(coin.get('low_24h_inr', 0))}</code>",
            "",
            f"\U0001f3e6 <b>MCap:</b>  <code>\u20b9{format_inr_short(coin.get('market_cap_inr', 0))}</code>",
            f"\U0001f4ca <b>Vol 24h:</b>  <code>\u20b9{format_inr_short(coin.get('volume_inr', 0))}</code>",
        ]

        # Add portfolio if user has holdings
        if holdings_qty > 0:
            lines.append("")
            lines.append(f"\U0001f4bc <b>Your Holdings:</b>")
            lines.append(f"   {holdings_qty} {coin['symbol']} = <code>\u20b9{format_inr(holdings_value)}</code>")
            
            # P&L calculation
            buy_price = config.BUY_PRICES.get(coin["symbol"], 0)
            if buy_price > 0:
                invested = holdings_qty * buy_price
                pnl = holdings_value - invested
                pnl_pct = (pnl / invested) * 100
                pnl_emoji = "🟢" if pnl >= 0 else "🔴"
                sign = "+" if pnl >= 0 else ""
                lines.append(f"   {pnl_emoji} Profit/Loss: <b>{sign}\u20b9{format_inr(abs(pnl))} ({sign}{pnl_pct:.2f}%)</b>")

        # Add Fear & Greed Index (only for first coin)
        if fng:
            val = fng["value"]
            if val <= 25:
                fng_emoji = "\U0001f628"  # fearful
            elif val <= 45:
                fng_emoji = "\U0001f610"  # neutral-ish
            elif val <= 55:
                fng_emoji = "\U0001f610"  # neutral
            elif val <= 75:
                fng_emoji = "\U0001f60a"  # happy
            else:
                fng_emoji = "\U0001f929"  # star-struck
            lines.append("")
            lines.append(f"{fng_emoji} <b>Fear & Greed:</b> {val}/100 ({fng['classification']})")

        lines.append("")
        lines.append("\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500")
        lines.append("\u2705 Saved to Google Sheets")

        photo_url = self._generate_chart_url(coin)
        return self._send_message("\n".join(lines), photo_url=photo_url)

    def send_portfolio_summary(self, coins_data: list, date_str: str, time_str: str) -> bool:
        """Send a portfolio value summary if user has holdings configured."""
        if not config.HOLDINGS:
            return False

        lines = [
            f"\U0001f4bc <b>Portfolio Summary</b>",
            f"\U0001f4c5 {date_str} \u2022 {time_str}",
            f"\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500",
            "",
        ]

        total_value = 0
        total_invest = 0
        
        for coin in coins_data:
            qty = config.HOLDINGS.get(coin["symbol"], 0)
            if qty > 0:
                value = qty * coin["price_inr"]
                total_value += value
                
                buy_price = config.BUY_PRICES.get(coin["symbol"], 0)
                if buy_price > 0:
                    total_invest += qty * buy_price
                    
                change = coin["change_24h"]
                lines.append(
                    f"{self._change_emoji(change)} <b>{coin['symbol']}:</b> "
                    f"{qty} x \u20b9{format_inr(coin['price_inr'])} = "
                    f"<code>\u20b9{format_inr(value)}</code>"
                )

        if total_value > 0:
            lines.append("")
            lines.append(f"\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500")
            lines.append(f"\U0001f4b0 <b>Total Value:</b>  <code>\u20b9{format_inr(total_value)}</code>")
            
            if total_invest > 0:
                pnl = total_value - total_invest
                pnl_pct = (pnl / total_invest) * 100
                pnl_emoji = "🟢" if pnl >= 0 else "🔴"
                sign = "+" if pnl >= 0 else ""
                lines.append(f"{pnl_emoji} <b>Total P&L:</b>  <code>{sign}\u20b9{format_inr(abs(pnl))} ({sign}{pnl_pct:.2f}%)</code>")

            return self._send_message("\n".join(lines))

        return False

    def send_price_target_alert(self, coin: dict) -> bool:
        """Send alert when a coin crosses its price target."""
        target = config.PRICE_TARGETS.get(coin["symbol"], 0)
        if not target:
            return False

        price = coin["price_inr"]
        if price >= target:
            message = (
                f"\U0001f3af <b>PRICE TARGET HIT!</b>\n"
                f"\U0001fa99 {coin['name']} ({coin['symbol']})\n\n"
                f"\U0001f4b0 <b>Price:</b>  <code>\u20b9{format_inr(price)}</code>\n"
                f"\U0001f3af <b>Target:</b>  <code>\u20b9{format_inr(target)}</code>\n\n"
                f"\u2705 Target reached!"
            )
            return self._send_message(message)

        return False

    def send_price_alert(self, coin: dict, alert_type: str) -> bool:
        """Send alert when a coin's 24h change crosses thresholds."""
        change = coin["change_24h"]
        name = coin["name"]
        symbol = coin["symbol"]

        if alert_type == "drop":
            message = (
                f"\U0001f6a8\U0001f534 <b>PRICE DROP ALERT!</b> \U0001f534\U0001f6a8\n"
                f"\U0001fa99 {name} ({symbol})\n\n"
                f"\U0001f4c9 Dropped <b>{change:.2f}%</b> in 24h!\n\n"
                f"\U0001f4b0 <b>Price:</b>  <code>\u20b9{format_inr(coin['price_inr'])}</code>\n"
                f"\U0001f4c9 <b>24h Low:</b>  <code>\u20b9{format_inr(coin.get('low_24h_inr', 0))}</code>\n\n"
                f"\u26a0\ufe0f Threshold: {config.ALERT_DROP_THRESHOLD}%\n"
                f"\U0001f4ca Actual: {change:+.2f}%"
            )
        elif alert_type == "rise":
            message = (
                f"\U0001f680\U0001f7e2 <b>PRICE SURGE ALERT!</b> \U0001f7e2\U0001f680\n"
                f"\U0001fa99 {name} ({symbol})\n\n"
                f"\U0001f4c8 Surged <b>+{change:.2f}%</b> in 24h!\n\n"
                f"\U0001f4b0 <b>Price:</b>  <code>\u20b9{format_inr(coin['price_inr'])}</code>\n"
                f"\U0001f4c8 <b>24h High:</b>  <code>\u20b9{format_inr(coin.get('high_24h_inr', 0))}</code>\n\n"
                f"\U0001f3af Threshold: +{config.ALERT_RISE_THRESHOLD}%\n"
                f"\U0001f4ca Actual: {change:+.2f}%"
            )
        else:
            return False

        return self._send_message(message)

    def send_periodic_summary(self, title: str, coins_data: list, date_str: str) -> bool:
        """Send a specialized summary (Weekly, Monthly, Quarterly, Biannual)."""
        if not coins_data:
            return False

        # Sort by 30-day change for monthly+ reports, otherwise 7-day
        sort_key = "change_30d" if "Month" in title else "change_7d"
        sorted_coins = sorted(coins_data, key=lambda c: c.get(sort_key, 0), reverse=True)

        lines = [
            f"\U0001f4ca <b>{title} Market Report</b>",
            f"\U0001f4c5 {date_str}",
            f"\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500",
            "",
            f"\U0001f3c6 <b>Top Performers ({sort_key.replace('change_', '')}):</b>",
            "",
        ]

        for i, coin in enumerate(sorted_coins):
            change = coin.get(sort_key, 0)
            medal = ["\U0001f947", "\U0001f948", "\U0001f949"]  # gold, silver, bronze
            prefix = medal[i] if i < 3 else f"  {i+1}."

            lines.append(
                f"{prefix} <b>{coin['symbol']}</b>: "
                f"\u20b9{format_inr(coin['price_inr'])} "
                f"({change:+.2f}%)"
            )

        # Portfolio value & P&L
        if config.HOLDINGS:
            total_value = 0
            total_invest = 0
            for c in coins_data:
                qty = config.HOLDINGS.get(c["symbol"], 0)
                if qty > 0:
                    total_value += qty * c["price_inr"]
                    buy_price = config.BUY_PRICES.get(c["symbol"], 0)
                    if buy_price > 0:
                        total_invest += qty * buy_price

            if total_value > 0:
                lines.extend([
                    "",
                    f"\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500",
                    f"\U0001f4bc <b>Portfolio Value:</b>  <code>\u20b9{format_inr(total_value)}</code>",
                ])
                if total_invest > 0:
                    pnl = total_value - total_invest
                    pnl_pct = (pnl / total_invest) * 100
                    pnl_emoji = "🟢" if pnl >= 0 else "🔴"
                    sign = "+" if pnl >= 0 else ""
                    lines.append(f"{pnl_emoji} <b>Total P&L:</b>  <code>{sign}\u20b9{format_inr(abs(pnl))} ({sign}{pnl_pct:.2f}%)</code>")

        return self._send_message("\n".join(lines))

    def check_and_send_alerts(self, coins_data: list, date_str: str, time_str: str,
                               fng: dict = None, is_daily: bool = False,
                               is_weekly: bool = False, is_monthly: bool = False,
                               is_quarterly: bool = False, is_biannual: bool = False) -> dict:
        """
        Processes alerts and specific periodic reports.
        """
        results = {
            "coin_updates": [],
            "price_alerts": [],
            "portfolio_sent": False,
            "reports_sent": [],
            "enabled": self.enabled,
        }

        if not self.enabled:
            return results

        # 1. Always check threshold alerts and target prices regardless of schedule
        for i, coin in enumerate(coins_data):
            # Check threshold alerts
            change = coin["change_24h"]
            if change <= config.ALERT_DROP_THRESHOLD:
                # Need to prevent duplicate spam, but for now we just send
                time.sleep(0.5)
                alert_sent = self.send_price_alert(coin, "drop")
                results["price_alerts"].append({"coin": coin["symbol"], "type": "drop", "sent": alert_sent})

            elif change >= config.ALERT_RISE_THRESHOLD:
                time.sleep(0.5)
                alert_sent = self.send_price_alert(coin, "rise")
                results["price_alerts"].append({"coin": coin["symbol"], "type": "rise", "sent": alert_sent})

            # Check price targets
            if coin["symbol"] in config.PRICE_TARGETS:
                self.send_price_target_alert(coin)

        # 2. Daily updates (To prevent 9 coin spam every hour, ONLY send individual coin cards and portfolio once a day)
        if is_daily:
            console.print("\n[cyan]Sending Daily Full Snapshot...[/cyan]")
            for i, coin in enumerate(coins_data):
                if i > 0: time.sleep(1)
                coin_fng = fng if i == 0 else None
                sent = self.send_single_coin_update(coin, date_str, time_str, fng=coin_fng)
                results["coin_updates"].append({"coin": coin["symbol"], "sent": sent})
                status = "[green]>[/green] Sent" if sent else "[red]x[/red] Failed"
                console.print(f"  {status}: {coin['name']} ({coin['symbol']})")

            # Daily portfolio
            if config.HOLDINGS:
                time.sleep(1)
                results["portfolio_sent"] = self.send_portfolio_summary(coins_data, date_str, time_str)

        # 3. Specialized Periodic Reports
        if is_weekly:
            time.sleep(1)
            if self.send_periodic_summary("Weekly", coins_data, date_str):
                results["reports_sent"].append("Weekly")
                console.print("  [green]>[/green] Sent: Weekly Report")
                
        if is_monthly:
            time.sleep(1)
            if self.send_periodic_summary("Monthly", coins_data, date_str):
                results["reports_sent"].append("Monthly")
                console.print("  [green]>[/green] Sent: Monthly Report")

        if is_quarterly:
            time.sleep(1)
            if self.send_periodic_summary("3-Month (Quarterly)", coins_data, date_str):
                results["reports_sent"].append("Quarterly")
                console.print("  [green]>[/green] Sent: 3-Month Report")

        if is_biannual:
            time.sleep(1)
            if self.send_periodic_summary("6-Month (Biannual)", coins_data, date_str):
                results["reports_sent"].append("Biannual")
                console.print("  [green]>[/green] Sent: 6-Month Report")

        return results
