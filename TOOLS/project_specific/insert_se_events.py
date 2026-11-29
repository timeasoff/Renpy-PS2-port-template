#!/usr/bin/env python3
"""
Вставляет звуки SE в портированные главы на места комментариев-заглушек.

Поддерживаются оба формата, которые оставляли генераторы скриптов:

    # [SE       se0      play=+82]
    # [SE       se1      stop=1]
    # [SET        set("se0", {play = (0x03000000 +69)})] — SE не портируется
    # [SET        set("se1", {stop = 1})] — SE не портируется

Замены:

    play  -> play sound sfx_<ID:04d>
    stop  -> stop sound

Одновременно дописывает в definitions.rpy алиасы:

    define audio.sfx_<id> = "audio/sfx/sfx_<id>.ogg"

Исходники SOURCE/decoded_resources/ и уже существующие звуки RENPY_GAME/game/audio/ НЕ трогаются.

Использование:
    python TOOLS/project_specific/insert_se_events.py            # применить
    python TOOLS/project_specific/insert_se_events.py --dry-run  # только посчитать
"""

import argparse
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "RENPY_GAME" / "game" / "chapters"
DEFINITIONS = ROOT / "RENPY_GAME" / "game" / "definitions.rpy"
REPORT = ROOT / "WORKFLOW" / "reports" / "sfx_insert.md"

DEF_BEGIN = "# ==== SE: алиасы звуков из SOUND_ID.BIN (автоматически) ===="
DEF_END = "# ==== /SE ===="

PATS = [
    # Каноничные одиночные строки (первый проход)
    (re.compile(r"^(\s*)#\s*\[SE\s+se\d\s+play=\+(\d+)\]\s*$"),
     lambda sid: "play sound sfx_%04d" % sid, False),
    (re.compile(r"^(\s*)#\s*\[SE\s+se\d\s+stop=1\]\s*$"),
     lambda sid: "stop sound", False),
    (re.compile(r'^(\s*)#\s*\[SET\s+set\("se\d",\s*\{play\s*=\s*\(0x03000000\s*\+\s*(\d+)\)\}\)\].*$'),
     lambda sid: "play sound sfx_%04d" % sid, False),
    (re.compile(r'^(\s*)#\s*\[SET\s+set\("se\d",\s*\{stop\s*=\s*1\}\)\].*$'),
     lambda sid: "stop sound", False),
    # Строки с пояснением после заглушки: "# [SE ...] — не переносится"
    (re.compile(r"^(\s*)#\s*\[SE\s+se\d\s+play=\+(\d+)\].*$"),
     lambda sid: "play sound sfx_%04d" % sid, False),
    (re.compile(r"^(\s*)#\s*\[SE\s+se\d\s+stop(?:=\d+)?\].*$"),
     lambda sid: "stop sound", False),
    # Краткая форма "# [SE se0 +56]" и связка "+57/+58"
    (re.compile(r"^(\s*)#\s*\[SE\s+se\d\s+\+(\d+)(?:/\+?\d+)?[^\]]*\].*$"),
     lambda sid: "play sound sfx_%04d" % sid, False),
    (re.compile(r"^(\s*)#\s*\[SE\s+stop\].*$"),
     lambda sid: "stop sound", False),
    # Комбинированные комментарии: "[SE ... — не портируется][BGM ...]" —
    # сохраняем пояснение, только дописываем вызов перед ним.
    (re.compile(r"^(\s*)#\s*\[SE\s+se\d\s+play=\+(\d+)[^\]]*\].*$"),
     lambda sid: "play sound sfx_%04d" % sid, True),
    (re.compile(r"^(\s*)#\s*\[SE\s+se\d\s+stop(?:=\d+)?[^\]]*\].*$"),
     lambda sid: "stop sound", True),
]


def replace_line(line):
    for entry in PATS:
        rx, make, keep = entry
        m = rx.match(line)
        if m:
            indent = m.group(1)
            try:
                sid = int(m.group(2))
            except (IndexError, ValueError, TypeError):
                sid = None
            repl = indent + make(sid)
            if keep:
                repl += "\n" + line
            return repl, sid
    return None, None


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    files = sorted(p for p in SCRIPTS.rglob("*.rpy")
                   if not p.name.startswith("qa_") and "tl" not in p.parts)
    changed = Counter()
    ids = set()
    details = []
    total_files = 0

    for p in files:
        text = p.read_text(encoding="utf-8")
        # ID из уже вставленных ранее вызовов тоже должны остаться в алиасах
        ids.update(int(x) for x in re.findall(r"play sound sfx_(\d{4})", text))
        lines = text.splitlines(keepends=True)
        out = []
        n = 0
        for line in lines:
            newline = "\n"
            body = line
            if body.endswith("\r\n"):
                newline = "\r\n"; body = body[:-2]
            elif body.endswith("\n"):
                body = body[:-1]
            repl, sid = replace_line(body)
            if repl is not None:
                out.append(repl + newline)
                n += 1
                if sid is not None:
                    ids.add(sid)
            else:
                out.append(line)
        if n:
            total_files += 1
            changed[p.relative_to(ROOT).as_posix()] = n
            details.append((p.relative_to(ROOT).as_posix(), n))
            if not args.dry_run:
                p.write_text("".join(out), encoding="utf-8")

    print("Файлов с заглушками: %d, замен: %d, уникальных ID: %d" %
          (total_files, sum(changed.values()), len(ids)))

    if not args.dry_run:
        # Алиасы в definitions.rpy — только для реально используемых ID
        defs = DEFINITIONS.read_text(encoding="utf-8")
        # убираем прежний сгенерированный блок, если он есть
        if DEF_BEGIN in defs:
            head, rest = defs.split(DEF_BEGIN, 1)
            _old, tail = rest.split(DEF_END, 1)
            defs = head + tail.lstrip("\n")
        block = [DEF_BEGIN,
                 "# Создано TOOLS/project_specific/insert_se_events.py — не редактировать вручную.",
                 "# Файлы: RENPY_GAME/game/audio/sfx/sfx_<ID>.ogg"]
        for sid in sorted(ids):
            block.append('define audio.sfx_%04d = "audio/sfx/sfx_%04d.ogg"' % (sid, sid))
        block += [DEF_END, ""]
        DEFINITIONS.write_text(defs.rstrip("\n") + "\n\n" + "\n".join(block),
                               encoding="utf-8")
        print("Алиасов записано:", len(ids))

        lines = [
            "# Вставка звуков SE в портированные главы",
            "",
            "Источник: комментарии-заглушки `[SE ...]` / `[SET ...]` в script-*.rpy.",
            "Замена: `play sound sfx_NNNN` / `stop sound`.",
            "Алиасы: `define audio.sfx_NNNN = \"audio/sfx/sfx_NNNN.ogg\"` в definitions.rpy.",
            "",
            "| файл | замен |",
            "|---|---:|",
        ]
        for name, n in details:
            lines.append("| `%s` | %d |" % (name, n))
        lines.append("")
        lines.append("Итого: %d замен, %d уникальных ID (%s)." %
                     (sum(changed.values()), len(ids),
                      ", ".join(str(x) for x in sorted(ids))))
        REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("Отчёт:", REPORT)
    else:
        print("DRY-RUN: ничего не записано.")


if __name__ == "__main__":
    main()
