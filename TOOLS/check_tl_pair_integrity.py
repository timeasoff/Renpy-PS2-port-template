#!/usr/bin/env python3
"""check_tl_pair_integrity.py -- структурная целостность tl-пар.

Проверяет: каждая new имеет прежнюю old; число \\n совпадает; тег {#...}
сохранён; наборы тегов JA/RU одинаковы; нет дублей old в бакете.

   python tools/check_tl_pair_integrity.py [--root ПУТЬ] [--chapter КЛЮЧ]
"""
import argparse
import collections
import pathlib
import re

Q = chr(34)
RE_TL = re.compile(r"^\s*(old|new)\s+" + Q + r"((?:[^" + Q + r"\\]|\\.)*)" + Q + r"\s*$")
TAG = re.compile(r"\{#[^}]+\}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", help="корень проекта")
    ap.add_argument("--chapter", help="фильтр по имени файла")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve() if a.root else pathlib.Path(__file__).parent.parent
    base = root / "RENPY_GAME" / "game" / "tl"
    stats = collections.Counter()
    detail = []
    tags_by_lang = {}
    for lang in ("japanese", "russian"):
        tags = set()
        for p in sorted((base / lang).glob("*.rpy")):
            if p.name == "common.rpy" or (a.chapter and a.chapter not in p.name):
                continue
            last = None
            seen = collections.Counter()
            for i, ln in enumerate(p.read_bytes().decode("utf-8").splitlines(), 1):
                m = RE_TL.match(ln)
                if not m:
                    continue
                kw, body = m.group(1), m.group(2)
                t = TAG.findall(body)
                if t:
                    tags.add(t[0])
                if kw == "old":
                    if body in seen:
                        stats["duplicate_old_" + lang] += 1
                        if len(detail) < 20:
                            detail.append("DUP_OLD %s %s:%d" % (lang, p.name, i))
                    seen[body] += 1
                    last = body
                    continue
                if last is None:
                    stats["orphan_new_" + lang] += 1
                    if len(detail) < 20:
                        detail.append("ORPHAN_NEW %s %s:%d" % (lang, p.name, i))
                    last = None
                    continue
                if last.count("\\n") != body.count("\\n"):
                    stats["nl_diff_" + lang] += 1
                    if len(detail) < 20:
                        detail.append("NL_DIFF %s %s:%d" % (lang, p.name, i))
                if TAG.findall(last) != t:
                    stats["tag_diff_" + lang] += 1
                    if len(detail) < 20:
                        detail.append("TAG_DIFF %s %s:%d" % (lang, p.name, i))
                last = None
        tags_by_lang[lang] = tags
    ja, ru = tags_by_lang.get("japanese", set()), tags_by_lang.get("russian", set())
    stats["tag_only_ja"] = len(ja - ru)
    stats["tag_only_ru"] = len(ru - ja)
    for k in sorted(stats):
        print("check_tl_pair_integrity %s: %d" % (k, stats[k]))
    total = sum(stats.values())
    rep = root / "WORKFLOW" / "reports" / "check_tl_pair_integrity.md"
    rep.parent.mkdir(parents=True, exist_ok=True)
    rep.write_text("# TL pair integrity\n\ntotal=%d\n\n%s\n" % (total, "\n".join(detail)), encoding="utf-8")
    print("RESULT: %s" % ("FINDINGS" if total else "OK"))
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())
