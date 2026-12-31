"""Parse a QR deep link that opens GharBhada with pairing fields prefilled."""

from __future__ import annotations

import urllib.parse
from typing import Any


def parse_pair_link(value: str | None) -> dict[str, Any] | None:
    """Return host, port, code and fingerprint from a deep link, or None."""
    if not value:
        return None
    text = str(value).strip()
    parsed = urllib.parse.urlsplit(text)
    query = parsed.query
    if not query and "?" in text:
        query = text.split("?", 1)[1]
    params = dict(urllib.parse.parse_qsl(query))
    if "host" not in params:
        return None
    path_part = (parsed.path or parsed.netloc or "").lower()
    scheme = (parsed.scheme or "").lower()
    if scheme != "gharbhadha" and "pair" not in path_part:
        return None
    return {
        "host": params["host"],
        "port": params.get("port", "8443"),
        "code": params.get("code", ""),
        "fingerprint": params.get("fingerprint") or params.get("fp"),
    }
