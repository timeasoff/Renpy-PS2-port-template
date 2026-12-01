#!/usr/bin/env python3
"""
check_thought_format.py -- проверка оформления мыслей.

Скрипт 2 из набора механических проверок.

Правило: мысль, которая в JA-источнике взята в скобки, оформляется как
отдельная реплика `th` (курсив задаётся самим персонажем), без скобок и без
подчёркиваний `_..._` в EN/RU. В JA `new` скобки допустимы (канон), но
подчёркивания недопустимы нигде.

Проверяются:
  * EN-строки реплик в RENPY_GAME/game/chapters/** (с --chapter -- только цель);
  * `new` в tl/russian (все файлы, кроме common.rpy);
  * `new` в tl/japanese — только подчёркивания (скобки разрешены).

  python tools/check_thought_format.py [--chapter ЦЕЛЬ]
"""
from __future__ import annotations

import argparse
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
REPORT = ROOT / "WORKFLOW" / "reports" / "check_thought_format.md"

CODE_SPEAKERS = {
    "voice", "scene", "show", "hide", "jump", "call", "with", "define",
    "image", "transform", "play", "stop", "queue", "window", "pause",
    "python", "return", "pass", "if", "elif", "else", "while", "for",
    "translate", "camera", "at", "using", "style", "$",
}
RE_SPEAKER = re.compile(r'^\s*(?P<sp>[A-Za-z_][\w.]*)\s+"(?P<body>.*)"\s*$')
RE_BARE = re.compile(r'^\s*"(?P<body>.*)"\s*$')
RE_TL = re.compile(r'^\s*(?P<kw>old|new)\s+"(?P<body>.*)"\s*$')
TAG = re.compile(r"\{#[^}]*\}")


def read_text(p: Path) -> str:
    return p.read_bytes().decode("utf-8")


def violations(body: str, allow_parens: bool) -> list[str]:
    text = TAG.sub("", body).strip()
    out = []
    if (text.startswith("_(") and text.endswith(")_")) or (
            text.startswith("_") and text.endswith("_") and
            "(" in text and ")" in text):
        out.append("UNDERSCORE_WRAPPED")
    if not allow_parens and text.startswith("(") and text.endswith(")"):
        out.append("PAREN_WRAPPED")
    return out


def fix_body(body: str, allow_parens: bool) -> str:
    """Убрать подчёркивания и внешние скобки вокруг тела мысли (EN/RU)."""
    m = TAG.fullmatch(body)
    if m:
        return body
    # извлечь префикс/суффикс тегов
    tags_prefix = re.match(r"^(\{#[^}]*\})*", body)
    pre = tags_prefix.group(0) if tags_prefix else ""
    rest = body[len(pre):]
    tags_suffix = re.match(r"^(\{#[^}]*\})*$", rest)
    suf = ""
    core = rest
    if tags_suffix:
        m2 = re.match(r"^(.*?)(\{#[^}]*\})*$", rest)
        if m2:
            core = m2.group(1)
            suf = m2.group(2) or ""
    text = core.strip()
    changed = False
    if text.startswith("_(") and text.endswith(")_"):
        core = core[2:-2].strip()
        changed = True
    elif text.startswith("_") and text.endswith("_") and "(" in text and ")" in text:
        core = core.strip("_").strip()
        changed = True
    if not allow_parens and text.startswith("(") and text.endswith(")"):
        core = core[1:-1].strip()
        changed = True
    if changed:
        return pre + core + suf
    return body


def main() -> int:
    ensure_safe_output()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--chapter", help="цель (см. tools/targets.py); по умолчанию все главы")
    ap.add_argument("--apply", action="store_true", help="исправить: убрать _ и скобки вокруг мыслей в EN/RU")
    args = ap.parse_args()

    errors: list[str] = []
    checked = 0
    fixed = 0

    # EN dialogue
    try:
        files = resolve_target(ROOT, args.chapter).files if args.chapter else sorted(CHAPTERS.rglob("*.rpy"))
    except TargetError as e:
        safe_print("BAD_TARGET: %s" % e)
        return 2
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        lines = read_text(p).split("\n")
        out_lines = list(lines)
        for i, ln in enumerate(lines, 1):
            m = RE_SPEAKER.match(ln)
            if m and m.group("sp") in CODE_SPEAKERS:
                continue
            body = m.group("body") if m else (RE_BARE.match(ln).group("body") if RE_BARE.match(ln) else None)
            if body is None:
                continue
            checked += 1
            for v in violations(body, allow_parens=False):
                errors.append("[%s] %s:%d EN %s: %s" % (v, rel, i, body[:70]))
            if args.apply:
                new_body = fix_body(body, allow_parens=False)
                if new_body != body:
                    fixed += 1
                    if m:
                        out_lines[i - 1] = ln[: m.start("body")] + new_body + ln[m.end("body"):]
                    else:
                        bm = RE_BARE.match(ln)
                        out_lines[i - 1] = ln[: bm.start("body")] + new_body + ln[bm.end("body"):]
        if args.apply:
            p.write_text("\n".join(out_lines), encoding="utf-8")

    # RU and JA translations
    for lang, allow_parens in (("russian", False), ("japanese", True)):
        for p in sorted((TL / lang).glob("*.rpy")):
            if p.name == "common.rpy":
                continue
            rel = p.relative_to(ROOT).as_posix()
            lines = read_text(p).split("\n")
            out_lines = list(lines)
            for i, ln in enumerate(lines, 1):
                m = RE_TL.match(ln)
                if not m or m.group("kw") != "new":
                    continue
                checked += 1
                body = m.group("body")
                for v in violations(body, allow_parens=allow_parens):
                    errors.append("[%s] %s:%d %s: %s" % (v, rel, i, lang.upper(), body[:70]))
                if args.apply and allow_parens is False:
                    new_body = fix_body(body, allow_parens=False)
                    if new_body != body:
                        fixed += 1
                        out_lines[i - 1] = ln[: m.start("body")] + new_body + ln[m.end("body"):]
            if args.apply:
                p.write_text("\n".join(out_lines), encoding="utf-8")

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Формат мыслей", "",
        "checked=%d errors=%d fixed=%d" % (checked, len(errors), fixed), "",
    ] + errors
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    safe_print("checked=%d errors=%d fixed=%d report=%s" % (checked, len(errors), fixed, REPORT.relative_to(ROOT)))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
