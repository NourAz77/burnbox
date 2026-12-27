from datetime import UTC, datetime ,timedelta

from config import DEFAULT_EXPIRY_HOURS

def now() -> datetime:
    return datetime.now(UTC)
def deadline() -> datetime:
     return datetime.now(UTC)+timedelta(hours=DEFAULT_EXPIRY_HOURS)
