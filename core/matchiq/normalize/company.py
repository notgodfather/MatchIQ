from pathlib import Path

import yaml

from .utils import clean_string

SUFFIXES_PATH = Path(__file__).parent / "resources" / "company_suffixes.yaml"


def _load_suffixes() -> set[str]:
    if SUFFIXES_PATH.exists():
        with open(SUFFIXES_PATH, "r") as f:
            return set(yaml.safe_load(f) or [])
    return set()


COMPANY_SUFFIXES = _load_suffixes()


def normalize_company(company: str | None) -> str | None:
    """Normalize company names by stripping legal suffixes and '&'/'and' noise."""
    s = clean_string(company, keep_punct="&")
    if not s:
        return None

    s = s.replace("&", " ")
    tokens = [t for t in s.split() if t not in COMPANY_SUFFIXES and t != "and"]
    if not tokens:
        return None
    return " ".join(tokens)
