"""Parse a QR deep link that opens GharBhada with pairing fields prefilled."""

from __future__ import annotations

import urllib.parse
from typing import Any


def _from_packed(value: str) -> dict[str, Any] | None:
    parts = [part.strip() for part in value.split(",")]
    if not parts or not parts[0]:
        return None
    return {
        "host": parts[0],
        "port": parts[1] if len(parts) > 1 and parts[1] else "8443",
        "code": parts[2] if len(parts) > 2 else "",
        "fingerprint": parts[3] if len(parts) > 3 and parts[3] else None,
    }


def parse_pair_link(value: str | None) -> dict[str, Any] | None:
    """Return host, port, code and fingerprint from a deep link, or None."""
    if not value:
        return None
    text = str(value).strip()
    parsed = urllib.parse.urlsplit(text)
    params = dict(urllib.parse.parse_qsl(parsed.query))
    if "p" in params:
        return _from_packed(params["p"])
    if "host" not in params:
        return None
    return {
        "host": params["host"],
        "port": params.get("port", "8443"),
        "code": params.get("code", ""),
        "fingerprint": params.get("fingerprint"),
    }