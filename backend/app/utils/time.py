"""Time utility functions."""
from datetime import datetime, timezone, timedelta

CST = timezone(timedelta(hours=8))


def now_utc() -> datetime:
    """Get current UTC datetime."""
    return datetime.now(timezone.utc)


def now_cst() -> datetime:
    """Get current CST (China Standard Time) datetime."""
    return datetime.now(CST)


def format_datetime(dt: datetime, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Format datetime to string."""
    return dt.astimezone(CST).strftime(fmt)


def parse_datetime(s: str) -> datetime | None:
    """Parse datetime string to datetime object."""
    for fmt in [
        "%Y-%m-%dT%H:%M:%S.%f%z",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S.%fZ",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
    ]:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None
