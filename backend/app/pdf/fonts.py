"""Embedded font and text shaping helpers for PDF output."""

from functools import lru_cache
from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FONT_PATH = (
    Path(__file__).resolve().parents[2] / "assets" / "fonts" / "NotoSansDevanagari-Regular.ttf"
)
FONT_NAME = "NotoSansDevanagari"


@lru_cache(maxsize=1)
def register_font() -> str:
    """Register the bundled Noto Sans Devanagari font and return its name."""
    if FONT_NAME not in pdfmetrics.getRegisteredFontNames():
        if not FONT_PATH.is_file():
            raise RuntimeError(f"Receipt font is missing: {FONT_PATH}")
        pdfmetrics.registerFont(TTFont(FONT_NAME, str(FONT_PATH)))
    return FONT_NAME
