"""App entry: skeleton while starting, then route between welcome and diagnostics."""

import flet as ft

from src.labels import label
from src.storage import get_data_dir, read_language
from src.views.diagnostics_view import build_diagnostics_view
from src.views.glass import glass_background
from src.views.login_view import build_login_view
from src.views.skeleton_view import build_skeleton_view
from src.views.pairing_view import build_pairing_view
from src.deep_link import parse_pair_link
from src.views.welcome_view import build_welcome_view


def main(page: ft.Page) -> None:
    # Bundled Devanagari font so Nepali text does not show as boxes.
    page.fonts = {"NotoSansDevanagari": "fonts/NotoSansDevanagari-Regular.ttf"}
    # Dark text on the light glass background so labels stay readable.
    page.theme = ft.Theme(
        font_family="NotoSansDevanagari",
        color_scheme=ft.ColorScheme(
            primary="#0F766E",
            on_surface="#1F2937",
            surface="#FFFFFF",
        ),
    )
    page.title = label("ne", "welcome.title")

    state = {"lang": "ne", "view": "welcome"}

    def apply_deep_link(route: str | None) -> bool:
        params = parse_pair_link(route)
        if not params or not params.get("host"):
            return False
        state["pair_prefill"] = params
        state["pair_expected_fingerprint"] = params.get("fingerprint")
        state["view"] = "pair"
        return True

    def set_root(view: ft.Control) -> None:
        page.controls.clear()
        # Keep titles and the Back button clear of the status bar and cutouts.
        page.add(
            ft.SafeArea(content=glass_background(view), expand=True)
        )
        page.update()

    def show() -> None:
        page.title = label(state["lang"], "welcome.title")
        if state["view"] == "diagnostics":
            view = build_diagnostics_view(page, state, show)
        elif state["view"] == "pair":
            view = build_pairing_view(page, state, show)
        elif state["view"] == "login":
            view = build_login_view(page, state, show)
        else:
            view = build_welcome_view(page, state, show)
        set_root(view)

    async def start() -> None:
        try:
            data_dir = await get_data_dir()
            state["data_dir"] = data_dir
            state["lang"] = read_language(data_dir)
        except Exception:
            pass
        apply_deep_link(getattr(page, "route", None))
        show()

    def on_route_change(e) -> None:
        if apply_deep_link(getattr(e, "route", None)):
            show()

    page.on_route_change = on_route_change

    set_root(build_skeleton_view())
    page.run_task(start)
