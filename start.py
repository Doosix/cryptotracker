"""
Startup script for Coolify deployment.
Runs both the dashboard (web) and scheduler (cron) together.
"""
import os
import sys
import base64
import json
import threading


def setup_credentials():
    """Decode credentials from base64 env var."""
    creds_b64 = os.getenv("GOOGLE_CREDENTIALS_BASE64", "")

    if creds_b64:
        try:
            creds_json = base64.b64decode(creds_b64).decode("utf-8")
            json.loads(creds_json)  # validate
            with open("credentials.json", "w") as f:
                f.write(creds_json)
            print("[OK] credentials.json created from env var")
            return True
        except Exception as e:
            print(f"[ERROR] Failed to decode credentials: {e}")
            return False

    elif os.path.exists("credentials.json"):
        print("[OK] credentials.json found")
        return True

    else:
        print("[ERROR] No credentials! Set GOOGLE_CREDENTIALS_BASE64 in Coolify")
        return False


def setup_env():
    """Create .env from environment variables if needed."""
    if not os.path.exists(".env"):
        env_vars = [
            "SPREADSHEET_NAME", "WORKSHEET_NAME", "COINS",
            "COINGECKO_API_URL", "TIMEZONE", "ALERT_DROP_THRESHOLD",
            "ALERT_RISE_THRESHOLD", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID",
            "GOOGLE_SHEETS_CREDENTIALS_FILE", "HOLDINGS", "PRICE_TARGETS",
            "SCHEDULE_TIMES",
        ]
        lines = [f"{v}={os.getenv(v, '')}" for v in env_vars if os.getenv(v)]
        if lines:
            with open(".env", "w") as f:
                f.write("\n".join(lines) + "\n")
            print(f"[OK] .env created with {len(lines)} variables")


if __name__ == "__main__":
    print("=" * 40)
    print("  Crypto Tracker - Starting Up")
    print("=" * 40)

    setup_credentials()
    setup_env()

    # Start scheduler in background thread
    from scheduler import main as scheduler_main
    scheduler_thread = threading.Thread(target=scheduler_main, daemon=True)
    scheduler_thread.start()
    print("[OK] Scheduler started in background")

    # Start web dashboard (blocks main thread)
    port = int(os.getenv("PORT", 8080))
    print(f"[OK] Dashboard starting on port {port}")
    from dashboard import start_dashboard
    start_dashboard(port=port)
