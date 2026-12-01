#!/usr/bin/env python3
"""fix_leaked_voice_markers.py -- убрать [voice N] / voice=NNNN из текста реплик.

Явно дефектные вкрапления в old/new tl и в EN-базе:
  "...  [voice 8355]{#tag}"   -> "...{#tag}"
  "voice=18096  текст{#tag}"  -> "текст{#tag}"

По умолчанию dry-run, с --apply -- запись. JA new правится, если дефект явный
(решение пользователя).

   python tools/fix_leaked_voice_markers.py [--root ПУТЬ] [--chapter КЛЮЧ] [--apply]
"""
import argparse
import pathlib
import re

RE_TL = re.compile(r'^\s*(?P<kw>old|new)\s+"(?P<body>(?:[^"\\]|\\.)*)"\s*$')
RE_SPEAKER = re.compile(r'^\s*(?P<sp>[A-Za-z_][\w.]*)\s+"(?P<body>(?:[^"\\]|\\.)*)"\s*$')
BRACKET = re.compile(r"[ ]*\[voice\s+\d+\]")
EQUALS = re.compile(r"^voice=\d+[ ]+")
SPACES_BEFORE_TAG = re.compile(r"[ ]+(?=\{#)")


def fix(body):
    new = EQUALS.sub("", BRACKET.sub("", body))
    return SPACES_BEFORE_TAG.sub("", new)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", help="корень проекта")
    ap.add_argument("--chapter", help="фильтр по имени файла")
    ap.add_argument("--apply", action="store_true", help="записать")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve() if a.root else pathlib.Path(__file__).parent.parent
    game = root / "RENPY_GAME" / "game"
    files = []
    for p in sorted((game / "chapters").rglob("*.rpy")):
        if not a.chapter or a.chapter in str(p):
            files.append(p)
    for lang in ("japanese", "russian"):
        for p in sorted((game / "tl" / lang).glob("*.rpy")):
            if p.name != "common.rpy" and (not a.chapter or a.chapter in p.name):
                files.append(p)
    hits = 0
    for p in files:
        text = p.read_bytes().decode("utf-8")
        lines = text.split("\n")
        local = 0
        out = []
        for ln in lines:
            m = RE_TL.match(ln) or RE_SPEAKER.match(ln)
            if not m:
                out.append(ln)
                continue
            body = m.group("body")
            new = fix(body)
            if new == body:
                out.append(ln)
                continue
            hits += 1
            local += 1
            out.append(ln[:m.start("body") - 1] + '"' + new + '"' + ln[m.end("body") + 1:])
        if local and a.apply:
            p.write_bytes("\n".join(out).encode("utf-8"))
    print("fix_leaked_voice_markers: lines=%d" % hits)
    if not hits:
        print("RESULT: OK")
        return 0
    if not a.apply:
        print("RESULT: CHANGES NEEDED (dry-run; use --apply)")
        return 1
    rep = root / "WORKFLOW" / "reports" / "fix_leaked_voice_markers.md"
    rep.parent.mkdir(parents=True, exist_ok=True)
    rep.write_text("# Voice markers removed\n\nlines=%d\n" % hits, encoding="utf-8")
    print("RESULT: APPLIED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
