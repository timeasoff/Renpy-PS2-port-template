#!/usr/bin/env python3
"""check_punctuation_tail.py -- разный класс конечного знака в old и new.

Классы: QUESTION, EXCLAM, DOT, ELLIPSIS, TILDE, OTHER. Пункты меню без знака
могут быть осознанным решением -- решение принимает человек.

   python tools/check_punctuation_tail.py [--root ПУТЬ] [--chapter КЛЮЧ]
"""
import argparse
import pathlib
import re

Q = chr(34)
RE_TL = re.compile(r"^\s*(old|new)\s+" + Q + r"((?:[^" + Q + r"\\]|\\.)*)" + Q + r"\s*$")
TAG = re.compile(r"\{[^}]*\}")


def klass(s):
    s = TAG.sub("", s).rstrip()
    if not s:
        return "OTHER"
    c = s[-1]
    if c in "?？":
        return "QUESTION"
    if c in "!！":
        return "EXCLAM"
    if c == ".":
        return "DOT"
    if c in "…‥":
        return "ELLIPSIS"
    if c in "~～":
        return "TILDE"
    return "OTHER"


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
                if last is not None:
                    co, cn = klass(last), klass(m.group(2))
                    if co != "OTHER" and cn != "OTHER" and co != cn:
                        cnt += 1
                        if len(detail) < 20:
                            detail.append("%s %s:%d %s->%s" % (lang, p.name, i, co, cn))
                last = None
        total += cnt
        print("check_punctuation_tail %s: %d" % (lang, cnt))
    rep = root / "WORKFLOW" / "reports" / "check_punctuation_tail.md"
    rep.parent.mkdir(parents=True, exist_ok=True)
    rep.write_text("# Punctuation tail mismatch\n\ntotal=%d\n\n%s\n" % (total, "\n".join(detail)), encoding="utf-8")
    print("RESULT: %s" % ("FINDINGS" if total else "OK"))
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())
