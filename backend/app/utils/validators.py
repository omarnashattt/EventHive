"""Small, dependency-free request validation helpers."""
import re
from datetime import datetime, timezone

from .errors import ValidationError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def require_json(payload):
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object")
    return payload


def clean_str(value, field, *, required=True, max_len=255, min_len=1):
    """Trim a string field and check its length. Returns None for absent optional fields."""
    if value is None or (isinstance(value, str) and value.strip() == ""):
        if required:
            raise ValidationError("Validation failed", {field: "This field is required"})
        return None
    if not isinstance(value, str):
        raise ValidationError("Validation failed", {field: "Must be a string"})
    value = value.strip()
    if len(value) < min_len:
        raise ValidationError("Validation failed", {field: f"Must be at least {min_len} characters"})
    if len(value) > max_len:
        raise ValidationError("Validation failed", {field: f"Must be at most {max_len} characters"})
    return value


def clean_email(value, field="email"):
    value = clean_str(value, field, max_len=255)
    value = value.lower()
    if not EMAIL_RE.match(value):
        raise ValidationError("Validation failed", {field: "Invalid email address"})
    return value


def parse_datetime(value, field, *, required=True):
    """Parse an ISO-8601 string into a naive UTC datetime (how we store it)."""
    if value in (None, ""):
        if required:
            raise ValidationError("Validation failed", {field: "This field is required"})
        return None
    if not isinstance(value, str):
        raise ValidationError("Validation failed", {field: "Must be an ISO-8601 date-time string"})
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValidationError("Validation failed", {field: "Must be an ISO-8601 date-time string"})
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def parse_positive_int(value, field, *, required=True, maximum=100000):
    if value is None:
        if required:
            raise ValidationError("Validation failed", {field: "This field is required"})
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError("Validation failed", {field: "Must be an integer"})
    if value < 1 or value > maximum:
        raise ValidationError("Validation failed", {field: f"Must be between 1 and {maximum}"})
    return value


def like_pattern(term: str) -> str:
    """Wrap a search term for LIKE, escaping the wildcard characters % and _."""
    term = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{term}%"
