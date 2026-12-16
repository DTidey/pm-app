"""Round 4 (finding 7): the database guard that every measurement tool shares. Standard library
only, so the e2e runner (e2e/run_measure.py) uses the same rule as `python -m measure live`.

A URL must name its database in the path, so `PGDATABASE` or the role name cannot choose one.
Every database name in the URL (the path and a `dbname` query parameter) must be `pm_measure` or
`pm_measure_<suffix>`. So `pm_app_dev` and every other name fail before any connection.
"""

from __future__ import annotations

import re
import unicodedata
from urllib.parse import parse_qs, unquote, urlsplit

THROWAWAY_NAME = re.compile(r"pm_measure(_[a-z0-9]+)*")
NO_NAME = "the URL names no database, so PGDATABASE or the role name would choose it"
# The full FIX-02 size (06-delivery-and-acceptance, FIX-02, packet 046)
FIX02_SIZE = {
    "fix02 accounts": 350,
    "teams": 20,
    "projects": 500,
    "tasks": 50_000,
    "largest board tasks": 5_000,
}


def database_names(url: str) -> tuple[str, list[str]]:
    """The database name of the path, and every name of the URL (path and `dbname`)."""
    parts = urlsplit(url)
    path = unquote(parts.path.lstrip("/"))
    query = parse_qs(parts.query).get("dbname", [])
    return path, [name for name in [path, *query] if name]


def has_control_character(value: str) -> bool:
    """Round 5 (finding 3): a line break or another control character can add a line to an env
    file, for example a second PM_DATABASE_URL. Such a value is refused, never stripped."""
    return any(unicodedata.category(char) == "Cc" for char in value)


def refusal(url: str) -> str | None:
    """Why the URL is refused, or None for a throwaway measurement database."""
    if has_control_character(url):
        return "the URL holds a line break or another control character"
    path, names = database_names(url)
    if not path:
        return NO_NAME
    other = [name for name in names if not THROWAWAY_NAME.fullmatch(name)]
    if other:
        return f"not a throwaway measurement database (pm_measure...): {other}"
    return None
