#!/usr/bin/env python3
"""Rename quoted sprite tags in .rpy strictly from an explicit mapping CSV.

Mapping: WORKFLOW/references/sprite_tag_map.csv
Columns: file,old,new,source,notes
  file — path relative to RENPY_GAME/game (tl/ is skipped);
  old  — exact tag to replace (quoted occurrences only);
  new  — exact replacement, filled from evidence;
  source — where the correspondence came from (report/events_full/JA);
  notes — PROVISIONAL / decision text.

Nothing is guessed. Dry-run is the default; --apply writes the files.
"""
import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "RENPY_GAME" / "game"
MAP = ROOT / "WORKFLOW" / "references" / "sprite_tag_map.csv"
REPORT = ROOT / "WORKFLOW" / "reports" / "sprite_rename.md"


def load_rows():
    if not MAP.is_file():
        return []
    with MAP.open("r", encoding="utf-8-sig") as fh:
        lines = (line for line in fh if not line.lstrip().startswith("#"))
        reader = csv.DictReader(lines)
        rows = []
        for row in reader:
            old = (row.get("old") or "").strip()
            new = (row.get("new") or "").strip()
            rel = (row.get("file") or "").strip().replace("\\", "/")
            if not (old and new and rel):
                continue
            if rel.startswith("tl/"):
                continue
            rows.append((rel, old, new,
                         (row.get("source") or "").strip(),
                         (row.get("notes") or "").strip()))
        return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="write replacements")
    ap.add_argument("--map", type=Path, default=MAP, help="mapping CSV path")
    args = ap.parse_args()

    rows = load_rows() if args.map == MAP else []
    if args.map != MAP:
        with args.map.open("r", encoding="utf-8-sig") as fh:
            lines = (line for line in fh if not line.lstrip().startswith("#"))
            rows = []
            for row in csv.DictReader(lines):
                rel = (row.get("file") or "").strip().replace("\\", "/")
                old = (row.get("old") or "").strip()
                new = (row.get("new") or "").strip()
                if old and new and rel and not rel.startswith("tl/"):
                    rows.append((rel, old, new,
                                 (row.get("source") or "").strip(),
                                 (row.get("notes") or "").strip()))

    report = ["# sprite tag rename", "",
              "mode: %s" % ("APPLY" if args.apply else "DRY-RUN"), ""]
    changed_files = 0
    total = 0
    game_root = GAME.resolve()
    for rel, old, new, source, notes in rows:
        target = (GAME / rel).resolve()
        if not str(target).startswith(str(game_root)) or not target.is_file():
            report.append("SKIP %s (file not found or outside game/)" % rel)
            continue
        text = target.read_text(encoding="utf-8")
        needle = '"%s"' % old
        n = text.count(needle)
        if not n:
            report.append("SKIP %s: '%s' not found" % (rel, old))
            continue
        if args.apply:
            target.write_text(text.replace(needle, '"%s"' % new),
                              encoding="utf-8", newline="")
        changed_files += 1
        total += n
        report.append("%s %s: '%s' -> '%s' x%d (source: %s; notes: %s)"
                      % ("WROTE" if args.apply else "DRY  ", rel, old, new,
                         n, source or "-", notes or "-"))
    report.append("")
    report.append("files=%d replacements=%d" % (changed_files, total))
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(report) + "\n", encoding="utf-8")
    print("sprite tags: mode=%s files=%d replacements=%d report=%s"
          % ("apply" if args.apply else "dry-run", changed_files, total,
             REPORT.relative_to(ROOT)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
