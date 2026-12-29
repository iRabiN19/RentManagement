"""Draw the GharBhada app icon and splash logo into apps/mobile/assets.

Run from the repository root:
    .venv/Scripts/python.exe scripts/make_logo.py
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "apps" / "mobile" / "assets"
FONT = ASSETS / "fonts" / "NotoSansDevanagari-Regular.ttf"
TEAL = (15, 118, 110, 255)  # #0F766E
WHITE = (255, 255, 255, 255)


def _house_mark(size: int, body: tuple[int, int, int, int]) -> Image.Image:
    """White house with a teal 'gha' (घ) letter on a transparent canvas."""
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    s = size / 1024

    # Roof
    draw.polygon(
        [(512 * s, 170 * s), (150 * s, 520 * s), (874 * s, 520 * s)],
        fill=WHITE,
    )
    # Body
    draw.rounded_rectangle(
        [282 * s, 490 * s, 742 * s, 850 * s], radius=36 * s, fill=WHITE
    )
    # Letter "घ" (gha, as in Ghar) in the body colour
    font = ImageFont.truetype(str(FONT), int(250 * s))
    bbox = draw.textbbox((0, 0), "घ", font=font)
    x = 512 * s - (bbox[0] + bbox[2]) / 2
    y = 670 * s - (bbox[1] + bbox[3]) / 2
    draw.text((x, y), "घ", font=font, fill=body)
    return image


def make_icon() -> None:
    size = 1024
    # Vertical teal gradient for a little depth.
    icon = Image.new("RGBA", (size, size))
    draw = ImageDraw.Draw(icon)
    top = (15, 118, 110, 255)
    bottom = (8, 70, 66, 255)
    for y in range(size):
        t = y / (size - 1)
        r = int(top[0] + (bottom[0] - top[0]) * t)
        g = int(top[1] + (bottom[1] - top[1]) * t)
        b = int(top[2] + (bottom[2] - top[2]) * t)
        draw.line([(0, y), (size, y)], fill=(r, g, b, 255))
    # Larger house mark, centred.
    mark = _house_mark(size, (8, 70, 66, 255))
    # Scale the mark up a bit by drawing on a bigger canvas then pasting centred.
    icon.alpha_composite(mark)
    icon.save(ASSETS / "icon.png")


def make_splash() -> None:
    size = 512
    splash = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    mark = _house_mark(size, TEAL)
    splash.alpha_composite(mark)
    splash.save(ASSETS / "splash.png")


if __name__ == "__main__":
    make_icon()
    make_splash()
    print("Wrote", ASSETS / "icon.png")
    print("Wrote", ASSETS / "splash.png")
