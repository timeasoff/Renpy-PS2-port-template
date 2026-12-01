#!/usr/bin/env python3
"""
check_duplicate_translations.py -- проверка дублей строк перевода.

Скрипт 3 из набора механических проверок.

ERROR: одна и та же пара `old`/`new` встречается чаще одного раза (в любом
файле tl/<язык>/). Это ломает инструменты и означает потерю identity строки.

INFO: одинаковое `new` у разных `old` — норма (разные реплики переводятся
одинаково); такие строки в отчёте перечисляются, но не считаются ошибкой.

  python tools/check_duplicate_translations.py [--chapter ЦЕЛЬ]
"""
from __future__ import annotations

import argparse
import collections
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
REPORT = ROOT / "WORKFLOW" / "reports" / "check_duplicate_translations.md"
RE_TL = re.compile(r'^\s*(?P<kw>old|new)\s+"(?P<body>.*)"\s*$')


def read_text(p: Path) -> str:
    return p.read_bytes().decode("utf-8")


def main() -> int:
    ensure_safe_output()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--chapter", help="цель (см. tools/targets.py); по умолчанию весь проект")
    args = ap.parse_args()

    allowed = None
    if args.chapter:
        try:
            allowed = set()
            for p in resolve_target(ROOT, args.chapter).files:
                for ln in read_text(p).split("\n"):
                    m = re.match(r'^\s*(?:[A-Za-z_][\w.]*)\s+"(.*)"\s*$', ln)
                    if m:
                        allowed.add(m.group(1))
        except TargetError as e:
            safe_print("BAD_TARGET: %s" % e)
            return 2

    errors: list[str] = []
    info: list[str] = []
    total = 0
    for lang in ("japanese", "russian"):
        pairs = []
        for p in sorted((TL / lang).glob("*.rpy")):
            if p.name == "common.rpy":
                continue
            rel = p.relative_to(ROOT).as_posix()
            lines = read_text(p).split("\n")
            for i, ln in enumerate(lines):
                m = RE_TL.match(ln)
                if not m or m.group("kw") != "old" or i + 1 >= len(lines):
                    continue
                nn = RE_TL.match(lines[i + 1])
                if not nn or nn.group("kw") != "new":
                    continue
                old, new = m.group("body"), nn.group("body")
                if allowed is not None and old not in allowed:
                    continue
                pairs.append((rel, i + 1, old, new))
        total += len(pairs)

        by_pair = collections.defaultdict(list)
        by_new = collections.defaultdict(list)
        for rel, i, old, new in pairs:
            by_pair[(old, new)].append((rel, i))
            by_new[new].append(old)
        for (old, new), places in sorted(by_pair.items()):
            if len(places) > 1:
                errors.append("[DUP_PAIR] %s: old=%s new=%s at %s" % (
                    lang.upper(), old[:60], new[:60],
                    ", ".join("%s:%d" % p for p in places[:4])))
        repeated = {n: v for n, v in by_new.items() if len(v) > 1}
        info.append("%s: pairs=%d duplicate_pairs=%d repeated_new=%d" % (
            lang, len(pairs), sum(1 for e in errors if e.startswith("[DUP_PAIR] %s:" % lang.upper())),
            len(repeated)))
        for new, olds in sorted(repeated.items(), key=lambda kv: -len(kv[1]))[:10]:
            info.append("  %s new=%s x%d" % (lang, repr(new[:50]), len(olds)))

    lines = ["# Дубли строк перевода", "", "pairs=%d errors=%d" % (total, len(errors)), ""]
    lines += info + [""] + errors
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    safe_print("pairs=%d errors=%d report=%s" % (total, len(errors), REPORT.relative_to(ROOT)))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
