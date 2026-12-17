#!/usr/bin/env python3
"""Collect Ren'Py translate <language> strings blocks into one JSON file and restore them.

Workflow for editing original strings: collect writes each entry's source_refs
(positions in game/**/*.rpy outside tl/). Edit "english" values in the JSON, then
run `--reverse JSON --sources` to regenerate the .rpy translation files AND patch
the edited originals back into the scripts that use them. `--dry-run` previews both.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Any


def find_project_root() -> Path:
    """Find the Ren'Py project root from the script's location (parent of TOOLS/)."""
    script_dir = Path(__file__).resolve().parent
    for candidate in [script_dir, *script_dir.parents]:
        if (candidate / "RENPY_GAME" / "game" / "tl").is_dir():
            return candidate.resolve()
    # Expected layout is <project>/TOOLS/manual/this_script.py.
    return script_dir.parent.parent.resolve()


PROJECT_ROOT = find_project_root()

HEADER_RE = re.compile(
    r"^(?P<indent>[ \t]*)translate[ \t]+(?P<language>[A-Za-z0-9_-]+)[ \t]+strings[ \t]*:[ \t]*(?:#.*)?$"
)
COMMAND_RE = re.compile(r"^(?P<indent>[ \t]*)(?P<kind>old|new)\b(?P<rest>.*)$")
PREFIX_RE = re.compile(r"(?i:br|rb|r|u|b)?")


class TranslationError(Exception):
    """A user-facing parsing or conversion error."""


def resolve_project_path(value: str | Path, root: Path) -> Path:
    path = Path(value).expanduser()
    return path.resolve() if path.is_absolute() else (root / path).resolve()


def resolve_game_dir(root: Path, tl_dir_arg: str | None = None) -> Path:
    """Locate the Ren'Py game scripts directory for a project root.

    Prefers <root>/RENPY_GAME/game; when that does not exist but an explicit
    --tl-dir does, uses its parent (tl/ normally lives inside the game dir).
    This keeps source positions recorded even when --root points outside the
    project while --tl-dir points at the real translations.
    """
    candidate = (root / "RENPY_GAME" / "game").resolve()
    if candidate.is_dir():
        return candidate
    if tl_dir_arg:
        tl = resolve_project_path(tl_dir_arg, root)
        if tl.is_dir():
            return tl.parent.resolve()
    return candidate


def _find_literal_end(text: str, allow_more_lines: bool) -> tuple[int, bool]:
    """Return (end position, needs_more_lines) for a Python-style string literal."""
    start = len(text) - len(text.lstrip())
    candidate = text[start:]
    prefix_match = PREFIX_RE.match(candidate)
    prefix_len = prefix_match.end() if prefix_match else 0
    quote_pos = prefix_len

    if quote_pos >= len(candidate) or candidate[quote_pos] not in ("'", '"'):
        raise TranslationError("ожидалась строка в кавычках после old/new")

    quote = candidate[quote_pos]
    triple = candidate.startswith(quote * 3, quote_pos)
    delimiter = quote * (3 if triple else 1)
    i = quote_pos + len(delimiter)

    while i < len(candidate):
        if candidate[i] == "\\":
            # A backslash escapes the next character (including a quote/newline).
            i += 2
            continue
        if candidate.startswith(delimiter, i):
            return start + i + len(delimiter), False
        if not triple and candidate[i] in "\r\n":
            raise TranslationError("строка в одинарных/двойных кавычках неожиданно перенесена на новую строку")
        i += 1

    if triple and allow_more_lines:
        return -1, True
    raise TranslationError("не найдена закрывающая кавычка в строковом литерале")


def read_renpy_string(lines: list[str], line_index: int, rest: str) -> tuple[str, int]:
    """Read a quoted string after an old/new keyword; return value and extra lines consumed."""
    buffer = rest.rstrip("\r\n")
    extra_lines = 0

    while True:
        end, needs_more = _find_literal_end(buffer, allow_more_lines=True)
        if not needs_more:
            literal_start = len(buffer) - len(buffer.lstrip())
            literal = buffer[literal_start:end]
            try:
                value = ast.literal_eval(literal)
            except (SyntaxError, ValueError) as exc:
                raise TranslationError(f"не удалось разобрать строку {literal!r}: {exc}") from exc
            if not isinstance(value, str):
                raise TranslationError("old/new должен содержать текстовую строку, а не bytes/другой тип")
            return value, extra_lines

        next_index = line_index + extra_lines + 1
        if next_index >= len(lines):
            raise TranslationError("файл закончился внутри многострочной строки")
        buffer += "\n" + lines[next_index].rstrip("\r\n")
        extra_lines += 1


def parse_translation_file(path: Path, language: str) -> list[dict[str, Any]]:
    """Extract ordered old/new pairs from all translate <language> strings blocks."""
    try:
        content = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise TranslationError(f"{path}: файл не является корректным UTF-8: {exc}") from exc

    lines = content.splitlines(keepends=True)
    result: list[dict[str, str]] = []
    i = 0

    while i < len(lines):
        header_line = lines[i].rstrip("\r\n")
        header = HEADER_RE.match(header_line)
        if not header or header.group("language") != language:
            i += 1
            continue

        header_indent = len(header.group("indent"))
        pending_old: str | None = None
        pending_old_line: int | None = None
        j = i + 1

        while j < len(lines):
            raw_line = lines[j].rstrip("\r\n")
            stripped = raw_line.strip()

            if not stripped or stripped.startswith("#"):
                j += 1
                continue

            indent = len(raw_line) - len(raw_line.lstrip(" \t"))
            if indent <= header_indent:
                break

            command = COMMAND_RE.match(raw_line)
            if not command:
                j += 1
                continue

            try:
                value, extra_lines = read_renpy_string(lines, j, command.group("rest"))
            except TranslationError as exc:
                raise TranslationError(f"{path}:{j + 1}: {exc}") from exc

            if command.group("kind") == "old":
                if pending_old is not None:
                    print(
                        f"Предупреждение: {path}:{j + 1}: встретился old до new; предыдущая пара пропущена.",
                        file=sys.stderr,
                    )
                pending_old = value
                pending_old_line = j + 1
            else:  # new
                if pending_old is None:
                    print(
                        f"Предупреждение: {path}:{j + 1}: new без предшествующего old пропущен.",
                        file=sys.stderr,
                    )
                else:
                    result.append(
                        {"english": pending_old, "translation": value, "line": pending_old_line}
                    )
                    pending_old = None

            j += extra_lines + 1

        if pending_old is not None:
            print(
                f"Предупреждение: {path}: последний old в блоке не имеет соответствующего new.",
                file=sys.stderr,
            )

        # j points to the next top-level statement; continue scanning from there.
        i = j

    return result


def find_language_files(tl_dir: Path, file_argument: str) -> tuple[str, dict[str, Path]]:
    """Find the requested file in each language folder under RENPY_GAME/game/tl."""
    if not tl_dir.is_dir():
        raise TranslationError(f"Папка переводов не найдена: {tl_dir}")

    requested = PurePosixPath(file_argument.replace("\\", "/"))
    if requested.is_absolute() or ".." in requested.parts:
        raise TranslationError("--file должен быть относительным путём внутри языковой папки, без '..'")

    files: dict[str, Path] = {}
    relative_paths: dict[str, str] = {}

    for language_dir in sorted((p for p in tl_dir.iterdir() if p.is_dir()), key=lambda p: p.name.lower()):
        if len(requested.parts) > 1:
            candidate = language_dir.joinpath(*requested.parts)
            matches = [candidate] if candidate.is_file() else []
        else:
            matches = sorted(
                (p for p in language_dir.rglob(requested.name) if p.is_file()),
                key=lambda p: str(p).lower(),
            )

        if len(matches) > 1:
            choices = ", ".join(str(p.relative_to(language_dir)).replace("\\", "/") for p in matches)
            raise TranslationError(
                f"В {language_dir.name} найдено несколько файлов с именем {requested.name}: {choices}. "
                "Укажите относительный путь, например --file chapter/dialogs.rpy"
            )
        if matches:
            files[language_dir.name] = matches[0]
            relative_paths[language_dir.name] = matches[0].relative_to(language_dir).as_posix()

    if not files:
        raise TranslationError(f"Файл {file_argument!r} не найден ни в одной языковой папке {tl_dir}")

    distinct_paths = set(relative_paths.values())
    if len(distinct_paths) > 1:
        details = "; ".join(f"{lang}: {rel}" for lang, rel in relative_paths.items())
        raise TranslationError(
            "В языковых папках у найденных файлов отличаются относительные пути: " + details
            + ". Укажите общий относительный путь через --file."
        )

    relative_file = next(iter(distinct_paths))
    return relative_file, files


def collect_json(
    file_argument: str,
    tl_dir: Path,
    base_language: str,
    start: int,
    end: int | None,
    output: Path,
    source_index: dict[str, list[dict[str, Any]]] | None = None,
) -> None:
    relative_file, language_files = find_language_files(tl_dir, file_argument)
    parsed: dict[str, list[dict[str, str]]] = {}

    for language, path in language_files.items():
        entries = parse_translation_file(path, language)
        parsed[language] = entries
        print(f"{language}: найдено {len(entries)} пар old/new ({path})")

    if not parsed:
        raise TranslationError("Не найдено ни одного файла с переводами.")

    if base_language not in parsed:
        fallback = sorted(parsed)[0]
        print(
            f"Предупреждение: базовый язык {base_language!r} не найден; "
            f"для порядка записей используется {fallback!r}.",
            file=sys.stderr,
        )
        base_language = fallback

    keyed: dict[str, dict[str, str]] = {}
    ordered_keys: dict[str, list[str]] = {}
    for language, pairs in parsed.items():
        # Собираем все строки, на которых встречается ключ old, чтобы указать
        # в ошибке каждое повторение, а не только первое.
        occurrences: dict[str, list[int]] = {}
        for pair in pairs:
            line = pair.get("line")
            if isinstance(line, int):
                occurrences.setdefault(pair["english"], []).append(line)

        duplicates = {key: lines for key, lines in occurrences.items() if len(lines) > 1}
        if duplicates:
            source = language_files.get(language)
            location = f" в файле {source}" if source else ""
            details = "; ".join(
                f"{key!r} (строки: {', '.join(str(n) for n in sorted(lines))})"
                for key, lines in sorted(duplicates.items(), key=lambda item: min(item[1]))
            )
            verb = "найден повторяющийся ключ old" if len(duplicates) == 1 else "найдены повторяющиеся ключи old"
            raise TranslationError(
                f"В {language!r}{location} {verb}: {details}. "
                "Ren'Py требует уникальности строковых ключей; проверьте текст и теги вида {#ver1}."
            )

        language_entries: dict[str, str] = {}
        language_order: list[str] = []
        for pair in pairs:
            english = pair["english"]
            language_entries[english] = pair["translation"]
            language_order.append(english)
        keyed[language] = language_entries
        ordered_keys[language] = language_order

    # The base language determines order. Exact English source strings are
    # unique keys; Ren'Py disambiguation tags such as {#ver1} remain part of the key.
    all_keys: list[str] = list(ordered_keys[base_language])
    seen = set(all_keys)
    for language in sorted(ordered_keys):
        if language == base_language:
            continue
        for english in ordered_keys[language]:
            if english not in seen:
                all_keys.append(english)
                seen.add(english)

    merged: list[dict[str, Any]] = []
    for index, english in enumerate(all_keys):
        entry: dict[str, Any] = {
            "index": index,
            "english": english,
        }
        for language in parsed:
            if english in keyed[language]:
                if language in entry:
                    raise TranslationError(
                        f"Имя языка {language!r} конфликтует со служебным полем JSON."
                    )
                entry[language] = keyed[language][english]
        merged.append(entry)

    # Record where each original string is used in the game scripts, so that
    # `--reverse --sources` can later replace edited originals back in place.
    if source_index is not None:
        for entry in merged:
            refs = source_index.get(entry["english"])
            if not refs:
                continue
            value_hash = literal_hash(entry["english"])
            entry["source_refs"] = [
                {"file": ref["file"], "line": ref["line"], "hash": value_hash}
                for ref in refs
            ]

    total = len(merged)
    selected = merged[start:end]
    for index, entry in enumerate(selected, start=start):
        entry["index"] = index

    payload = {
        "format": "renpy-translation-bundle",
        "version": 1,
        "source": {
            "file": relative_file,
            "base_language": base_language,
            "languages": sorted(parsed),
        },
        "range": {
            "start": start,
            "end": end,
            "end_exclusive": True,
            "total_entries": total,
            "exported_entries": len(selected),
        },
        "entries": selected,
    }

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"\nГотово: {len(selected)} из {total} блоков записано в {output}")
    print("Языки: " + ", ".join(sorted(parsed)))
    if source_index is None:
        print(
            "ВНИМАНИЕ: позиции original-строк НЕ записаны (каталог игровых скриптов не найден) — "
            "--reverse --sources не сможет заменять строки в скриптах. Пересоберите бандл после исправления путей.",
            file=sys.stderr,
        )
    else:
        with_refs = sum(1 for entry in selected if "source_refs" in entry)
        if with_refs:
            print(
                f"Позиции original-строк в игровых скриптах записаны для {with_refs} из {len(selected)} записей "
                "(используются --reverse --sources)."
            )
        else:
            print(
                "ВНИМАНИЕ: ни для одной записи не найдены позиции в игровых скриптах — "
                "--reverse --sources не сможет заменять строки. Проверьте, что сборка шла из скриптов этого проекта.",
                file=sys.stderr,
            )


def quote_renpy_string(value: str) -> str:
    """Serialize text as a valid double-quoted Ren'Py/Python string literal."""
    return json.dumps(value, ensure_ascii=False)


