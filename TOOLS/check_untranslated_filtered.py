#!/usr/bin/env python3
"""check_untranslated_filtered.py -- new == old, кроме пунктуации/тегов.

Строки без букв (……, ???, теги) не считаются непереведёнными.

   python tools/check_untranslated_filtered.py [--root ПУТЬ] [--chapter КЛЮЧ]
"""
import argparse
import pathlib
import re
import unicodedata

Q = chr(34)
RE_TL = re.compile(r"^\s*(old|new)\s+" + Q + r"((?:[^" + Q + r"\\]|\\.)*)" + Q + r"\s*$")
TAG = re.compile(r"\{[^}]*\}")


def has_letters(s):
    return any(unicodedata.category(ch).startswith("L") for ch in TAG.sub("", s))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", help="корень проекта")
    ap.add_argument("--chapter", help="фильтр по имени файла")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve() if a.root else pathlib.Path(__file__).parent.parent
    base = root / "RENPY_GAME" / "game" / "tl"
    total, detail = 0, []
    for lang in ("japanese", "russian"):
        cnt = 0
        for p in sorted((base / lang).glob("*.rpy")):
            if p.name == "common.rpy" or (a.chapter and a.chapter not in p.name):
                continue
            last = None
            for i, ln in enumerate(p.read_bytes().decode("utf-8").splitlines(), 1):
                m = RE_TL.match(ln)
                if not m:
                    continue
                if m.group(1) == "old":
                    last = m.group(2)
                    continue
                if last is not None and last == m.group(2) and has_letters(last):
                    cnt += 1
                    if len(detail) < 20:
                        detail.append("%s %s:%d %s" % (lang, p.name, i, last[:70]))
                last = None
        total += cnt
        print("check_untranslated_filtered %s: %d" % (lang, cnt))
    rep = root / "WORKFLOW" / "reports" / "check_untranslated_filtered.md"
    rep.parent.mkdir(parents=True, exist_ok=True)
    rep.write_text("# Untranslated (filtered)\n\ntotal=%d\n\n%s\n" % (total, "\n".join(detail)), encoding="utf-8")
    print("RESULT: %s" % ("FINDINGS" if total else "OK"))
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())
