#!/usr/bin/env python3
"""Create only the three required project-specific GUI assets if absent."""
import argparse
from io import BytesIO
from pathlib import Path
import sys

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
    placeholders = []
    for name in FILES:
        path = folder / name
        stream = BytesIO()
        create(name).save(stream, format="PNG" if name.endswith(".png") else "WEBP",
                          lossless=True)
        data = stream.getvalue()
        if not path.is_file():
            with path.open("xb") as target:
                target.write(data)
            created += 1
            placeholders.append(f"{name} (создана)")
        elif path.stat().st_size == len(data) and path.read_bytes() == data:
            placeholders.append(name)
    print(f"GUI: created={created} preserved={len(FILES) - created} dir={folder}")
    if placeholders:
        print("ПРЕДУПРЕЖДЕНИЕ GUI. Используются временные заглушки.\n"
              f"Каталог {folder}\n  " + "\n  ".join(placeholders) +
              "\nИгру можно запускать. Перед выпуском замените перечисленные "
              "файлы своей графикой, сохранив имена.", file=sys.stderr)


if __name__ == "__main__":
    main()
