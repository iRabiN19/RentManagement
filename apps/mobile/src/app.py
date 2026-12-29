"""App entry: route between welcome and diagnostics views."""

import flet as ft

from src.labels import label
from src.views.diagnostics_view import build_diagnostics_view
from src.views.welcome_view import build_welcome_view


def main(page: ft.Page) -> None:
    # Bundled Devanagari font so Nepali text does not show as boxes.
    page.fonts = {"NotoSansDevanagari": "fonts/NotoSansDevanagari-Regular.ttf"}
    page.theme = ft.Theme(font_family="NotoSansDevanagari")

    state = {"lang": "ne", "view": "welcome"}

    def show() -> None:
        page.title = label(state["lang"], "welcome.title")
        page.controls.clear()
        if state["view"] == "diagnostics":
            page.add(build_diagnostics_view(page, state, show))
        else:
            page.add(build_welcome_view(page, state, show))
        page.update()

    show()
