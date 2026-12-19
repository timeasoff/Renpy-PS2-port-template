#!/usr/bin/env python3
"""Создать минимальный нейтральный GUI-набор, чтобы шаблон запускался без чужого арта.

При подготовке контейнера и ручном запуске существующие
файлы НЕ перезаписываются; `--force` перезаписывает только перечисленные ниже.
Для другой игры замените сгенерированные файлы своей темой.
"""
import argparse
from pathlib import Path

from math import sin
from random import Random
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = ROOT / "RENPY_GAME" / "game" / "gui"

# rel_path -> (size, RGBA). Заливка намеренно нейтральная, без чужого стиля.
FILES = {
    "border.png": ((64, 64), (70, 70, 74, 255)),
    "frame.png": ((64, 64), (45, 45, 48, 255)),
    "textbox.png": ((1280, 180), (20, 20, 22, 230)),
    "namebox.png": ((300, 60), (35, 35, 38, 255)),
    "notify.png": ((400, 80), (30, 30, 32, 240)),
    "skip.png": ((300, 80), (30, 30, 32, 240)),
    "vl.png": ((1280, 180), (20, 20, 22, 220)),
    "project_specific/window_icon.png": ((64, 64), (60, 60, 64, 255)),
    "project_specific/game_menu.webp": ((1920, 1080), (248, 249, 250, 255)),
    "project_specific/main_menu.webp": ((1920, 1080), (248, 249, 250, 255)),
    "bar/top.png": ((64, 6), (60, 60, 64, 255)),
    "bar/bottom.png": ((64, 6), (60, 60, 64, 255)),
    "bar/left.png": ((6, 64), (60, 60, 64, 255)),
    "bar/right.png": ((6, 64), (60, 60, 64, 255)),
    "button/idle_background.png": ((300, 60), (48, 48, 52, 255)),
    "button/hover_background.png": ((300, 60), (72, 72, 78, 255)),
    "button/choice_idle_background.png": ((600, 60), (48, 48, 52, 255)),
    "button/choice_hover_background.png": ((600, 60), (72, 72, 78, 255)),
    "button/check_foreground.png": ((32, 32), (90, 90, 96, 255)),
    "button/check_selected_foreground.png": ((32, 32), (150, 150, 156, 255)),
    "button/radio_foreground.png": ((32, 32), (90, 90, 96, 255)),
    "button/radio_selected_foreground.png": ((32, 32), (150, 150, 156, 255)),
    "button/quick_idle_background.png": ((120, 40), (48, 48, 52, 255)),
    "button/quick_hover_background.png": ((120, 40), (72, 72, 78, 255)),
    "button/slot_idle_background.png": ((600, 80), (40, 40, 44, 255)),
    "button/slot_hover_background.png": ((600, 80), (64, 64, 70, 255)),
    "button/gallerybutton_idle_blank.png": ((200, 120), (40, 40, 44, 255)),
    "button/gallerybutton_selecthover_blank.png": ((200, 120), (64, 64, 70, 255)),
    "button/return_idle.png": ((60, 60), (48, 48, 52, 255)),
    "button/return_hover.png": ((60, 60), (72, 72, 78, 255)),
    "overlay/confirm.png": ((1280, 720), (0, 0, 0, 160)),
    "overlay/game_menu.png": ((1280, 720), (0, 0, 0, 160)),
    "overlay/game_menu_.png": ((1280, 720), (0, 0, 0, 120)),
    "overlay/main_menu.png": ((1280, 720), (0, 0, 0, 120)),
    "scrollbar/horizontal_idle_bar.png": ((64, 6), (50, 50, 54, 255)),
    "scrollbar/horizontal_idle_thumb.png": ((20, 6), (90, 90, 96, 255)),
    "scrollbar/horizontal_hover_bar.png": ((64, 6), (62, 62, 66, 255)),
    "scrollbar/horizontal_hover_thumb.png": ((20, 6), (110, 110, 116, 255)),
    "scrollbar/vertical_idle_bar.png": ((6, 64), (50, 50, 54, 255)),
    "scrollbar/vertical_idle_thumb.png": ((6, 20), (90, 90, 96, 255)),
    "scrollbar/vertical_hover_bar.png": ((6, 64), (62, 62, 66, 255)),
    "scrollbar/vertical_hover_thumb.png": ((6, 20), (110, 110, 116, 255)),
    "slider/horizontal_idle_bar.png": ((64, 6), (50, 50, 54, 255)),
    "slider/horizontal_idle_thumb.png": ((20, 20), (90, 90, 96, 255)),
    "slider/horizontal_hover_bar.png": ((64, 6), (62, 62, 66, 255)),
    "slider/horizontal_hover_thumb.png": ((20, 20), (110, 110, 116, 255)),
    "slider/vertical_idle_bar.png": ((6, 64), (50, 50, 54, 255)),
    "slider/vertical_idle_thumb.png": ((20, 20), (90, 90, 96, 255)),
    "slider/vertical_hover_bar.png": ((6, 64), (62, 62, 66, 255)),
    "slider/vertical_hover_thumb.png": ((20, 20), (110, 110, 116, 255)),
    # Дополнительные файлы, на которые ссылаются экраны шаблона.
    "button/check_idle_foreground.png": ((32, 32), (90, 90, 96, 255)),
    "button/check_hover_foreground.png": ((32, 32), (110, 110, 116, 255)),
    "button/radio_idle_foreground.png": ((32, 32), (90, 90, 96, 255)),
    "button/radio_hover_foreground.png": ((32, 32), (110, 110, 116, 255)),
    "button/quick_idle.webp": ((120, 40), (48, 48, 52, 255)),
    "button/quick_hover.webp": ((120, 40), (72, 72, 78, 255)),
    "confirm_frame.png": ((64, 64), (45, 45, 48, 255)),
    "namebox.webp": ((300, 60), (35, 35, 38, 255)),
    "frame_wood.webp": ((1280, 720), (30, 24, 20, 255)),
}

