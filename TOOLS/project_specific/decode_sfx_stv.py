#!/usr/bin/env python3
"""
Раскодирует PS2-звуки SOUND_ID.BIN (*.STV) в WAV, названные по ID.

ПАРАМЕТРЫ (подобраны по рабочим звукам игры, correlation 0.997-0.9997):
    PSX ADPCM (Sony SPU), 16-байтовые кадры, 28 сэмплов на кадр,
    scale = 20 - shift_from_header, младший полубайт первым,
    стерео interleave = 0x1000 байт.
    sample_rate: 44100 Гц стерео для музыки (ID 2..32),
                 22050 Гц, один моно-поток (без стерео, без fade-out) для эффектов (ID 33+).

    ВАЖНО: в .stv.txth указаны interleave=0x800 и 48000 Гц — это НЕВЕРНО.
    ffmpeg -f vag тоже не подходит (он ждёт 128-байтовые кадры) — отсюда
    «заикающиеся» звуки. Используется собственный декодер psx_adpcm.c.

Имена: sfx_<ID>.wav, где ID — десятичное число из имени STV.
Например SOUND_ID.BIN_<hex8>.STV -> sfx_<id>.wav.

Использование:
    python TOOLS/project_specific/decode_sfx_stv.py             # декодировать всё
    python TOOLS/project_specific/decode_sfx_stv.py --ids <id1>,<id2> # только нужные ID
    python TOOLS/project_specific/decode_sfx_stv.py --dry-run   # посмотреть список
    python TOOLS/project_specific/decode_sfx_stv.py --src DIR --out DIR

Требования: gcc (для сборки psx_adpcm.c) и Python 3.
Отчёт: WORKFLOW/reports/sfx_decode.md
"""

import argparse
import math
import os
import re
import shutil
import struct
import subprocess
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
# Распакованные звуки: sounds_wav в шаблоне, sound в старых проектах.
_src_root = ROOT / "SOURCE" / "decoded_resources"
if not _src_root.is_dir():  # старые проекты
    for _legacy in ("decoded_resourses", "converted_resourses"):
        _p = ROOT / "SOURCE" / _legacy
        if _p.is_dir():
            _src_root = _p
            break
DEFAULT_SRC = _src_root / "sounds_wav"
if not DEFAULT_SRC.is_dir():
    DEFAULT_SRC = _src_root / "sound"
DEFAULT_OUT = ROOT / "SOURCE" / "unused_resources" / "sfx"
if not DEFAULT_OUT.parent.is_dir():  # старое имя папки
    DEFAULT_OUT = ROOT / "SOURCE" / "unused_resourses" / "sfx"
REPORT = ROOT / "WORKFLOW" / "reports" / "sfx_decode.md"

BLOCK = 0x1000  # реальный interleave, подобран по эталонным звукам
RATE_BGM = 44100   # ID 2..32 — музыка (совпадает с t*.ogg на 0.997-0.9997)
RATE_SE  = 22050   # ID 33+  — эффекты: на 44100 играли вдвое быстрее
STV_RE = re.compile(r"SOUND_ID\.BIN_([0-9A-Fa-f]{8})\.STV$", re.I)


# Индивидуальные частоты для звуков, у которых общий вариант звучал неверно:
#   77 — колокол, на 22050 был слишком низким по частоте (подтверждено на слух)
#   50 / 104 — НЕ ИСПОЛЬЗУЮТСЯ в игре (нет в [SE play=+N]); звук восстановить
#              не удалось ни при одной частоте/интерливе — получается гул.
#              Оставлены только для полноты набора, в сценарии не брать.
RATE_OVERRIDE = {
    50: 11025,
    77: 44100,
    104: 11025,
}


def rate_for(sid):
    """Музыка 44100 Гц, эффекты 22050 Гц, точечные исключения ниже."""
    if sid in RATE_OVERRIDE:
        return RATE_OVERRIDE[sid]
    return RATE_BGM if sid <= 32 else RATE_SE


def build_decoder():
    """Собирает psx_adpcm.c -> psx_adpcm.exe (если ещё нет или исходник свежее)."""
    src = HERE / "psx_adpcm.c"
    exe = HERE / ("psx_adpcm.exe" if os.name == "nt" else "psx_adpcm")
    if exe.exists() and exe.stat().st_mtime >= src.stat().st_mtime:
        return exe
    gcc = shutil.which("gcc") or shutil.which("cc")
    if not gcc:
        raise SystemExit("Нужен gcc для сборки psx_adpcm.c (добавьте gcc в PATH)")
    subprocess.run([gcc, "-O2", "-o", str(exe), str(src)], check=True)
    print("собран декодер:", exe)
    return exe