SOURCE_LITERAL_RE = re.compile(r'"(?:[^"\\]|\\.)*"')


def decode_rpy_literal(literal: str) -> str | None:
    """Decode a double-quoted .rpy literal to its string value, or None if not possible."""
    try:
        value = ast.literal_eval(literal)
    except (SyntaxError, ValueError):
        return None
    return value if isinstance(value, str) else None


def literal_hash(value: str) -> str:
    """Stable short hash of a decoded string value; used to detect stale positions."""
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:12]


def scan_source_literals(game_dir: Path) -> dict[str, list[dict[str, Any]]]:
    """Index decoded string literals in game scripts (outside tl/) by their value.

    Returns {value: [{"file": relative posix path, "line": 1-based}]}. These positions
    are stored in the bundle as source_refs so that --reverse --sources can later
    replace edited original strings back in the scripts that use them.
    """
    index: dict[str, list[dict[str, Any]]] = {}
    for path in sorted(game_dir.rglob("*.rpy")):
        rel = path.relative_to(game_dir)
        if "tl" in rel.parts:
            continue
        try:
            content = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            continue
        for line_no, line in enumerate(content.splitlines(), 1):
            for match in SOURCE_LITERAL_RE.finditer(line):
                value = decode_rpy_literal(match.group(0))
                if value is None:
                    continue
                index.setdefault(value, []).append({"file": rel.as_posix(), "line": line_no})
    return index


