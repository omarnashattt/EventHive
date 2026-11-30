from datetime import datetime, timezone


def utcnow() -> datetime:
    """Naive UTC timestamp; all DATETIME columns are stored in UTC."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def iso(dt):
    """Serialize a stored naive-UTC datetime as ISO-8601 with a Z suffix."""
    return dt.isoformat(timespec="seconds") + "Z" if dt else None
