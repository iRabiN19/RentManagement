"""Glass-style panels and background for the mobile screens."""

import flet as ft

BRAND_TEAL = "#0F766E"
# Text colours on the light glass background (readable, not the faded default).
TEXT_DARK = "#1F2937"
TEXT_MUTED = "#4B5563"
TEXT_SUBTLE = "#6B7280"
GLASS_BG = ft.Colors.with_opacity(0.62, ft.Colors.WHITE)
GLASS_BORDER = ft.Colors.with_opacity(0.9, ft.Colors.WHITE)
GLASS_SHADOW = ft.BoxShadow(
    blur_radius=18,
    spread_radius=0,
    offset=ft.Offset(0, 6),
    color=ft.Colors.with_opacity(0.16, ft.Colors.BLACK),
)


def glass_background(content: ft.Control) -> ft.Control:
    """Soft teal and cream gradient behind the glass panels."""
    return ft.Container(
        expand=True,
        width=float("inf"),
        alignment=ft.Alignment.TOP_CENTER,
        padding=ft.Padding.all(16),
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=["#DDF3EF", "#F8F4EA", "#CDEBE6"],
        ),
        content=content,
    )


def glass_panel(
    content: ft.Control,
    *,
    radius: int = 24,
    padding: int = 16,
) -> ft.Container:
    """Frosted white panel: translucent fill, thin light border, soft shadow."""
    return ft.Container(
        content=content,
        padding=padding,
        border_radius=radius,
        bgcolor=GLASS_BG,
        border=ft.Border.all(1.5, GLASS_BORDER),
        shadow=GLASS_SHADOW,
    )
