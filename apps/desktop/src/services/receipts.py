"""Save receipt PDFs and open them with the system viewer."""

from __future__ import annotations

import os
import re
import webbrowser
from pathlib import Path

from src.config import app_data_dir


def receipt_path(receipt_no: str, duplicate: bool = False) -> Path:
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", receipt_no or "receipt")
    suffix = "_duplicate" if duplicate else ""
    path = app_data_dir() / "receipts" / f"{safe}{suffix}.pdf"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def save_receipt_pdf(
    client,
    payment_id: int,
    receipt_no: str,
    *,
    lang: str = "ne",
    duplicate: bool = False,
) -> Path:
    data = client.get_receipt_pdf(payment_id, lang=lang, duplicate=duplicate)
    path = receipt_path(receipt_no, duplicate)
    path.write_bytes(data)
    return path


def open_file(path: Path) -> bool:
    """Open a saved file with the default viewer; return False when opening fails."""
    try:
        if hasattr(os, "startfile"):
            os.startfile(str(path))
        else:
            webbrowser.open(path.as_uri())
        return True
    except Exception:
        return False