# Мобильный вариант темы: те же файлы под префиксом phone/.
for _rel, _spec in list(FILES.items()):
    if _rel.startswith("project_specific/"):
        continue
    FILES["phone/" + _rel] = _spec
FILES["phone/nvl.png"] = ((1280, 180), (20, 20, 22, 220))

# Иконки шкалы симпатии — графика конкретной игры, но заглушки нейтральные.
for _name in ("louise", "haruna", "henrietta", "siesta", "tabitha", "kirche"):
    FILES["project_specific/sympathy/%s_icon.webp" % _name] = (
        (64, 64), (80, 80, 86, 255))
for _name in ("arrow", "bar", "down", "up", "hud_icon"):
    FILES["project_specific/sympathy/%s.webp" % _name] = (
        (64, 64), (70, 70, 76, 255))


def landscape():
    """Deterministic sunrise, using only Pillow primitives."""
    sky = Image.new("RGB", (1920, 1080))
    draw = ImageDraw.Draw(sky)
    rng = Random(42)
    for y in range(1080):
        t = min(y / 650, 1)
        draw.line((0, y, 1920, y), tuple(round(a + (b-a)*t)
                  for a, b in zip((148, 201, 226), (255, 231, 199))))
    draw.ellipse((1180, 255, 1490, 565), fill="#fff9df")
    for i, color in enumerate(("#c6d5d9", "#a0c0cb", "#719eb3", "#497a94", "#27536e")):
        ridge = []
        noise = 0
        for x in range(1920):
            noise = .95 * noise + rng.uniform(-2, 2)
            y = 555 + 111*i + 85*sin(x/245+i*2) + 32*sin(x/93+i) + 9*sin(x/23) + noise
            ridge.append((x, round(y)))
        draw.polygon(ridge + [(1920,1080),(0,1080)], fill=color)
    for x, y, s in [(935,300,22),(997,265,14),(1050,279,10),(875,340,12),(970,347,8)]:
        draw.line([(x-s,y-s//3),(x,y),(x+s,y-s//2)], fill="#446782", width=3)
    return sky


def render(rel, size, color):
    name = rel.removeprefix("phone/")
    if name in ("project_specific/main_menu.webp", "project_specific/game_menu.webp"):
        return landscape()
    if name == "overlay/main_menu.png":
        return Image.new("RGBA", (280, 1080), (255, 254, 250, 239))
    if name in ("overlay/game_menu.png", "overlay/game_menu_.png"):
        return Image.new("RGBA", (1920, 1080), (255, 254, 250, 236))
    if name.startswith("button/") and "foreground" in name:
        img = Image.new("RGBA", (32, 32))
        if "selected" in name or "hover" in name:
            ImageDraw.Draw(img).rectangle((1, 2, 6, 30), fill="#df761d")
        return img
    if name.startswith(("bar/", "slider/", "scrollbar/")):
        color = "#3874a3" if "thumb" in name or "left" in name else "#bedced"
    elif name.startswith("button/"):
        color = "#d5ecfa" if "hover" in name else (255, 255, 255, 0)
    elif name != "overlay/confirm.png" and not name.startswith("project_specific/"):
        color = (250, 250, 248, 245)
    return Image.new("RGBA", size, color)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="каталог gui")
    ap.add_argument("--force", action="store_true", help="перезаписать существующие")
    args = ap.parse_args()

    created = skipped = 0
    for rel, (size, color) in FILES.items():
        target = args.out / rel
        if target.exists() and not args.force:
            skipped += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        render(rel, size, color).save(target)
        created += 1
    print("gui placeholders: created=%d skipped=%d dir=%s" % (created, skipped, args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