def _entry_has_refs(entry: dict[str, Any]) -> bool:
    """True when the entry carries at least one structurally valid source position."""
    refs = entry.get("source_refs")
    if not isinstance(refs, list) or not refs:
        return False
    return any(
        isinstance(ref, dict)
        and isinstance(ref.get("file"), str)
        and isinstance(ref.get("line"), int)
        and isinstance(ref.get("hash"), str)
        for ref in refs
    )


def read_tl_state(game_dir: Path, relative_file: PurePosixPath, languages: list[str]) -> dict[str, Any]:
    """Read the current on-disk tl files: ordered `old` keys with their translations.

    The `old` keys are exactly the strings the game scripts are expected to contain,
    so they recover the script-side text for bundles collected without source_refs.
    """
    order: list[str] = []
    by_old: dict[str, dict[str, str]] = {}
    for language in languages:
        path = game_dir / "tl" / language / Path(*relative_file.parts)
        if not path.is_file():
            continue
        for pair in parse_translation_file(path, language):
            old = pair.get("english")
            new = pair.get("translation")
            if not isinstance(old, str) or not isinstance(new, str):
                continue
            if old not in by_old:
                by_old[old] = {}
                order.append(old)
            by_old[old][language] = new
    return {"order": order, "by_old": by_old}


