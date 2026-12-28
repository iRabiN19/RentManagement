"""Desktop app entry point. Run with: flet run (from apps/desktop)."""

import os
import sys
from pathlib import Path

DESKTOP_DIR = Path(__file__).resolve().parent
if str(DESKTOP_DIR) not in sys.path:
    sys.path.insert(0, str(DESKTOP_DIR))

import flet as ft  # noqa: E402

from src.backend_runner import start_backend_thread, wait_for_health  # noqa: E402
from src.config import api_base_url  # noqa: E402
from src.labels import label  # noqa: E402
from src.state import AppState  # noqa: E402
from src.views import start_app  # noqa: E402


def main(page: ft.Page):
    page.title = label("app.title")
    state = AppState(base_url=api_base_url())

    # In development the backend runs in its own terminal; the in-process
    # thread is only for the packaged app.
    if os.environ.get("RENTAPP_EXTERNAL_BACKEND") != "1":
        try:
            start_backend_thread()
            wait_for_health(state.base_url)
        except RuntimeError:
            pass  # start_app shows the "cannot reach the server" screen

    start_app(page, state)


if __name__ == "__main__":
    ft.run(main)
