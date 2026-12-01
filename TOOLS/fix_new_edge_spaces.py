#!/usr/bin/env python3
"""fix_new_edge_spaces.py -- убрать крайние ASCII-пробелы в new.

Не трогает идеографические пробелы U+3000 (они могут быть выравниванием).
По умолчанию dry-run, с --apply -- запись.

   python tools/fix_new_edge_spaces.py [--root ПУТЬ] [--chapter КЛЮЧ] [--apply]
"""
import argparse
import pathlib
import re

Q = chr(34)
RE_TL = re.compile(r"^\s*(old|new)\s+" + Q + r"((?:[^" + Q + r"\\]|\\.)*)" + Q + r"\s*$")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", help="корень проекта")
    ap.add_argument("--chapter", help="фильтр по имени файла")
    ap.add_argument("--apply", action="store_true", help="записать")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve() if a.root else pathlib.Path(__file__).parent.parent
    base = root / "RENPY_GAME" / "game" / "tl"
    hits = 0
    for lang in ("japanese", "russian"):
        for p in sorted((base / lang).glob("*.rpy")):
            if p.name == "common.rpy" or (a.chapter and a.chapter not in p.name):
                continue
            lines = p.read_bytes().decode("utf-8").split("\n")
            local, out = 0, []
            for ln in lines:
                m = RE_TL.match(ln)
                if not m or m.group(1) != "new":
                    out.append(ln)
                    continue
                body = m.group(2)
                new = body.strip(" ")
                if new == body:
                    out.append(ln)
                    continue
                hits += 1
                local += 1
                out.append(ln[:m.start(2) - 1] + Q + new + Q + ln[m.end(2) + 1:])
            if local and a.apply:
                p.write_bytes("\n".join(out).encode("utf-8"))
    print("fix_new_edge_spaces: lines=%d" % hits)
    if not hits:
        print("RESULT: OK")
        return 0
    if not a.apply:
        print("RESULT: CHANGES NEEDED (dry-run; use --apply)")
        return 1
    rep = root / "WORKFLOW" / "reports" / "fix_new_edge_spaces.md"
    rep.parent.mkdir(parents=True, exist_ok=True)
    rep.write_text("# Edge spaces removed\n\nlines=%d\n" % hits, encoding="utf-8")
    print("RESULT: APPLIED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