def pair_with_current_tl(
    entries: list[dict[str, Any]],
    original_field: str,
    tl_state: dict[str, Any],
    bundle_languages: list[str],
) -> dict[int, str]:
    """Recover the script-side text for entries whose stored positions are unusable.

    An entry is paired with a current tl `old` key when its translation values match
    (the "edit original" workflow never touches translations). Paired entries map to
    the current `old` key; entries whose `original` already equals a current key map
    to themselves (nothing to patch). Ambiguous or failed matches stay unpaired.
    Raises TranslationError when the bundle is too far out of sync with the current
    tl for pairing to be trustworthy.
    """
    order: list[str] = tl_state["order"]
    by_old: dict[str, dict[str, str]] = tl_state["by_old"]
    tl_langs = {lang for tr in by_old.values() for lang in tr}
    usable = [lang for lang in bundle_languages if lang in tl_langs]

    pairing: dict[int, str] = {}
    checked = matched = unmatched = ambiguous = 0
    for pos, entry in enumerate(entries):
        original = entry.get(original_field)
        if not isinstance(original, str):
            continue
        is_refless = not _entry_has_refs(entry)
        if is_refless:
            checked += 1
        values = {lang: entry[lang] for lang in usable if isinstance(entry.get(lang), str)}
        if not values:
            if is_refless:
                unmatched += 1
            continue
        candidates: list[str] = []
        for old in order:
            tr = by_old[old]
            common = [lang for lang in values if lang in tr]
            if common and all(tr[lang] == values[lang] for lang in common):
                candidates.append(old)
        if original in candidates:
            pairing[pos] = original
            if is_refless:
                matched += 1
        elif len(candidates) == 1:
            pairing[pos] = candidates[0]
            if is_refless:
                matched += 1
        elif not candidates:
            if is_refless:
                unmatched += 1
        else:
            if is_refless:
                ambiguous += 1
    if checked and order and matched < checked - matched:
        raise TranslationError(
            f"JSON-бандл не соответствует текущим tl: сопоставлено {matched} из {checked} записей без "
            f"зафиксированных позиций (не сопоставлено {unmatched}, неоднозначно {ambiguous}). "
            "Возможно, бандл устарел. Пересоберите его командой сборки: "
            "py ./TOOLS/manual/tl_parser.py --file strings.rpy"
        )
    return pairing


