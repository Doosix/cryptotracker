"""
Scheduler for Coolify deployment.
Runs continuously and triggers the crypto tracker at 9:00 AM IST daily.
"""
import time
import logging
from datetime import datetime, timezone, timedelta

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# IST Timezone
IST = timezone(timedelta(hours=5, minutes=30))

# Schedule time (9:00 AM IST)
SCHEDULE_HOUR = 9
SCHEDULE_MINUTE = 0


def get_ist_now():
    return datetime.now(IST)


def run_once():
    """Import and run the tracker."""
    try:
        from btc_tracker import run_tracker
        run_tracker()
    except Exception as e:
        logger.error(f"Tracker failed: {e}")


def main():
    logger.info("=" * 50)
    logger.info("Crypto Price Tracker - Scheduler Started")
    logger.info(f"Schedule: Daily at {SCHEDULE_HOUR:02d}:{SCHEDULE_MINUTE:02d} IST")
    logger.info(f"Current IST time: {get_ist_now().strftime('%Y-%m-%d %I:%M %p')}")
    logger.info("=" * 50)

    # Run once immediately on startup
    logger.info("Running initial fetch on startup...")
    run_once()

    last_run_date = get_ist_now().date()

    while True:
        now = get_ist_now()
        current_date = now.date()

        # Check if it's 9:00 AM and we haven't run today
        if (
            now.hour == SCHEDULE_HOUR
            and now.minute == SCHEDULE_MINUTE
            and current_date != last_run_date
        ):
            logger.info(f"Scheduled run triggered at {now.strftime('%I:%M %p IST')}")
            run_once()
            last_run_date = current_date

        # Sleep for 30 seconds to reduce CPU usage
        time.sleep(30)


if __name__ == "__main__":
    main()
