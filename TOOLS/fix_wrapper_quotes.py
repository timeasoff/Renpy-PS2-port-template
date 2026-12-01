#!/usr/bin/env python3
"""
fix_wrapper_quotes.py -- снимает кавычки-обрамления и чинит сломанные знаки.

Скрипт 4 из набора проверок типографики/перевода.

Область (строго по решению пользователя):
  * EN-строка реплики в RENPY_GAME/game/chapters/**/*.rpy;
  * `old "..."` в tl/japanese и tl/russian (EN-строка);
  * `new "..."` только в tl/russian (RU-строка).

Японский `new` (канон) НЕ трогается.

Правила (на каждую часть строки между \\n):
  1. 「…」 и «…» снимаются, если пара стоит от начала до конца части
     (после закрывающей допустимы ?, !, ., …, ~, : и пробелы).
  2. Одиночные «открывающие» / «закрывающие» знаки, у которых нет пары,
     удаляются: висячая « или 」 в конце и т.п.
  3. Сломанные хвосты вида `\\")` (экранированная кавычка + закрывающая
     скобка): если кавычек `\\"` нечётное число, последняя непарная
     удаляется вместе с косой чертой; висящая `)` после неё тоже удаляется.
     Парные `\\"…\\"` в тексте (например \\"Louise\\") остаются нетронутыми.

Примеры:
  old "「Saito-san」?"        -> old "Saito-san?"
  new "«Сайто-сан?»"          -> new "Сайто-сан?"
  new "«первая»\\n«вторая?»"  -> new "первая\\nвторая?"
  old "«Gulp… excuse me.\\")" -> old "Gulp… excuse me."

По умолчанию -- dry-run (ничего не пишет, rc=1 если есть что править).
С --apply -- выполняет замену и пишет отчёт.

   python tools/fix_wrapper_quotes.py [--chapter ЦЕЛЬ] [--apply]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
GAME = ROOT / "RENPY_GAME" / "game"
CHAPTERS = GAME / "chapters"
TL = GAME / "tl"
REPORT = ROOT / "WORKFLOW" / "reports" / "fix_wrapper_quotes.md"

JP_OPEN, JP_CLOSE = chr(0x300C), chr(0x300D)  # 「 」
RU_OPEN, RU_CLOSE = chr(0xAB), chr(0xBB)      # « »
PAIRS = ((JP_OPEN, JP_CLOSE), (RU_OPEN, RU_CLOSE))
TAIL = set("?!.,;:…~\u3002\uff01\uff1f ")
NL = "\\n"  # литеральная последовательность \n в теле строки
ESCAPED_QUOTE = '\\"'

CODE_SPEAKERS = {
    "voice", "scene", "show", "hide", "jump", "call", "with", "define",
    "image", "transform", "play", "stop", "queue", "window", "pause",
    "python", "return", "pass", "if", "elif", "else", "while", "for",
    "translate", "camera", "at", "using", "style", "$",
}
RE_TL = re.compile(r'^\s*(?P<kw>old|new)\s+"(?P<body>.*)"\s*$')
RE_SPEAKER = re.compile(r'^\s*(?P<sp>[A-Za-z_][\w.]*)\s+"(?P<body>.*)"\s*$')
RE_BARE = re.compile(r'^\s*"(?P<body>.*)"\s*$')


def read_text(p: Path) -> str:
    return p.read_bytes().decode("utf-8")


def write_text(p: Path, text: str) -> None:
    p.write_bytes(text.encode("utf-8"))


def _close_pos(seg: str, cl: str) -> int | None:
    """Позиция закрывающей кавычки, если после неё только знаки пунктуации."""
    i = seg.rfind(cl)
    if i < 0 or not all(ch in TAIL for ch in seg[i + len(cl):]):
        return None
    return i


def clean_segment(seg: str) -> str:
    # 1) Полная пара от начала до конца части.
    for op, cl in PAIRS:
        if seg.startswith(op):
            i = _close_pos(seg, cl)
            if i is not None and i >= len(op):
                seg = seg[len(op):i] + seg[i + len(cl):]
                break

    # 2) Одиночные (непарные) знаки.
    for op, cl in PAIRS:
        if seg.startswith(op) and cl not in seg:
            seg = seg[len(op):]
        i = _close_pos(seg, cl)
        if i is not None and i >= 0 and op not in seg:
            seg = seg[:i] + seg[i + len(cl):]

    # 3) Сломанные экранированные кавычки: непарная \" -> убрать вместе
    #    с косой чертой и висящей скобкой после неё.
    if seg.count(ESCAPED_QUOTE) % 2:
        pos = seg.rfind(ESCAPED_QUOTE)
        if pos >= 0:
            tail = seg[pos + len(ESCAPED_QUOTE):]
            if all(ch in TAIL or ch in ")]}" for ch in tail):
                seg = seg[:pos] + tail.lstrip(")]} ")

    return seg


def fix_body(body: str) -> str:
    return NL.join(clean_segment(part) for part in body.split(NL))


def fix_line(line: str, want_kw) -> str:
    """want_kw: 'old', 'new', 'both' (оба), None/'bare' (реплика без old/new)."""
    m = None
    if want_kw in ("old", "new", "both"):
        m = RE_TL.match(line)
        if m and want_kw != "both" and m.group("kw") != want_kw:
            return line
    if m is None and want_kw in (None, "bare"):
        m = RE_SPEAKER.match(line)
        if m and m.group("sp") in CODE_SPEAKERS:
            return line
        if m is None:
            m = RE_BARE.match(line)
    if m is None:
        return line
    body = m.group("body")
    new_body = fix_body(body)
    if new_body == body:
        return line
    start, end = m.start("body") - 1, m.end("body") + 1
    return line[:start] + '"' + new_body + '"' + line[end:]


def chapter_files(target: str | None):
    files = sorted(CHAPTERS.rglob("*.rpy"))
    if target:
        key = target.lower()
        files = [p for p in files if key in str(p.relative_to(CHAPTERS)).lower()]
    return files


def scan_files(target: str | None):
    """(путь, какая строка правится) -- для просмотра и для записи."""
    yield from ((p, None) for p in chapter_files(target))
    for lang in ("japanese", "russian"):
        for p in sorted((TL / lang).glob("*.rpy")):
            if p.name == "common.rpy":
                continue
            yield p, "old" if lang == "japanese" else "both"
    for name in ("TESTS_SCRITPS", "TESTS_SCRIPTS"):
        for p in sorted((GAME / name).glob("*.rpy")):
            yield p, "bare"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--chapter", help="ключ главы/части (ограничивает только EN-базу)")
    ap.add_argument("--apply", action="store_true", help="записать изменения")
    args = ap.parse_args()

    total, files_changed = 0, 0
    for p, want_kw in scan_files(args.chapter):
        lines = read_text(p).split("\n")
        fixed = [fix_line(ln, want_kw) for ln in lines]
        hits = sum(a != b for a, b in zip(lines, fixed))
        if hits:
            total += hits
            files_changed += 1
            if args.apply:
                write_text(p, "\n".join(fixed))

    print("wrapper quotes: lines=%d files=%d" % (total, files_changed))
    if not total:
        print("RESULT: OK (no wrapper quotes)")
        return 0
    if not args.apply:
        print("RESULT: CHANGES NEEDED (dry-run; use --apply)")
        return 1

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        "# Wrapper quotes removal\n\nlines=%d files=%d\n" % (total, files_changed),
        encoding="utf-8",
    )
    print("RESULT: APPLIED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
