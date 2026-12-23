"""
utils/sql_utils.py
------------------
Helpers for safely sanitizing and quoting PostgreSQL identifiers.
"""
from __future__ import annotations

import re

_SIMPLE_IDENT_RE = re.compile(r"^[a-z_][a-z0-9_]*$")
_RESERVED_WORDS = frozenset({
    "all", "analyse", "analyze", "and", "any", "array", "as", "asc",
    "between", "binary", "both", "case", "cast", "check", "collate",
    "column", "constraint", "create", "cross", "current_date",
    "current_time", "current_timestamp", "current_user", "default",
    "deferrable", "desc", "distinct", "do", "else", "end", "except",
    "false", "for", "foreign", "from", "grant", "group", "having",
    "in", "initially", "intersect", "into", "is", "isnull", "join",
    "leading", "left", "like", "limit", "localtime", "localtimestamp",
    "natural", "not", "notnull", "null", "offset", "on", "only", "or",
    "order", "outer", "overlaps", "placing", "primary", "references",
    "returning", "right", "select", "session_user", "similar", "some",
    "symmetric", "table", "then", "to", "trailing", "true", "union",
    "unique", "user", "using", "values", "variadic", "when", "where",
    "window", "with",
})


def quote_ident(name: str) -> str:
    """
    Quote a PostgreSQL identifier when it contains uppercase characters,
    spaces, punctuation, embedded quotes, or matches a reserved keyword.
    """
    ident = str(name)
    if _SIMPLE_IDENT_RE.match(ident) and ident not in _RESERVED_WORDS:
        return ident
    escaped = ident.replace('"', '""')
    return f'"{escaped}"'


def qualified_table(schema: str, table_name: str, suffix: str = "") -> str:
    """Return a safely quoted schema.table reference with an optional suffix."""
    full_table = f"{table_name}{suffix}"
    return f"{quote_ident(schema)}.{quote_ident(full_table)}"


def sanitize_table_name(raw_name: str) -> str:
    """Normalize a raw filename or user input into a clean snake_case table name."""
    name = raw_name.strip().lower()
    if name.endswith(".csv"):
        name = name[:-4]
    name = re.sub(r"[^a-z0-9]+", "_", name)
    name = re.sub(r"_+", "_", name).strip("_")
    if not name:
        return "dataset"
    if name[0].isdigit():
        name = f"t_{name}"
    return name