def apply_source_replacements(
    entries: list[dict[str, Any]],
    original_field: str,
    game_dir: Path,
    dry_run: bool,
    pairing: dict[int, str] | None = None,
) -> None:
    """Replace edited original values in game scripts.

    Pass 1 applies the positions recorded by collect (hash-guarded: a position is
    rewritten only when the literal there still decodes to the collected value).
    Entries whose recorded positions are missing or went stale fall back to
    `pairing` — the script-side text recovered from the current tl `old` keys —
    and are patched at every current occurrence of that text. All edits are
    planned against the on-disk state first and deduplicated; files are written
    only at the end.
    """
    pairing = pairing if pairing is not None else {}
    live_index = scan_source_literals(game_dir)

    files: dict[str, list[str]] = {}
    bom: dict[str, bool] = {}
    missing: set[str] = set()

    def ensure(rel: str) -> bool:
        if rel in files:
            return True
        if rel in missing:
            return False
        path = game_dir / rel
        if not path.is_file():
            print(f"Предупреждение: файл не найден: {path} — позиции пропущены.", file=sys.stderr)
            missing.add(rel)
            return False
        try:
            raw = path.read_bytes()
        except OSError as exc:
            raise TranslationError(f"Не удалось прочитать файл {path}: {exc}") from exc
        bom[rel] = raw.startswith(b"\xef\xbb\xbf")
        files[rel] = raw.decode("utf-8-sig").splitlines(keepends=True)
        return True

    # rel -> line -> [(entry_pos, expected_hash, new_literal)]
    plan_refs: dict[str, dict[int, list[tuple[int, str, str]]]] = {}
    refless: list[int] = []
    failed_ref_entries: set[int] = set()
    for pos, entry in enumerate(entries):
        original = entry.get(original_field)
        if not isinstance(original, str):
            continue
        refs = entry.get("source_refs")
        valid = (
            [
                (ref["file"], ref["line"], ref["hash"])
                for ref in refs
                if isinstance(ref, dict)
                and isinstance(ref.get("file"), str)
                and isinstance(ref.get("line"), int)
                and isinstance(ref.get("hash"), str)
            ]
            if isinstance(refs, list)
            else []
        )
        if not valid:
            refless.append(pos)
            continue
        new_literal = quote_renpy_string(original)
        for rel, line_no, value_hash in valid:
            if ensure(rel):
                plan_refs.setdefault(rel, {}).setdefault(line_no, []).append((pos, value_hash, new_literal))
            else:
                failed_ref_entries.add(pos)

    replaced = 0
    stale = 0

    def resolve_plan(
        plan: dict[str, dict[int, list[tuple[int, str, str]]]],
        failed: set[int],
    ) -> None:
        """Match planned (line, hash) positions against the in-memory files."""
        nonlocal replaced, stale
        for rel in sorted(plan):
            lines = files[rel]
            for line_no, expects in sorted(plan[rel].items()):
                if line_no > len(lines):
                    print(f"Предупреждение: {rel}:{line_no}: строка вне файла — пропуск.", file=sys.stderr)
                    stale += len(expects)
                    failed.update(pos for pos, _, _ in expects)
                    continue
                idx = line_no - 1
                line = lines[idx]
                spans = [(m.start(), m.end()) for m in SOURCE_LITERAL_RE.finditer(line)]
                queue = list(expects)
                line_edits: list[tuple[int, int, str]] = []
                for start, end in spans:
                    if not queue:
                        break
                    value = decode_rpy_literal(line[start:end])
                    if value is None or literal_hash(value) != queue[0][1]:
                        continue
                    entry_pos, _, replacement = queue.pop(0)
                    if line[start:end] != replacement:
                        line_edits.append((start, end, replacement))
                        replaced += 1
                if queue:
                    print(
                        f"Предупреждение: {rel}:{line_no}: не совпало ожидаемых значений: {len(queue)} "
                        "(файл изменён с момента сборки?) — пропуск.",
                        file=sys.stderr,
                    )
                    stale += len(queue)
                    failed.update(pos for pos, _, _ in queue)
                if line_edits:
                    edits.setdefault(rel, {}).setdefault(idx, []).extend(line_edits)

    # rel -> line -> [(start, end, replacement)]
    edits: dict[str, dict[int, list[tuple[int, int, str]]]] = {}
    resolve_plan(plan_refs, failed_ref_entries)
        # Pass 2: entries without usable recorded positions, recovered via current tl.
    recovered = no_op = not_in_scripts = unmatched = 0
    plan_fb: dict[str, dict[int, list[tuple[int, str, str]]]] = {}
    fb_failed: set[int] = set()
    for pos in refless + sorted(failed_ref_entries):
        original = entries[pos].get(original_field)
        if not isinstance(original, str):
            continue
        old_value = pairing.get(pos)
        if old_value is None:
            unmatched += 1
            continue
        positions = live_index.get(old_value)
        if not positions:
            not_in_scripts += 1
            continue
        if old_value == original:
            no_op += 1
            continue
        new_literal = quote_renpy_string(original)
        value_hash = literal_hash(old_value)
        planned = False
        for ref in positions:
            if ensure(ref["file"]):
                plan_fb.setdefault(ref["file"], {}).setdefault(ref["line"], []).append(
                    (pos, value_hash, new_literal)
                )
                planned = True
        if planned:
            recovered += 1
        else:
            not_in_scripts += 1
    resolve_plan(plan_fb, fb_failed)
    unmatched += len(fb_failed)

    # Deduplicate identical spans (pass 1 wins on conflicts), apply, then write.
    files_touched: set[str] = set()
    for rel in sorted(edits):
        lines = files[rel]
        for idx in sorted(edits[rel]):
            seen: dict[int, str] = {}
            ordered: list[tuple[int, int, str]] = []
            for start, end, repl in edits[rel][idx]:
                if start in seen:
                    if seen[start] != repl:
                        print(
                            f"Предупреждение: {rel}:{idx + 1}: конфликтующие замены в одной позиции — "
                            "оставлена первая.",
                            file=sys.stderr,
                        )
                    continue
                seen[start] = repl
                ordered.append((start, end, repl))
            new_line = lines[idx]
            for start, end, repl in sorted(ordered, reverse=True):
                new_line = new_line[:start] + repl + new_line[end:]
            if new_line != lines[idx]:
                lines[idx] = new_line
                files_touched.add(rel)

    if not dry_run:
        for rel in sorted(files_touched):
            path = game_dir / rel
            out = "".join(files[rel]).encode("utf-8")
            if bom.get(rel):
                out = b"\xef\xbb\xbf" + out
            try:
                path.write_bytes(out)
            except OSError as exc:
                raise TranslationError(f"Не удалось записать файл {path}: {exc}") from exc

    print(f"\nИгровые скрипты: заменено {replaced} вхождений в {len(files_touched)} файлах; пропущено {stale}.")
    if refless or failed_ref_entries:
        print(
            f"Записи без пригодных позиций ({len(refless)} без позиций в бандле, "
            f"{len(failed_ref_entries)} с устаревшими позициями): "
            f"восстановлено через текущие tl — {recovered}; уже совпадают со скриптами — {no_op}; "
            f"текст не найден в скриптах (вручную) — {not_in_scripts}; "
            f"не сопоставлено (вручную или пересборка бандла) — {unmatched}."
        )
    if dry_run:
        print("[dry-run] файлы не изменены.")


