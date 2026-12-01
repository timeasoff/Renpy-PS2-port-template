#!/usr/bin/env python3
"""check_old_sync.py -- old в tl не совпадает с EN-базой (перевод не применится).

Сверка по тегу {#...}: из базы берутся все кавычные строки на строке с тегом,
из tl -- значение old. Детектор, rc=1 при находках.

   python tools/check_old_sync.py [--root ПУТЬ] [--chapter КЛЮЧ]
"""
import argparse
import pathlib
import re

Q = chr(34)
RE_TL_OLD = re.compile(r"^\s*old\s+" + Q + r"((?:[^" + Q + r"\\]|\\.)*)" + Q + r"\s*$")
RE_QUOTED = re.compile(Q + r"((?:[^" + Q + r"\\]|\\.)*)" + Q)
TAG = re.compile(r"\{#[^}]+\}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", help="корень проекта")
    ap.add_argument("--chapter", help="фильтр по имени файла")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve() if a.root else pathlib.Path(__file__).parent.parent
    game = root / "RENPY_GAME" / "game"
    base = {}
    for p in game.rglob("*.rpy"):
        if "tl" in p.parts:
            continue
        for ln in p.read_bytes().decode("utf-8").splitlines():
            tags = TAG.findall(ln)
            if tags:
                base.setdefault(tags[0], []).extend(RE_QUOTED.findall(ln))
    missing = mismatch = 0
    detail = []
    for lang in ("japanese", "russian"):
        for p in sorted((game / "tl" / lang).glob("*.rpy")):
            if p.name == "common.rpy" or (a.chapter and a.chapter not in p.name):
                continue
            for i, ln in enumerate(p.read_bytes().decode("utf-8").splitlines(), 1):
                m = RE_TL_OLD.match(ln)
                if not m:
                    continue
                tags = TAG.findall(m.group(1))
                if not tags:
                    continue
                key = tags[0]
                if key not in base:
                    missing += 1
                    if len(detail) < 30:
                        detail.append("MISSING %s %s:%d" % (lang, p.name, i))
                    continue
                body = TAG.sub("", m.group(1)).strip()
                if not any(TAG.sub("", s).strip() == body for s in base[key]):
                    mismatch += 1
                    if len(detail) < 30:
                        detail.append("DIFF %s %s:%d" % (lang, p.name, i))
    print("check_old_sync missing=%d mismatch=%d" % (missing, mismatch))
    rep = root / "WORKFLOW" / "reports" / "check_old_sync.md"
    rep.parent.mkdir(parents=True, exist_ok=True)
    rep.write_text("# old/base mismatch\n\nmissing=%d mismatch=%d\n\n%s\n" %
                   (missing, mismatch, "\n".join(detail)), encoding="utf-8")
    print("RESULT: %s" % ("FINDINGS" if missing or mismatch else "OK"))
    return 1 if missing or mismatch else 0


if __name__ == "__main__":
    raise SystemExit(main())
