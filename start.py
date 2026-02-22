"""
Startup script for Coolify deployment.
Handles decoding credentials from environment variable.
"""
import os
import sys
import base64
import json


def setup_credentials():
    """
    If GOOGLE_CREDENTIALS_BASE64 env var is set, decode it and
    write to credentials.json file.
    """
    creds_b64 = os.getenv("GOOGLE_CREDENTIALS_BASE64", "")

    if creds_b64:
        try:
            creds_json = base64.b64decode(creds_b64).decode("utf-8")
            # Validate it's valid JSON
            json.loads(creds_json)

            with open("credentials.json", "w") as f:
                f.write(creds_json)

            print("[OK] credentials.json created from GOOGLE_CREDENTIALS_BASE64")
            return True
        except Exception as e:
            print(f"[ERROR] Failed to decode credentials: {e}")
            return False

    elif os.path.exists("credentials.json"):
        print("[OK] credentials.json found in filesystem")
        return True

    else:
        print("[ERROR] No credentials found!")
        print("  Set GOOGLE_CREDENTIALS_BASE64 env var in Coolify")
        print("  or mount credentials.json as a volume")
        return False


def setup_env():
    """
    Create .env file from environment variables if it doesn't exist.
    Coolify sets env vars directly, so we create .env from them.
    """
    if not os.path.exists(".env"):
        env_vars = [
            "SPREADSHEET_NAME",
            "WORKSHEET_NAME",
            "COINS",
            "COINGECKO_API_URL",
            "TIMEZONE",
            "ALERT_DROP_THRESHOLD",
            "ALERT_RISE_THRESHOLD",
            "TELEGRAM_BOT_TOKEN",
            "TELEGRAM_CHAT_ID",
            "GOOGLE_SHEETS_CREDENTIALS_FILE",
        ]

        lines = []
        for var in env_vars:
            val = os.getenv(var, "")
            if val:
                lines.append(f"{var}={val}")

        if lines:
            with open(".env", "w") as f:
                f.write("\n".join(lines) + "\n")
            print(f"[OK] .env created with {len(lines)} variables")


if __name__ == "__main__":
    print("=" * 40)
    print("  Crypto Tracker - Coolify Setup")
    print("=" * 40)

    setup_credentials()
    setup_env()

    # Start the scheduler
    from scheduler import main
    main()