def load_bundle(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise TranslationError(f"Не удалось прочитать JSON {path}: {exc}") from exc

    if data.get("format") != "renpy-translation-bundle" or data.get("version") != 1:
        raise TranslationError("Неизвестный формат JSON. Ожидался renpy-translation-bundle версии 1.")
    if not isinstance(data.get("entries"), list) or not isinstance(data.get("source"), dict):
        raise TranslationError("В JSON отсутствуют корректные поля source/entries.")

    file_value = data["source"].get("file")
    if not isinstance(file_value, str) or not file_value:
        raise TranslationError("В JSON отсутствует source.file.")
    file_path = PurePosixPath(file_value)
    if file_path.is_absolute() or ".." in file_path.parts:
        raise TranslationError("Недопустимый путь source.file в JSON.")

    languages = data["source"].get("languages", [])
    if not isinstance(languages, list) or not all(isinstance(lang, str) for lang in languages):
        raise TranslationError("В source.languages должен находиться список языков.")

    for index, entry in enumerate(data["entries"]):
        if not isinstance(entry, dict) or not isinstance(entry.get("english"), str):
            raise TranslationError(f"Некорректная запись entries[{index}]: поле english должно быть строкой.")
        for language in languages:
            if language in entry and not isinstance(entry[language], str):
                raise TranslationError(f"Некорректный перевод в entries[{index}].{language}: ожидалась строка.")

    return data


def reverse_json(
    json_path: Path,
    output_dir: Path,
    overwrite: bool,
    sources: bool = False,
    game_dir: Path | None = None,
    dry_run: bool = False,
) -> None:
    """Restore language-specific Ren'Py .rpy files from a v1 bundle.

    With sources=True, also replace edited original strings back in the game
    scripts (game/**/*.rpy outside tl/) at the positions recorded during collect.
    """
    data = load_bundle(json_path)
    relative_file = PurePosixPath(data["source"]["file"])
    entries = data["entries"]

    languages = sorted(data["source"].get("languages", []))
    if not languages:
        raise TranslationError("В JSON нет ни одного перевода для восстановления.")

    # With --sources, recover script-side text from the current tl files BEFORE
    # writing anything: if the bundle is too far out of sync, the run aborts
    # cleanly instead of patching scripts with mismatched values.
    pairing: dict[int, str] | None = None
    if sources:
        if game_dir is None or not game_dir.is_dir():
            raise TranslationError(
                f"--sources: папка игровых скриптов не найдена: {game_dir}. "
                "Укажите корень проекта через --root."
            )
        tl_state = read_tl_state(game_dir, relative_file, languages)
        pairing = pair_with_current_tl(entries, "english", tl_state, languages)

    outputs: list[tuple[str, Path, str, int]] = []
    for language in languages:
        lines = [
            "# Generated from a Ren'Py translation JSON bundle.",
            "# Edit the JSON and regenerate this file to update translations.",
            "",
            f"translate {language} strings:",
        ]
        count = 0
        for entry in entries:
            if language not in entry:
                continue
            lines.append(f"    old {quote_renpy_string(entry['english'])}")
            lines.append(f"    new {quote_renpy_string(entry[language])}")
            lines.append("")
            count += 1

        target = output_dir / language / Path(*relative_file.parts)
        if target.exists() and not overwrite:
            if dry_run:
                print(f"Предупреждение: файл уже существует и был бы пропущен: {target}", file=sys.stderr)
            else:
                raise TranslationError(
                    f"Файл уже существует: {target}. Для перезаписи укажите --overwrite."
                )
        outputs.append((language, target, "\n".join(lines).rstrip() + "\n", count))

    for language, target, content, count in outputs:
        if dry_run:
            print(f"{language}: [dry-run] записано бы {count} пар -> {target}")
            continue
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        except OSError as exc:
            raise TranslationError(f"Не удалось записать файл {target}: {exc}") from exc
        print(f"{language}: восстановлено {count} пар -> {target}")

    print(f"\nГотово: файлов к созданию: {len(outputs)}. Каталог: {output_dir}")
    print("Восстановлены только записи, присутствующие в выбранном JSON-диапазоне.")

    if sources:
        print("\nЗамена original-строк в игровых скриптах:")
        apply_source_replacements(entries, "english", game_dir, dry_run, pairing)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Сборщик переводов Ren'Py в JSON и обратная генерация .rpy файлов."
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--file", help="Имя .rpy или относительный путь внутри каждой языковой папки")
    mode.add_argument("--reverse", metavar="JSON", help="Восстановить .rpy файлы из JSON")

    parser.add_argument(
        "--root",
        help="корень проекта (по умолчанию — родитель TOOLS/, рядом с ним RENPY_GAME/game/tl)",
    )
    parser.add_argument(
        "--tl-dir",
        help="папка переводов (по умолчанию: <root>/RENPY_GAME/game/tl; явный путь приоритетнее --root)",
    )
    parser.add_argument(
        "--base-language",
        default="russian",
        help="Язык, определяющий порядок записей (по умолчанию: russian)",
    )
    parser.add_argument("--start", type=int, default=0, help="Начальный индекс блока, включительно (по умолчанию: 0)")
    parser.add_argument("--end", type=int, default=None, help="Конечный индекс, не включительно; по умолчанию до конца файла")
    parser.add_argument(
        "--output",
        help="путь выходного JSON; по умолчанию <root>/TOOLS/manual/json/<имя файла>.json "
             "(явный путь приоритетнее --root)",
    )
    parser.add_argument(
        "--output-dir",
        help=f"каталог для восстановленных языковых папок (по умолчанию: <root>/TOOLS/manual/reversed)",
    )
    parser.add_argument("--overwrite", action="store_true", help="Разрешить перезапись .rpy при обратной генерации")
    parser.add_argument(
        "--sources", action="store_true",
        help="В режиме --reverse также заменить original-строки в игровых скриптах "
             "(RENPY_GAME/game/**/*.rpy, кроме tl/) на отредактированные значения из JSON",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Только показать, что будет изменено; ничего не записывать",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    # --root (или автоопределение от расположения скрипта) задаёт корень проекта;
    # явные --tl-dir/--output/--output-dir всегда приоритетнее производных от него.
    root = Path(args.root).expanduser().resolve() if args.root else PROJECT_ROOT
    game_dir = resolve_game_dir(root, args.tl_dir)

    try:
        if args.reverse:
            json_path = Path(args.reverse).expanduser().resolve()
            output_dir = (
                resolve_project_path(args.output_dir, root)
                if args.output_dir
                else root / "TOOLS" / "manual" / "reversed"
            )
            reverse_json(
                json_path,
                output_dir,
                args.overwrite,
                sources=args.sources,
                game_dir=game_dir,
                dry_run=args.dry_run,
            )
            return 0

        if args.start < 0:
            raise TranslationError("--start не может быть отрицательным.")
        if args.end is not None and args.end < 0:
            raise TranslationError("--end не может быть отрицательным.")
        if args.end is not None and args.end < args.start:
            raise TranslationError("--end должен быть больше или равен --start.")

        tl_dir = (
            resolve_project_path(args.tl_dir, root)
            if args.tl_dir
            else root / "RENPY_GAME" / "game" / "tl"
        )
        if args.output:
            output = resolve_project_path(args.output, root)
        else:
            source_name = Path(args.file.replace("\\", "/")).stem
            output = root / "TOOLS" / "manual" / "json" / f"{source_name}.json"

        # Index literals in the game scripts so positions can be stored in the bundle
        # and later used by `--reverse --sources` to patch edited originals in place.
        source_index = scan_source_literals(game_dir) if game_dir.is_dir() else None
        if source_index is None:
            print(
                f"ВНИМАНИЕ: позиции original-строк НЕ записаны — каталог игровых скриптов не найден: {game_dir}. "
                "Укажите корень проекта через --root или папку переводов через --tl-dir; "
                "без позиций --reverse --sources не сможет заменять строки в скриптах.",
                file=sys.stderr,
            )

        collect_json(
            file_argument=args.file,
            tl_dir=tl_dir,
            base_language=args.base_language,
            start=args.start,
            end=args.end,
            output=output,
            source_index=source_index,
        )
        return 0

    except TranslationError as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
