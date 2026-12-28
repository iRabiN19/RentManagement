"""App entry: route between welcome and diagnostics views."""

import flet as ft

from src.labels import label
from src.views.welcome_view import build_welcome_view
from src.views.diagnostics_view import build_diagnostics_view


def main(page: ft.Page) -> None:
    page.title = "Rent"
    state = {"lang": "ne", "view": "welcome"}

    def show() -> None:
        page.controls.clear()
        if state["view"] == "diagnostics":
            page.add(build_diagnostics_view(page, state, show))
        else:
            page.add(build_welcome_view(page, state, show))
        page.update()

    show()