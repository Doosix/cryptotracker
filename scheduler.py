"""
Scheduler for Coolify deployment.
Runs continuously and triggers the crypto tracker at configured times (IST).
Supports multiple daily schedule times.
"""
import time
import logging
from datetime import datetime, timezone, timedelta

import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

IST = timezone(timedelta(hours=5, minutes=30))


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
    schedule_str = ", ".join(f"{h:02d}:{m:02d}" for h, m in config.SCHEDULE_TIMES)

    logger.info("=" * 50)
    logger.info("Crypto Price Tracker - Scheduler Started")
    logger.info(f"Schedule: Daily at {schedule_str} IST")
    logger.info(f"Coins: {', '.join(config.COINS)}")
    logger.info(f"Current IST time: {get_ist_now().strftime('%Y-%m-%d %I:%M %p')}")
    logger.info("=" * 50)

    # Run once immediately on startup
    logger.info("Running initial fetch on startup...")
    run_once()

    # Track which (date, hour, minute) combos we've already run
    last_runs = set()
    last_runs.add((
        get_ist_now().date(),
        get_ist_now().hour,
        get_ist_now().minute
    ))

    while True:
        now = get_ist_now()
        current_key = (now.date(), now.hour, now.minute)
        
        is_scheduled_run = False
        
        # Check if set to HOURLY
        if len(config.SCHEDULE_TIMES) == 1 and config.SCHEDULE_TIMES[0] == (-1, -1):
            if now.minute == 0 and current_key not in last_runs:
                is_scheduled_run = True
        else:
            # Check if current time matches any specific schedule time
            for sched_hour, sched_minute in config.SCHEDULE_TIMES:
                if now.hour == sched_hour and now.minute == sched_minute and current_key not in last_runs:
                    is_scheduled_run = True
                    break

        if is_scheduled_run:
            logger.info(f"Scheduled run at {now.strftime('%I:%M %p IST')}")
            run_once()
            last_runs.add(current_key)

            # Clean old entries (keep only today's)
            last_runs = {k for k in last_runs if k[0] == now.date()}

        # Sleep for 30 seconds
        time.sleep(30)


if __name__ == "__main__":
    main()
