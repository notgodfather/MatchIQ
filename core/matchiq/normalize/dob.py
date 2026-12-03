from __future__ import annotations

import re
from datetime import UTC, datetime

from .utils import clean_string

_DAYFIRST_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%Y%m%d",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%d.%m.%Y",
    "%d %m %Y",
    "%d-%b-%Y",
    "%d %b %Y",
)

_MONTHFIRST_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%Y%m%d",
    "%m-%d-%Y",
    "%m/%d/%Y",
    "%m.%d.%Y",
)


def normalize_dob(dob: str | None, dayfirst: bool = True) -> str | None:
    """Parse common date-of-birth formats into ISO YYYY-MM-DD."""
    s = clean_string(dob, keep_punct="-/.")
    if not s:
        return None

    # Handle float-like CSV values e.g. '19900512.0'
    s = re.sub(r"\.0$", "", s)

    formats = _DAYFIRST_FORMATS if dayfirst else _MONTHFIRST_FORMATS
    for fmt in formats:
        try:
            dt = datetime.strptime(s, fmt).replace(tzinfo=UTC)
            if 1900 <= dt.year <= 2100:
                return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None
