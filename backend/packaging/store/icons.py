"""Draw the icons of the Microsoft Store package. Usage: python icons.py <icon.png> <output folder>"""

import sys
from pathlib import Path

from PIL import Image

# Name -> width and height at 100 %.
_LOGOS = {"StoreLogo": 50, "Square44x44Logo": 44, "Square150x150Logo": 150}
_SCALES = (100, 200, 400)
# Exact sizes for the taskbar and the Start menu. "unplated" stands for no coloured square behind them.
_TARGET_SIZES = (16, 24, 32, 48, 256)
# Part of the medium tile that the icon fills.
_TILE_SHARE = 0.6


def _draw(icon: Image.Image, size: int, share: float = 1.0) -> Image.Image:
    """Return a square picture with the icon in the middle."""
    picture = Image.new("RGBA", (size, size))
    inner = round(size * share)
    small = icon.copy()
    small.thumbnail((inner, inner), Image.Resampling.LANCZOS)
    picture.paste(small, ((size - small.width) // 2, (size - small.height) // 2))
    return picture


def main() -> None:
    """Write the files."""
    icon = Image.open(sys.argv[1]).convert("RGBA")
    folder = Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    for name, size in _LOGOS.items():
        share = _TILE_SHARE if name == "Square150x150Logo" else 1.0
        for scale in _SCALES:
            _draw(icon, size * scale // 100, share).save(folder / f"{name}.scale-{scale}.png")
    for size in _TARGET_SIZES:
        for form in ("", "_altform-unplated"):
            _draw(icon, size).save(folder / f"Square44x44Logo.targetsize-{size}{form}.png")


if __name__ == "__main__":
    main()
