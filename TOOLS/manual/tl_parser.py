#!/usr/bin/env python3
"""Collect Ren'Py translate <language> strings blocks into one JSON file and restore them."""

from __future__ import annotations

import argparse
import ast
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


def quote_renpy_string(value: str) -> str:
    """Serialize text as a valid double-quoted Ren'Py/Python string literal."""
    return json.dumps(value, ensure_ascii=False)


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


def reverse_json(json_path: Path, output_dir: Path, overwrite: bool) -> None:
    data = load_bundle(json_path)
    relative_file = PurePosixPath(data["source"]["file"])
    entries = data["entries"]

    languages = sorted(data["source"].get("languages", []))
    if not languages:
        raise TranslationError("В JSON нет ни одного перевода для восстановления.")

    generated = 0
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
            raise TranslationError(
                f"Файл уже существует: {target}. Для перезаписи укажите --overwrite."
            )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        print(f"{language}: восстановлено {count} пар -> {target}")
        generated += 1

    print(f"\nГотово: создано файлов: {generated}. Каталог: {output_dir}")
    print("Восстановлены только записи, присутствующие в выбранном JSON-диапазоне.")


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
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    # --root (или автоопределение от расположения скрипта) задаёт корень проекта;
    # явные --tl-dir/--output/--output-dir всегда приоритетнее производных от него.
    root = Path(args.root).expanduser().resolve() if args.root else PROJECT_ROOT

    try:
        if args.reverse:
            json_path = Path(args.reverse).expanduser().resolve()
            output_dir = (
                resolve_project_path(args.output_dir, root)
                if args.output_dir
                else root / "TOOLS" / "manual" / "reversed"
            )
            reverse_json(json_path, output_dir, args.overwrite)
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

        collect_json(
            file_argument=args.file,
            tl_dir=tl_dir,
            base_language=args.base_language,
            start=args.start,
            end=args.end,
            output=output,
        )
        return 0

    except TranslationError as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