def raw_to_wav(raw_path: Path, dst: Path, rate: int, mono: bool):
    """raw = интерливированный s16le стерео. SE пишем моно (L+R)/2."""
    pcm = raw_path.read_bytes()
    pairs = struct.unpack("<%dh" % (len(pcm) // 2), pcm)
    n = len(pairs) // 2

    if mono:
        # Сводим стерео в моно. Короткие файлы уже дублированы декодером —
        # усреднение ничего не меняет; настоящие стерео звуки становятся
        # центрированными, как и должно быть у SE.
        samples = [(pairs[2 * i] + pairs[2 * i + 1]) // 2 for i in range(n)]
        channels = 1
    else:
        samples = list(pairs)
        channels = 2

    # Fade-out НЕ применяем: на коротких SE он слышен как затухание/обрыв.

    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".tmp")
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        chunk = bytearray()
        for s in samples:
            chunk += struct.pack("<h", s)
            if len(chunk) >= 4_000_000:
                w.writeframes(chunk)
                chunk = bytearray()
        if chunk:
            w.writeframes(chunk)
    os.replace(tmp, dst)
    # RMS по началу — чтобы отличать тишину от звука
    step = max(1, len(samples) // 100000)
    vals = samples[:min(100000, len(samples)):step]
    return n, math.sqrt(sum(v * v for v in vals) / max(1, len(vals)))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=DEFAULT_SRC)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--ids", default=None, help="через запятую: <id1>,<id2>,<id3>")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not args.src.is_dir():
        raise SystemExit("Нет папки с STV: %s" % args.src)

    ids = None
    if args.ids:
        ids = {int(x.strip()) for x in args.ids.split(",") if x.strip()}

    files = []
    for p in sorted(args.src.glob("*.STV")):
        m = STV_RE.match(p.name)
        if not m:
            continue
        sid = int(m.group(1), 16)
        if ids is not None and sid not in ids:
            continue
        files.append((sid, p))

    print("STV: %d  interleave=0x%X  rate=%d/%d (BGM/SE)  out=%s  %s" %
          (len(files), BLOCK, RATE_BGM, RATE_SE, args.out,
           "DRY-RUN" if args.dry_run else "ЗАПИСЬ"))
    if args.dry_run:
        for sid, p in files:
            print("  %04d -> sfx_%04d.wav" % (sid, sid))
        return

    exe = build_decoder()
    tmpdir = args.out / "_tmp"
    tmpdir.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Декодирование SOUND_ID.BIN -> WAV по ID",
        "",
        "Источник: `%s`" % args.src,
        "Параметры: PSX ADPCM, interleave 0x1000, стерео. "
        "Музыка (ID 2..32) 44100 Гц — проверено по рабочим t*.ogg: "
        "correlation 0.997–0.9997 (2↔t1, 3↔t2, 4↔t3, 5↔t4, 7↔t6, 8↔t7). "
        "Эффекты (ID 33+) 22050 Гц, один моно-поток без fade-out — "
        "на 44100 играли вдвое быстрее, стерео давало «двоение» и затухание.",
        "Выход: `%s`" % args.out,
        "",
        "| id | STV | WAV | размер STV | частота | сэмплов/канал | длительность | RMS |",
        "|---:|---|---|---:|---:|---:|---:|---:|",
    ]
    ok = 0
    for sid, p in files:
        raw = tmpdir / ("s%d.raw" % sid)
        cmd = [str(exe), str(p), str(raw), str(BLOCK)]
        if sid > 32:
            cmd.append("1")   # SE: один моно-поток, без стерео interleave
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode or not raw.exists():
            print("  %04d ОШИБКА декодирования" % sid)
            lines.append("| %d | %s | — | %d | — | — | — | error |" %
                         (sid, p.name, p.stat().st_size))
            continue
        dst = args.out / ("sfx_%04d.wav" % sid)
        rate = rate_for(sid)
        n, rms = raw_to_wav(raw, dst, rate, mono=(sid > 32))
        raw.unlink()
        ok += 1
        print("  %04d -> %s  %d Hz  %.2f c  RMS %.0f" %
              (sid, dst.name, rate, n / float(rate), rms))
        lines.append("| %d | %s | %s | %.1f MB | %d Гц | %d | %.2f c | %.0f |" %
                     (sid, p.name, dst.name, p.stat().st_size / 1048576,
                      rate, n, n / float(rate), rms))
    try:
        tmpdir.rmdir()
    except OSError:
        pass

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Готово: %d/%d, отчёт %s" % (ok, len(files), REPORT))


if __name__ == "__main__":
    main()
