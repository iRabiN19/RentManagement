"""Small in-memory state object shared by the views. The token is never written to disk."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class AppState:
    base_url: str
    token: str | None = None
    user: dict[str, Any] | None = None
    settings: dict[str, Any] | None = None
    health: dict[str, Any] | None = None
    current_view: str = "login"

    def set_session(self, token: str, user: dict[str, Any]) -> None:
        self.token = token
        self.user = user

    def clear_session(self) -> None:
        self.token = None
        self.user = None
        self.settings = None

    @property
    def display_name(self) -> str:
        return str((self.user or {}).get("display_name", ""))
