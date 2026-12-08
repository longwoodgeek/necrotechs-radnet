"""Text policy for message fields, separate from credentials and wire framing."""
import unicodedata

UNSAFE_CATEGORIES = frozenset(("Cc", "Cf", "Cs"))
# Bound raw field size before scanning or stripping. This is a field-service
# bound, not a transport receive-buffer limit.
RAW_FIELD_LIMIT = 16384


def bounded_text(value, name, limit):
    if not isinstance(value, str) or len(value) > RAW_FIELD_LIMIT:
        raise ValueError(f"{name} must be text within the raw input limit")
    # Check before stripping: a leading or trailing control is still unsafe.
    if any(unicodedata.category(ch) in UNSAFE_CATEGORIES and ch not in "\n\t"
           for ch in value):
        raise ValueError(f"{name} contains control characters")
    value = value.strip()
    if not value or len(value) > limit:
        raise ValueError(f"{name} must be 1..{limit} characters")
    return value


def display_text(value, limit=180):
    """Neutralize controls only; leave private-use and unassigned glyphs intact."""
    return "".join(" " if unicodedata.category(ch) in UNSAFE_CATEGORIES else ch
                   for ch in str(value)[:limit])
