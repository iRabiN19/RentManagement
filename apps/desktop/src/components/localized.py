"""Controls that keep their translated text when the language changes."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import flet as ft

from src.labels import label


def bind_render(control: Any, attr: str, render: Callable[[], str]) -> Any:
    """Set an attribute from render() and refresh it again later."""
    setattr(control, attr, render())
    control._label_render = (attr, render)
    return control


def _render(key: str | None, params: dict[str, Any] | None, render: Callable[[], str] | None):
    if render is not None:
        return render
    return lambda: label(str(key), **(params or {}))


def loc_text(
    key: str | None = None,
    *,
    params: dict[str, Any] | None = None,
    render: Callable[[], str] | None = None,
    **kwargs: Any,
) -> ft.Text:
    control = ft.Text(**kwargs)
    return bind_render(control, "value", _render(key, params, render))


def loc_text_button(
    key: str | None = None,
    *,
    params: dict[str, Any] | None = None,
    render: Callable[[], str] | None = None,
    **kwargs: Any,
) -> ft.TextButton:
    control = ft.TextButton(**kwargs)
    return bind_render(control, "content", _render(key, params, render))


def loc_button(
    key: str | None = None,
    *,
    params: dict[str, Any] | None = None,
    render: Callable[[], str] | None = None,
    **kwargs: Any,
) -> ft.Button:
    control = ft.Button(**kwargs)
    return bind_render(control, "content", _render(key, params, render))


def loc_field(
    key: str,
    *,
    params: dict[str, Any] | None = None,
    **kwargs: Any,
) -> ft.TextField:
    control = ft.TextField(**kwargs)
    return bind_render(control, "label", _render(key, params, None))


def loc_dropdown(
    key: str,
    *,
    params: dict[str, Any] | None = None,
    **kwargs: Any,
) -> ft.Dropdown:
    control = ft.Dropdown(**kwargs)
    return bind_render(control, "label", _render(key, params, None))


def loc_checkbox(
    key: str | None = None,
    *,
    params: dict[str, Any] | None = None,
    render: Callable[[], str] | None = None,
    **kwargs: Any,
) -> ft.Checkbox:
    control = ft.Checkbox(**kwargs)
    return bind_render(control, "label", _render(key, params, render))


def _children(control: Any):
    for attr in ("controls", "actions"):
        items = getattr(control, attr, None)
        if isinstance(items, (list, tuple)):
            for item in items:
                if isinstance(item, ft.Control):
                    yield item
    for attr in ("content", "title", "leading", "trailing", "header", "footer"):
        child = getattr(control, attr, None)
        if isinstance(child, ft.Control):
            yield child


def refresh_control_labels(root: Any) -> None:
    """Update every bound label in root and its children."""
    seen: set[int] = set()

    def visit(control: Any) -> None:
        if id(control) in seen:
            return
        seen.add(id(control))
        binding = getattr(control, "_label_render", None)
        if binding is not None:
            attr, render = binding
            setattr(control, attr, render())
        for child in _children(control):
            visit(child)

    visit(root)


def _open_dialogs(page: Any) -> list[Any]:
    stack = getattr(page, "_dialogs", None)
    controls = getattr(stack, "controls", None)
    if isinstance(controls, (list, tuple)):
        return [dialog for dialog in controls if getattr(dialog, "open", False)]
    dialogs = getattr(page, "dialogs", None)
    if isinstance(dialogs, list):
        return [dialog for dialog in dialogs if getattr(dialog, "open", True)]
    dialog = getattr(page, "dialog", None)
    return [dialog] if dialog is not None else []


def refresh_open_dialog_labels(page: Any) -> None:
    """Update labels on every open dialog without closing it or losing input."""
    for dialog in _open_dialogs(page):
        refresh_control_labels(dialog)
