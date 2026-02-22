"""
Google Sheets Manager - One worksheet per coin with conditional formatting.
"""
import gspread
from google.oauth2.service_account import Credentials
from rich.console import Console

import config

console = Console()

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

COIN_HEADERS = config.SHEET_HEADERS


class SheetsManager:
    """Manages Google Sheets operations - one worksheet per coin."""

    def __init__(self):
        self.client = None
        self.spreadsheet = None
        self.worksheets = {}

    def authenticate(self):
        """Authenticate with Google Sheets using service account credentials."""
        try:
            creds = Credentials.from_service_account_file(
                config.CREDENTIALS_FILE, scopes=SCOPES
            )
            self.client = gspread.authorize(creds)
            console.print("  [green]>[/green] Google Sheets authenticated")
            return True
        except FileNotFoundError:
            console.print(
                f"  [red]x[/red] Credentials file not found: [bold]{config.CREDENTIALS_FILE}[/bold]"
            )
            return False
        except Exception as e:
            console.print(f"  [red]x[/red] Authentication failed: {e}")
            return False

    def get_or_create_spreadsheet(self):
        """Get existing spreadsheet or create a new one."""
        try:
            self.spreadsheet = self.client.open(config.SPREADSHEET_NAME)
            console.print(
                f"  [green]>[/green] Found spreadsheet: [bold]{config.SPREADSHEET_NAME}[/bold]"
            )
        except gspread.SpreadsheetNotFound:
            self.spreadsheet = self.client.create(config.SPREADSHEET_NAME)
            console.print(
                f"  [green]>[/green] Created spreadsheet: [bold]{config.SPREADSHEET_NAME}[/bold]"
            )

        return self.spreadsheet

    def get_or_create_coin_worksheet(self, coin_name: str, coin_symbol: str):
        """Get or create a worksheet tab for a specific coin."""
        tab_name = coin_symbol.upper()

        try:
            worksheet = self.spreadsheet.worksheet(tab_name)
        except gspread.WorksheetNotFound:
            worksheet = self.spreadsheet.add_worksheet(
                title=tab_name, rows=2000, cols=len(COIN_HEADERS)
            )
            worksheet.append_row(COIN_HEADERS)

            # Format headers
            try:
                worksheet.format("1:1", {
                    "backgroundColor": {"red": 0.95, "green": 0.77, "blue": 0.06},
                    "textFormat": {"bold": True, "fontSize": 11},
                    "horizontalAlignment": "CENTER",
                })
                worksheet.columns_auto_resize(0, len(COIN_HEADERS))
            except Exception:
                pass

            console.print(f"  [green]>[/green] Created tab: [bold]{tab_name}[/bold]")

        self.worksheets[coin_symbol] = worksheet
        return worksheet

    def save_coin_data(self, coin_symbol: str, row_data: list) -> bool:
        """Save a row of data to a specific coin's worksheet."""
        worksheet = self.worksheets.get(coin_symbol)
        if not worksheet:
            return False

        try:
            worksheet.append_row(row_data, value_input_option="USER_ENTERED")
            return True
        except Exception as e:
            console.print(f"  [red]x[/red] Failed to save {coin_symbol}: {e}")
            return False

    def save_all_coins(self, coins_rows: list[dict]) -> bool:
        """Save data for all coins to their respective worksheets."""
        success_count = 0
        for coin in coins_rows:
            if self.save_coin_data(coin["symbol"], coin["row"]):
                success_count += 1

        total = len(coins_rows)
        console.print(f"  [green]>[/green] Saved {success_count}/{total} coin(s) to Google Sheets")
        return success_count == total

    def setup(self, coins_data: list = None):
        """Full setup: authenticate -> get spreadsheet -> create tabs."""
        if not self.authenticate():
            return False
        self.get_or_create_spreadsheet()

        if coins_data:
            for coin in coins_data:
                self.get_or_create_coin_worksheet(coin["name"], coin["symbol"])

        return True
