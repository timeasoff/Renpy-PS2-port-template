#!/usr/bin/env python3
"""
Сжимает картинки в папке до размеров ремастера и кладёт результат в webp_copy/.

ПРОСТОЙ ЗАПУСК (ничего указывать не надо):

    cd "папка с PNG"
    py .\\prepare_sprite_webp.py

Скрипт сам:
  * найдёт все изображения в текущей папке,
  * определит целевой размер по исходному разрешению,
  * напишет .webp в подпапку ./webp_copy/ (исходники не трогает),
  * напечатает, во сколько раз уменьшился каждый файл.

Целевые размеры (тот же пайплайн: Lanczos -> WebP q95, method=6):

    2201 x 1920  -> 1541 x 1344   обычный спрайт
    2208 x 1920  -> 1546 x 1344   вариант manual
    3360 x 2336  -> 2352 x 1635   tall: mage / soldier / knight
    2560 x 1792  -> 1920 x 1344   CG и sky

Дополнительные флаги (обычно не нужны):

    --dry-run     только показать, что будет сделано
    --inplace     писать рядом с исходником вместо webp_copy/
    --out DIR     писать в указанную папку
    --size WxH    задать размер вручную вместо авто-определения
    --recursive  сканировать подпапки тоже (webp_copy при этом исключается)
    --quality N   качество WebP, по умолчанию 95
    --method N    метод WebP 0..6, по умолчанию 6

Зависимость: Pillow (уже добавлен в .devcontainer/Dockerfile).
"""

import argparse
import os
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    sys.exit("Нужен Pillow: pip install Pillow (в контейнере он уже в Dockerfile)")


SUPPORTED = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif"}
DEFAULT_PATH = Path(".")
DEFAULT_OUTPUT_FOLDER = "webp_copy"

# исходный размер -> целевой размер
TARGETS = {
    (2201, 1920): (1541, 1344),
    (2208, 1920): (1546, 1344),
    (3360, 2336): (2352, 1635),
    (2560, 1792): (1920, 1344),
}


def collect(path: Path, recursive: bool, out_folder: str):
    if path.is_file():
        return [path]
    if not path.is_dir():
        sys.exit(f"Путь не найден: {path}")

    files = []
    for p in (path.rglob("*") if recursive else path.iterdir()):
        if not p.is_file() or p.suffix.lower() not in SUPPORTED:
            continue
        # никогда не перерабатываем собственный вывод
        if out_folder in p.parts:
            continue
        files.append(p)
    return sorted(files)


def convert(src: Path, dst: Path, target, quality: int, method: int, dry: bool):
    with Image.open(src) as im:
        w, h = im.size
        mode = "RGBA" if "A" in im.getbands() else "RGB"
        out = im.convert(mode).resize(target, Image.LANCZOS)

    old = src.stat().st_size
    print(f"  {src.name}: {w}x{h} -> {target[0]}x{target[1]}  ", end="")

    if dry:
        print("[dry-run]")
        return

    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".rsz.tmp")
    out.save(tmp, "WEBP", quality=quality, method=method)
    os.replace(tmp, dst)
    new = dst.stat().st_size
    ratio = (1 - new / old) * 100 if old else 0
    print(f"{old/1048576:.1f} -> {new/1048576:.1f} MB ({ratio:+.0f}%)")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", type=Path, nargs="?", default=DEFAULT_PATH,
                    help="файл или папка (по умолчанию — текущая папка)")
    ap.add_argument("--dry-run", action="store_true", help="только показать план")
    ap.add_argument("--inplace", action="store_true",
                    help="писать рядом с исходником вместо webp_copy/")
    ap.add_argument("--out", type=Path, default=None, help="папка назначения")
    ap.add_argument("--size", default=None, help="целевой размер WxH")
    ap.add_argument("--recursive", action="store_true", help="сканировать подпапки")
    ap.add_argument("--quality", type=int, default=95)
    ap.add_argument("--method", type=int, default=6)
    args = ap.parse_args()

    explicit = None
    if args.size:
        try:
            w, h = args.size.lower().replace("*", "x").split("x")
            explicit = (int(w), int(h))
        except ValueError:
            sys.exit("--size должен быть вида 1541x1344")

    files = collect(args.path, args.recursive, DEFAULT_OUTPUT_FOLDER)
    if not files:
        sys.exit("В папке не найдено изображений")

    print(f"Папка: {args.path.resolve()}")
    print(f"Файлов: {len(files)}   режим: {'DRY-RUN' if args.dry_run else 'ЗАПИСЬ'}")
    print("-" * 70)

    ok = skipped = 0
    for src in files:
        with Image.open(src) as im:
            size = im.size
        target = explicit or TARGETS.get(size)
        if target is None:
            print(f"  {src.name}: {size[0]}x{size[1]} — нет правила, пропуск")
            skipped += 1
            continue
        if args.out:
            dst = args.out / (src.stem + ".webp")
        elif args.inplace:
            dst = src.with_suffix(".webp")
        else:
            dst = src.parent / DEFAULT_OUTPUT_FOLDER / (src.stem + ".webp")
        if dst.resolve() == src.resolve():
            print(f"  {src.name}: выход совпадает с исходником, пропуск")
            skipped += 1
            continue
        convert(src, dst, target, args.quality, args.method, args.dry_run)
        ok += 1

    print("-" * 70)
    print(f"Готово: {ok} обработано, {skipped} пропущено"
          + ("  (ничего не записано)" if args.dry_run else ""))


if __name__ == "__main__":
    main()
