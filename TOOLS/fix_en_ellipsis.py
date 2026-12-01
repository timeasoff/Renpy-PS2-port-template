#!/usr/bin/env python3
"""
fix_en_ellipsis.py -- механическая замена '...' на '…' в EN-базе.

Скрипт 1 из набора проверок типографики/перевода.

Область:
  * EN-строки реплик в RENPY_GAME/game/chapters/**/*.rpy;
  * парные `old "…"` в tl/japanese и tl/russian;
  * точные строковые селекторы в TESTS_SCRITPS/*.rpy.

По умолчанию -- dry-run (ничего не пишет, rc=1 если есть что править).
С --apply -- выполняет замену и пишет отчёт.

  python tools/fix_en_ellipsis.py [--chapter ЦЕЛЬ] [--apply]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from output_util import ensure_safe_output, safe_print  # noqa: E402
from targets import resolve_target, TargetError  # noqa: E402

ROOT = Path(__file__).parent.parent
GAME = ROOT / "RENPY_GAME" / "game"
CHAPTERS = GAME / "chapters"
TL = GAME / "tl"
QA = GAME / "TESTS_SCRITPS"
REPORT = ROOT / "WORKFLOW" / "reports" / "check_en_ellipsis.md"

CODE_SPEAKERS = {
    "voice", "scene", "show", "hide", "jump", "call", "with", "define",
    "image", "transform", "play", "stop", "queue", "window", "pause",
    "python", "return", "pass", "if", "elif", "else", "while", "for",
    "translate", "camera", "at", "using", "style", "$",
}
RE_SPEAKER = re.compile(r'^\s*(?P<sp>[A-Za-z_][\w.]*)\s+"(?P<body>.*)"\s*$')
RE_BARE = re.compile(r'^\s*"(?P<body>.*)"\s*$')
RE_TL = re.compile(r'^\s*(?P<kw>old|new)\s+"(?P<body>.*)"\s*$')


def extract(line: str):
    s = line.strip()
    if not s or s.startswith("#"):
        return None
    m = RE_TL.match(line)
    if m:
        return m.group("kw"), m.group("body")
    m = RE_SPEAKER.match(line)
    if m:
        if m.group("sp") in CODE_SPEAKERS:
            return None
        return None, m.group("body")
    m = RE_BARE.match(line)
    if m:
        return None, m.group("body")
    return None


def read_text(p: Path) -> str:
    return p.read_bytes().decode("utf-8")


def write_text(p: Path, text: str) -> None:
    p.write_bytes(text.encode("utf-8"))


def target_files(chapter: str | None):
    if chapter:
        return resolve_target(ROOT, chapter).files
    return sorted(CHAPTERS.rglob("*.rpy"))


def main() -> int:
    ensure_safe_output()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--chapter", help="цель (см. tools/targets.py); по умолчанию все главы")
    ap.add_argument("--apply", action="store_true", help="записать изменения")
    args = ap.parse_args()

    try:
        files = target_files(args.chapter)
    except TargetError as e:
        safe_print("BAD_TARGET: %s" % e)
        return 2

    mapping: dict[str, str] = {}
    script_hits = 0
    for p in files:
        for ln in read_text(p).split("\n"):
            ex = extract(ln)
            if ex and ex[0] is None and ex[1] and "..." in ex[1]:
                mapping[ex[1]] = ex[1].replace("...", "…")
                script_hits += 1

    tl_hits = 0
    for lang in ("japanese", "russian"):
        for p in sorted((TL / lang).glob("*.rpy")):
            if p.name == "common.rpy":
                continue
            for ln in read_text(p).splitlines():
                m = RE_TL.match(ln)
                if m and m.group("kw") == "old" and m.group("body") in mapping:
                    tl_hits += 1

    qa_hits = 0
    for p in sorted(QA.glob("*.rpy")):
        txt = read_text(p)
        for body in mapping:
            qa_hits += txt.count('"' + body + '"')

    safe_print("EN ellipsis: lines=%d unique=%d tl_old=%d qa=%d" % (
        script_hits, len(mapping), tl_hits, qa_hits))
    if not mapping:
        safe_print("RESULT: OK (no '...' in EN dialogue)")
        return 0
    if not args.apply:
        safe_print("RESULT: CHANGES NEEDED (dry-run; use --apply)")
        return 1

    def sub(text: str) -> str:
        for body, new in mapping.items():
            text = text.replace('"' + body + '"', '"' + new + '"')
        return text

    for p in files:
        txt = read_text(p)
        new = sub(txt)
        if new != txt:
            write_text(p, new)
    for lang in ("japanese", "russian"):
        for p in sorted((TL / lang).glob("*.rpy")):
            if p.name == "common.rpy":
                continue
            txt = read_text(p)
            new = sub(txt)
            if new != txt:
                write_text(p, new)
    for p in sorted(QA.glob("*.rpy")):
        txt = read_text(p)
        new = sub(txt)
        if new != txt:
            write_text(p, new)

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        "# EN ellipsis replacement\n\nlines=%d unique=%d tl_old=%d qa=%d\n" %
        (script_hits, len(mapping), tl_hits, qa_hits), encoding="utf-8")
    safe_print("RESULT: APPLIED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
