"""
Utility functions for Crypto Price Tracker
"""
import time
import functools
import logging

logger = logging.getLogger(__name__)


def format_inr(number) -> str:
    """
    Format a number in Indian numbering system (lakhs, crores).
    Example: 6185000 -> 61,85,000
             1350000000000 -> 13,50,00,00,00,000
    """
    if number is None:
        return "0"

    # Handle negative numbers
    negative = number < 0
    number = abs(number)

    # Handle decimal numbers
    if isinstance(number, float):
        integer_part = int(number)
        decimal_part = f".{int(round((number - integer_part) * 100)):02d}"
    else:
        integer_part = int(number)
        decimal_part = ""

    # Convert to string
    s = str(integer_part)

    # Indian grouping: last 3 digits, then groups of 2
    if len(s) <= 3:
        result = s
    else:
        # Last 3 digits
        last3 = s[-3:]
        remaining = s[:-3]

        # Group remaining in pairs of 2 from right
        groups = []
        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]

        result = ",".join(groups) + "," + last3

    prefix = "-" if negative else ""
    return f"{prefix}{result}{decimal_part}"


def format_inr_short(number) -> str:
    """
    Format large INR numbers in short form (L = Lakh, Cr = Crore).
    Example: 6185000 -> 61.85L
             1350000000000 -> 13.5L Cr
    """
    if number is None:
        return "0"

    negative = number < 0
    number = abs(number)
    prefix = "-" if negative else ""

    if number >= 1_00_00_00_00_000:  # 1 Lakh Crore+
        return f"{prefix}{number / 1_00_00_00_00_000:.1f}L Cr"
    elif number >= 1_00_00_000:  # 1 Crore+
        return f"{prefix}{number / 1_00_00_000:.2f} Cr"
    elif number >= 1_00_000:  # 1 Lakh+
        return f"{prefix}{number / 1_00_000:.2f}L"
    elif number >= 1_000:
        return f"{prefix}{number / 1_000:.1f}K"
    else:
        return f"{prefix}{number:,.2f}"


def retry(max_retries=3, delay=5, backoff=2):
    """
    Retry decorator with exponential backoff.
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            retries = 0
            current_delay = delay
            while retries < max_retries:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    retries += 1
                    if retries == max_retries:
                        logger.error(f"{func.__name__} failed after {max_retries} retries: {e}")
                        raise
                    logger.warning(
                        f"{func.__name__} failed (attempt {retries}/{max_retries}), "
                        f"retrying in {current_delay}s: {e}"
                    )
                    time.sleep(current_delay)
                    current_delay *= backoff
            return None
        return wrapper
    return decorator
