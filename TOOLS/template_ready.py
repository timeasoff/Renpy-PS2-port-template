"""Prepare missing GUI assets and check the template inside the Dev Container."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    os.chdir(ROOT)
    (ROOT / ".tmp").mkdir(exist_ok=True)
    gui = ROOT / "RENPY_GAME/game/gui"
    for rel in ("frame.png", "textbox.png", "overlay/main_menu.png",
                "overlay/game_menu.png", "phone/overlay/main_menu.png",
                "button/idle_background.png", "slider/horizontal_idle_bar.png",
                "bar/left.png", "scrollbar/vertical_idle_bar.png"):
        if not (gui / rel).is_file():
            raise SystemExit(f"Missing shared GUI asset. Restore from Git: {gui / rel}")
    for binary in ("git", "ffmpeg", "cwebp", "rg", "gcc", "Xvfb", "xauth", "renpy"):
        if not shutil.which(binary):
            raise SystemExit(f"Missing dependency: {binary}")
    import soundfile
    from PIL import features
    if not features.check("webp") or "OGG" not in soundfile.available_formats():
        raise SystemExit("WebP or OGG support missing")
    for command in (
        ["renpy", "--version"],
        [sys.executable, "TOOLS/manual/generate_gui_placeholders.py"],
        [sys.executable, "TOOLS/renpy_gui_smoke.py", "compile"],
        [sys.executable, "TOOLS/renpy_gui_smoke.py", "shot", "--size", "2200x1300"],
    ):
        subprocess.run(command, check=True)
    print("Template check passed. See .tmp/renpy_gui/screenshot.png")


if __name__ == "__main__":
    main()
