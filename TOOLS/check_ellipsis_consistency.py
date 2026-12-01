#!/usr/bin/env python3
"""check_ellipsis_consistency.py -- класс многоточия в old vs new.

Классы: THREE_DOTS ('...'), SINGLE ('…'), DOUBLE ('……' / '‥‥' / '‥‥‥‥').
Детектор: сообщает пары, где классы различаются. Возможен осознанный стиль
перевода -- решение принимает человек, не скрипт.

   python tools/check_ellipsis_consistency.py [--root ПУТЬ] [--chapter КЛЮЧ]
"""
import argparse
import pathlib
import re

Q = chr(34)
RE_TL = re.compile(r"^\s*(old|new)\s+" + Q + r"((?:[^" + Q + r"\\]|\\.)*)" + Q + r"\s*$")


def cls(s):
    if "..." in s:
        return "THREE_DOTS"
    if "……" in s or "‥‥" in s:
        return "DOUBLE"
    if "…" in s or "‥" in s:
        return "SINGLE"
    return ""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", help="корень проекта")
    ap.add_argument("--chapter", help="фильтр по имени файла")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve() if a.root else pathlib.Path(__file__).parent.parent
    base = root / "RENPY_GAME" / "game" / "tl"
    total = 0
    detail = []
    for lang in ("japanese", "russian"):
        cnt = 0
        for p in sorted((base / lang).glob("*.rpy")):
            if p.name == "common.rpy" or (a.chapter and a.chapter not in p.name):
                continue
            last_old = None
            for i, ln in enumerate(p.read_bytes().decode("utf-8").splitlines(), 1):
                m = RE_TL.match(ln)
                if not m:
                    continue
                if m.group(1) == "old":
                    last_old = m.group(2)
                    continue
                if last_old is None:
                    continue
                co, cn = cls(last_old), cls(m.group(2))
                last_old = None
                if co and cn and co != cn:
                    cnt += 1
                    if len(detail) < 30:
                        detail.append("%s %s:%d %s->%s" % (lang, p.name, i, co, cn))
        total += cnt
        print("check_ellipsis_consistency %s: %d" % (lang, cnt))
    rep = root / "WORKFLOW" / "reports" / "check_ellipsis_consistency.md"
    rep.parent.mkdir(parents=True, exist_ok=True)
    rep.write_text("# Ellipsis class mismatch\n\ntotal=%d\n\n%s\n" % (total, "\n".join(detail)), encoding="utf-8")
    print("RESULT: %s" % ("FINDINGS" if total else "OK"))
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())
