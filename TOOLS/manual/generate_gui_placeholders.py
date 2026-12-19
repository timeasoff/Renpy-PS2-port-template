#!/usr/bin/env python3
"""Create only the three required project-specific GUI assets if absent."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw

DEFAULT_OUT = Path(__file__).resolve().parents[2] / "RENPY_GAME/game/gui"
FILES = ("main_menu.webp", "game_menu.webp", "window_icon.png")


def create(name):
    if name == "window_icon.png":
        icon = Image.new("RGBA", (256, 256))
        draw = ImageDraw.Draw(icon)
        draw.rounded_rectangle((8, 8, 248, 248), radius=48, fill="#3874a3")
        # Open book.
        for x in (44, 134):
            draw.rounded_rectangle((x, 65, x + 78, 191), radius=7, fill="#fffaf4")
        return icon
    return Image.new("RGB", (1920, 1080), "#faf8f4")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="GUI root")
    folder = parser.parse_args().out / "project_specific"
    folder.mkdir(parents=True, exist_ok=True)
    created = 0
    for name in FILES:
        path = folder / name
        if path.is_file():
            continue
        with path.open("xb") as stream:
            create(name).save(stream, format="PNG" if name.endswith(".png") else "WEBP",
                              lossless=True)
        created += 1
    print(f"GUI: created={created} preserved={len(FILES) - created} dir={folder}")


if __name__ == "__main__":
    main()
