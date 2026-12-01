#!/usr/bin/env python3
"""check_language_bucket.py -- поиск строк не того языка в tl-бакете.

JA-бакет: кириллица в new. RU-бакет: кана/кандзи в new.
Детектор (только отчёт), rc=1 при находках.

   python tools/check_language_bucket.py [--root ПУТЬ] [--chapter КЛЮЧ]
"""
import argparse
import pathlib
import re

RE_TL = re.compile(r'^\s*(?P<kw>old|new)\s+"(?P<body>(?:[^"\\]|\\.)*)"\s*$')
KANA = re.compile(r"[\u3041-\u3096\u30a1-\u30fa]")
HAN = re.compile(r"[\u4e00-\u9fff]")
CYR = re.compile(r"[\u0400-\u04ff]")
KINDS = {
    "japanese": (("ja_has_cyrillic", CYR),),
    "russian": (("ru_has_kana", KANA), ("ru_has_han", HAN)),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", help="корень проекта (по умолчанию рядом с TOOLS)")
    ap.add_argument("--chapter", help="фильтр по имени файла")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve() if a.root else pathlib.Path(__file__).parent.parent
    base = root / "RENPY_GAME" / "game" / "tl"
    total = 0
    lines_out = []
    for lang, kinds in KINDS.items():
        for key, pat in kinds:
            hits = 0
            for p in sorted((base / lang).glob("*.rpy")):
                if p.name == "common.rpy" or (a.chapter and a.chapter not in p.name):
                    continue
                for i, ln in enumerate(p.read_bytes().decode("utf-8").splitlines(), 1):
                    m = RE_TL.match(ln)
                    if m and m.group("kw") == "new" and pat.search(m.group("body")):
                        hits += 1
                        if hits <= 20:
                            lines_out.append("%s %s:%d" % (key, p.name, i))
            total += hits
            print("check_language_bucket %s: %d" % (key, hits))
            lines_out.append("%s TOTAL=%d" % (key, hits))
    rep = root / "WORKFLOW" / "reports" / "check_language_bucket.md"
    rep.parent.mkdir(parents=True, exist_ok=True)
    rep.write_text("# Wrong-language strings\n\n" + "\n".join(lines_out) + "\n", encoding="utf-8")
    print("RESULT: %s" % ("FINDINGS" if total else "OK"))
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())
