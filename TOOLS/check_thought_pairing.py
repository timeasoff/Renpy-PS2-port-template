#!/usr/bin/env python3
"""check_thought_pairing.py -- непарные скобки мыслей в new.

Пара часто разнесена по двум соседним записям, поэтому считается баланс
по файлу: висячая закрывающая при балансе 0 и незакрытая в конце файла.
Детектор, rc=1 при находках.

   python tools/check_thought_pairing.py [--root ПУТЬ] [--chapter КЛЮЧ]
"""
import argparse
import pathlib
import re

Q = chr(34)
RE_TL = re.compile(r"^\s*(old|new)\s+" + Q + r"((?:[^" + Q + r"\\]|\\.)*)" + Q + r"\s*$")
PAIRS = (("japanese", chr(0xFF08), chr(0xFF09)), ("russian", "(", ")"))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", help="корень проекта")
    ap.add_argument("--chapter", help="фильтр по имени файла")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve() if a.root else pathlib.Path(__file__).parent.parent
    base = root / "RENPY_GAME" / "game" / "tl"
    total, detail = 0, []
    for lang, op, cl in PAIRS:
        cnt_stray = cnt_unclosed = 0
        for p in sorted((base / lang).glob("*.rpy")):
            if p.name == "common.rpy" or (a.chapter and a.chapter not in p.name):
                continue
            balance = 0
            for i, ln in enumerate(p.read_bytes().decode("utf-8").splitlines(), 1):
                m = RE_TL.match(ln)
                if not m or m.group(1) != "new":
                    continue
                b = m.group(2)
                before = balance
                balance += b.count(op) - b.count(cl)
                if balance < 0:
                    cnt_stray += 1
                    if len(detail) < 20:
                        detail.append("STRAY %s %s:%d" % (lang, p.name, i))
                    balance = 0
                elif before == 0 and b.count(op) > 0 and b.count(cl) == 0:
                    cnt_unclosed += 1
                    if len(detail) < 20:
                        detail.append("OPEN %s %s:%d" % (lang, p.name, i))
            if balance > 0:
                cnt_unclosed += 1
                if len(detail) < 20:
                    detail.append("EOF_OPEN %s %s" % (lang, p.name))
        total += cnt_stray + cnt_unclosed
        print("check_thought_pairing %s stray=%d unclosed=%d" % (lang, cnt_stray, cnt_unclosed))
    rep = root / "WORKFLOW" / "reports" / "check_thought_pairing.md"
    rep.parent.mkdir(parents=True, exist_ok=True)
    rep.write_text("# Thought bracket balance\n\ntotal=%d\n\n%s\n" % (total, "\n".join(detail)), encoding="utf-8")
    print("RESULT: %s" % ("FINDINGS" if total else "OK"))
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())
