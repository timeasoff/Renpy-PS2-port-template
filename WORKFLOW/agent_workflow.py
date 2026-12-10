#!/usr/bin/env python3
"""
Оркестратор рабочего процесса порта PS2-новеллы в Ren'Py
(EN-база + перевод RU; фактические параметры переводимой игры — в
WORKFLOW/reports/project_profile.md под обезличенным кодом <PROJECT>).

Внутри два независимых раздела:
PROMPTS - LLM-промпты (PromptInfo): генерация готового задания агенту,
  копирование в буфер обмена и сохранение в agent_prompt.md (корень
  проекта; файл в .gitignore, перезаписывается при каждой генерации);
ACTIONS - детерминированные действия оркестратора (ActionInfo): запускают
  реальные инструменты проекта и НЕ создают LLM-промптов.

Единица работы - часть главы: RENPY_GAME/game/chapters/<N>/script-ch<N>_<M>.rpy
(диапазон глав, соглашения по именованию и дополнительные главы задаются
профилем проекта и фактическими файлами, а не константами этого файла).
Часть выбирается свободной целью, как в TOOLS/chapter_pipeline.py:
номер главы, часть N_M (в т.ч. с буквенным суффиксом), имя файла части,
глава дополнительных сцен.

Основные возможности:
- выбор режима через числовой ввод в консоли;
- выбор части свободной целью; навигация: следующая/предыдущая часть (по
  фактическим файлам главы), следующая глава;
- централизованный контекст проекта (пути, иерархия JA > EN / JA > RU,
  обязательные документы, git, кодировка);
- режимы: первый запуск главы, продолжение, порт части, перевод/редактура,
  голоса, полный аудит, грамматика, стиль, humanizer, решения пользователя,
  прагматический аудит C, Analyzer (две фазы), проверка кодировки;
- SMA (независимый аудит): WORKFLOW/reports/sma/ch<N>/<part>/{a,b,c,precheck,analysis}/,
  результат - .md-файл с JSON-блоком, уникальный run_id на каждый запуск;
- копирование промпта в буфер (base64 -> PowerShell) и сохранение в файл;
- чек-лист фаз части: 13 фаз с отметками [x]/[ ] и evidence из файлов проекта,
  текущая (первая незакрытая) фаза помечена "->"; метки фаз видны и слева от
  названий режимов в меню РЕЖИМЫ;
- охват (scope): "часть" (по умолчанию) либо "вся глава". В охвате "вся глава"
  ПРОВЕРОЧНЫЕ режимы (translate-edit, full-audit, grammar-audit, style-audit,
  humanizer, encoding-check, pragmatic-c, analyzer-phase1, analyzer-phase2)
  гоняются по всем script-файлам главы разом: итоговые разделы пишутся в
  отчёт КАЖДОЙ затронутой части, SMA evidence - в WORKFLOW/reports/sma/ch<N>/chapter/,
  чек-лист агрегируется по всем частям. Режимы порта/голосов/решений на главу
  не накладываются (помечаются (*) и к генерации не допускаются). Переключение
  - п.6 главного меню, выбор "в" в списке частей или --scope chapter;
- неинтерактивный режим: --list, --prompt <id> --chapter ЦЕЛЬ [--part M]
  [--scope part|chapter], --action <id> --chapter ЦЕЛЬ [--part M]
  [--scope part|chapter], --self-test-sma (dry-run).

КОНСОЛЬ: PowerShell здесь cp1251. Японский текст в print()/input() не попадает
(см. say()); тексты промптов выводятся только в файл и в буфер обмена.
Кириллица печатается нормально - её не избегают.

Запускать из корня проекта:
python WORKFLOW/agent_workflow.py
"""
from __future__ import annotations

import base64
import glob as globlib
import json
import os
import re
import subprocess
import sys
import textwrap
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def decoded_source(*parts: str) -> str:
    """Путь в зоне декодированного источника (старые имена — fallback)."""
    new = os.path.join(ROOT, "SOURCE", "decoded_resources", *parts)
    if os.path.exists(new):
        return new
    for legacy in ("decoded_resourses", "converted_resourses"):
        old = os.path.join(ROOT, "SOURCE", legacy, *parts)
        if os.path.exists(old):
            return old
    return new
# Скрипт лежит в WORKFLOW/; инструменты — в TOOLS/.
sys.path.insert(0, os.path.join(ROOT, "TOOLS"))
import targets  # TOOLS/targets.py: разрешение цели (<N> | <N>_<M> | файл | <доп.глава>)

# ============================================================================
# КОНСТАНТЫ
# ============================================================================
TERMINAL_WIDTH = 78

# Готовый промпт-инструкция сохраняется в корне проекта под этим именем
# (строка добавлена в .gitignore, перезаписывается при каждой генерации).
PROMPT_FILE_NAME = "agent_prompt.md"
PROMPT_FILE = os.path.join(ROOT, PROMPT_FILE_NAME)

CHAPTERS_DIR = os.path.join("RENPY_GAME", "game", "chapters")

# Границы глав проекта берутся из фактических папок RENPY_GAME/game/chapters/
# (профиль проекта фиксирует соответствие «проектная глава ↔ глава источника»).
def _numeric_chapter_numbers() -> list[int]:
    folder = os.path.join(ROOT, CHAPTERS_DIR)
    if not os.path.isdir(folder):
        return []
    return sorted(int(name) for name in os.listdir(folder)
                  if name.isdigit() and os.path.isdir(os.path.join(folder, name)))


_CHAPTER_NUMBERS = _numeric_chapter_numbers()
PROJECT_CHAPTER_MIN = _CHAPTER_NUMBERS[0] if _CHAPTER_NUMBERS else 0
PROJECT_CHAPTER_MAX = _CHAPTER_NUMBERS[-1] if _CHAPTER_NUMBERS else 0

# Соответствие «проектная глава ↔ глава источника» задаётся профилем проекта
# (WORKFLOW/reports/project_profile.md). Сдвиг ниже — конвенция шаблона
# (глава без отдельного номера источника); уточняется из профиля/источника.
SOURCE_CHAPTER_OFFSET = 1


def _extra_source_numbers() -> list[int]:
    """Номера глав источника вне соответствия проектным главам (доп. сцены).

    Числа не зашиты: они читаются из фактических имён файлов источника.
    """
    folder = decoded_source("chapters")
    if not os.path.isdir(folder):
        return []
    used = {n + SOURCE_CHAPTER_OFFSET for n in _CHAPTER_NUMBERS}
    found: set[int] = set()
    for name in os.listdir(folder):
        m = re.match(r"chapter_(\d+)_", name)
        if m and name.endswith(".txt"):
            n = int(m.group(1))
            if n not in used:
                found.add(n)
    return sorted(found)


def _number_glob(numbers: list[int]) -> str:
    """Компактный glob-шаблон для набора номеров (например <префикс>[<цифры>])."""
    strs = sorted({str(n) for n in numbers})
    if not strs:
        return "*"
    if len(strs) == 1:
        return strs[0]
    if len({len(s) for s in strs}) == 1:
        prefix = os.path.commonprefix(strs)
        tails = [s[len(prefix):] for s in strs]
        if all(len(t) == 1 for t in tails):
            return prefix + "[" + "".join(tails) + "]"
        return "?" * len(strs[0])
    return "*"

# Плоские бакеты tl/ (AGENTS.md, раздел 6).
TL_LANGS = ("japanese", "russian")
TL_BUCKETS = ("dialogs", "thoughts", "choices", "common",
              "overlays", "characters", "options", "screens")

# Реальные инструменты проекта (TOOLS/).
CHECK_TOOL = os.path.join("TOOLS", "check_project.py")
IMAGE_MAP_TOOL = os.path.join("TOOLS", "build_image_id_map.py")
BG_TOOL = os.path.join("TOOLS", "replace_bg_placeholders.py")
VOICE_TOOL = os.path.join("TOOLS", "media", "audio_converter.py")
IMAGE_MAP_CSV = os.path.join("WORKFLOW", "references", "image_id_map.csv")
PS2_TO_RENPY_CSV = os.path.join("WORKFLOW", "references", "ps2_to_renpy.csv")
STATS_FILE = decoded_source("chapter_stats.json")

# ============================================================================
# УТИЛИТЫ ВЫВОДА
# ============================================================================
def say(text: str = "") -> None:
    """Печать одной строки без риска UnicodeEncodeError.

    Консоль PowerShell здесь cp1251: символы, которых нет в кодировке
    (японский и прочие), заменяются на '?' ТОЛЬКО в самом выводе - в файлы
    и в буфер обмена текст попадает нетронутым. Unicode-стрелка приводится
    к ASCII "->" ради читаемости консоли.
    """
    if not text:
        print()
        return
    text = text.replace("\u2192", "->")
    enc = getattr(sys.stdout, "encoding", None) or "utf-8"
    try:
        text.encode(enc)
    except (UnicodeEncodeError, LookupError):
        text = text.encode(enc, errors="replace").decode(enc, errors="replace")
    print(text)


def separator(char: str = "-", width: int = TERMINAL_WIDTH) -> None:
    """Вывести разделитель."""
    say(char * width)


def print_wrapped(
    text: str,
    width: int = TERMINAL_WIDTH,
    indent: str = "",
) -> None:
    """Вывести текст с автоматическим переносом строк."""
    if not text:
        say()
        return
    for line in text.splitlines():
        if not line.strip():
            say()
            continue
        wrapped = textwrap.wrap(
            line,
            width=max(20, width - len(indent)),
            break_long_words=False,
            break_on_hyphens=False,
        )
        if not wrapped:
            say()
            continue
        for part in wrapped:
            say(indent + part)


# ============================================================================
# МОДЕЛЬ: ГЛАВА + ЧАСТЬ
# ============================================================================
# Единица каталога SMA для охвата «вся глава» (WORKFLOW/reports/sma/ch<N>/<unit>/).
# Не пересекается с единицами частей: они - числа либо имена файлов доп. глав.
CH_SCOPE_SMA_UNIT = "chapter"

# Охваты: одна часть (по умолчанию) либо вся глава целиком.
SCOPE_PART = "part"
SCOPE_CHAPTER = "chapter"


@dataclass
class Chapter:
    """Глава проекта и её часть - единица работы оркестратора.

    chapter - имя папки главы (число либо имя дополнительной главы; конкретный
              перечень — в профиле проекта и фактических папках).
    part    - часть главы ('1', '4b', ...); у первой/единственной части файл
              может не иметь суффикса части; у дополнительной главы part —
              имя файла без расширения.
    scope   - охват: SCOPE_PART (одна часть, по умолчанию) либо SCOPE_CHAPTER
              (вся глава сразу). В охвате «вся глава» поле part - только
              представитель (первая существующая часть): скрипты, отчёты и
              единицы берутся по всем частям главы (см. scope_parts).
    script_name - фактическое имя файла части, если оно известно. Конкретика
              именования берётся из профиля/фактических файлов, а не из
              констант оркестратора.

    Идентификаторы:
      chapter_id = ch<N> для числовых глав, ch<имя> для дополнительных
      part_id    = <chapter_id> для первой части, <chapter_id>_<M> для остальных,
                   имя файла для дополнительной главы.
    part_id совпадает с именем лейбла Ren'Py этой части и с именем каталога
    в WORKFLOW/reports/ и WORKFLOW/reports/sma/.
    Для охвата «вся глава» в заголовках используй scope_object / scope_label,
    в JSON SMA - part_key.
    """
    chapter: str
    part: str = "1"
    scope: str = SCOPE_PART
    script_name: str | None = None

    # --- идентификаторы ---
    @property
    def chapter_id(self) -> str:
        return "chextra" if self.chapter == "extra" else f"ch{self.chapter}"

    @property
    def _is_first_part(self) -> bool:
        """Первая/единственная часть: файл без явного номера части.

        Маркеры '0'/'1' — общая конвенция именования первой части, а не
        ссылка на конкретную главу проекта.
        """
        if self.part in ("0", "1"):
            return True
        if self.script_name:
            return bool(re.fullmatch(r"script-ch\d+\.rpy", self.script_name))
        return False

    @property
    def part_id(self) -> str:
        if self.chapter == "extra":
            return self.part                     # имя файла доп. главы
        if self._is_first_part:
            return self.chapter_id
        return f"{self.chapter_id}_{self.part}"

    @property
    def label(self) -> str:
        """Лейбл Ren'Py этой части (ch<N>, ch<N>_2, ...; extra - имя файла)."""
        return self.part_id

    @property
    def is_chapter_scope(self) -> bool:
        """True - охват «вся глава» (все части сразу, а не одна)."""
        return self.scope == SCOPE_CHAPTER

    @property
    def scope_label(self) -> str:
        """Человекочитаемый идентификатор охвата (заголовки, карточки)."""
        if self.is_chapter_scope:
            return f"{self.chapter_id} (вся глава)"
        return self.part_id

    @property
    def scope_object(self) -> str:
        """Объект работы в родительном падеже: «ЧАСТИ ch<N>_<M>» / «ВСЕЙ ГЛАВЫ ch<N>»."""
        if self.is_chapter_scope:
            return f"ВСЕЙ ГЛАВЫ {self.chapter_id}"
        return f"ЧАСТИ {self.part_id}"

    @property
    def part_key(self) -> str:
        """Значение поля "part" в JSON SMA: часть либо ch<N>/* для главы."""
        if self.is_chapter_scope:
            return f"{self.chapter_id}/*"
        return self.part_id

    @property
    def source_chapter_number(self) -> int | None:
        """Номер главы источника; соответствие уточняется из профиля проекта.

        Сдвиг SOURCE_CHAPTER_OFFSET — конвенция шаблона, не свойство конкретной
        игры; для дополнительной главы отдельного номера нет.
        """
        if not self.chapter.isdigit():
            return None
        return int(self.chapter) + SOURCE_CHAPTER_OFFSET

    @property
    def source_name(self) -> str:
        """Обозначение источника JA для промптов (без японских имён)."""
        if self.source_chapter_number is None:
            return "дополнительные сцены источника (номера — из профиля проекта)"
        return f"chapter_{self.source_chapter_number:02d}"

    @property
    def stats_key(self) -> str:
        """Ключ(и) в chapter_stats.json; для доп. сцен — из фактических файлов."""
        if self.source_chapter_number is None:
            nums = _extra_source_numbers()
            return "|".join(str(n) for n in nums) if nums else "<см. профиль проекта>"
        return str(self.source_chapter_number)

    # --- файлы части ---
    @property
    def script_file_name(self) -> str:
        """Имя файла части: фактическое (если известно) либо по конвенции.

        Ни одна глава не является особым случаем с фиксированным именем:
        для существующей части имя берётся из фактического файла, для ещё
        не созданной — строится из номеров главы и части.
        """
        if self.script_name:
            return self.script_name
        if self.chapter.isdigit():
            folder = os.path.join(ROOT, CHAPTERS_DIR, self.chapter)
            single = f"script-ch{self.chapter}.rpy"     # файл без суффикса части
            if os.path.isfile(os.path.join(folder, single)):
                return single
            return f"script-ch{self.chapter}_{self.part}.rpy"
        return f"{self.part}.rpy"          # имя файла дополнительной главы

    @property
    def script_rel(self) -> str:
        return f"RENPY_GAME/game/chapters/{self.chapter}/{self.script_file_name}"

    @property
    def script_path(self) -> str:
        return os.path.join(ROOT, "RENPY_GAME", "game", "chapters", self.chapter,
                            self.script_file_name)

    @property
    def script_exists(self) -> bool:
        return os.path.isfile(self.script_path)

    @property
    def exists_text(self) -> str:
        return "да" if self.script_exists else "нет"

    # --- отчёты и SMA (единица - базовый номер части) ---
    @property
    def report_unit(self) -> str:
        """Единица отчёта и каталога SMA: базовый числовой номер части.

        Проектная конвенция (WORKFLOW/reports/log.md): отчёт WORKFLOW/reports/ch<N>/<число>.md
        покрывает и буквенные суффиксы (ч.<M><суффикс> - в отчёте <M>);
        для дополнительной главы - имя файла, для первой/единственной части -
        её базовый номер.
        """
        m = re.match(r"(\d+)", self.part)
        return m.group(1) if m else self.part

    @property
    def report_rel(self) -> str:
        return f"WORKFLOW/reports/{self.chapter_id}/{self.report_unit}.md"

    @property
    def report_path(self) -> str:
        return os.path.join(ROOT, "WORKFLOW", "reports", self.chapter_id,
                            f"{self.report_unit}.md")

    @property
    def report_exists(self) -> bool:
        return os.path.isfile(self.report_path)

    # --- охват: части и отчёты текущего охвата ---
    @property
    def scope_parts(self) -> list["Chapter"]:
        """Части, входящие в охват: все части главы либо только эта часть.

        Для охвата «вся глава» у неначатой главы (нет .rpy) возвращается
        сама эта часть - работаем по шаблону первой части.
        """
        if not self.is_chapter_scope:
            return [self]
        return _chapter_files(self) or [self]

    @property
    def scope_units(self) -> list[str]:
        """Единицы отчётов/SMA в охватах (уникальные, в порядке частей)."""
        units: list[str] = []
        for p in self.scope_parts:
            if p.report_unit not in units:
                units.append(p.report_unit)
        return units

    @property
    def scope_report_paths(self) -> list[str]:
        """Абсолютные пути отчётов всех единиц охвата (без дублей)."""
        return [os.path.join(ROOT, "WORKFLOW", "reports", self.chapter_id, f"{u}.md")
                for u in self.scope_units]

    @property
    def log_rel(self) -> str:
        return "WORKFLOW/reports/log.md"

    @property
    def log_path(self) -> str:
        return os.path.join(ROOT, "WORKFLOW", "reports", "log.md")

    # --- источники JA (только глобы: японские имена в командные строки
    #     и в консоль не передаются) ---
    @property
    def source_chapter_glob(self) -> str:
        # Номера дополнительных сцен не зашиты: они выводятся из фактических
        # файлов источника (профиль проекта уточняет их состав).
        pattern = (_number_glob(_extra_source_numbers())
                   if self.source_chapter_number is None
                   else f"{self.source_chapter_number:02d}")
        return f"SOURCE/decoded_resources/chapters/chapter_{pattern}_*.txt"

    @property
    def source_events_glob(self) -> str:
        pattern = (_number_glob(_extra_source_numbers())
                   if self.source_chapter_number is None
                   else f"{self.source_chapter_number:02d}")
        return f"SOURCE/decoded_resources/events_full/chapter_{pattern}_*.txt"

    # --- переводные файлы (оба языка, плоские бакеты) ---
    @property
    def tl_paths(self) -> dict[str, dict[str, str]]:
        """lang -> bucket -> абсолютный путь (japanese и russian)."""
        return {
            lang: {b: os.path.join(ROOT, "RENPY_GAME", "game", "tl", lang, f"{b}.rpy")
                   for b in TL_BUCKETS}
            for lang in TL_LANGS
        }

    # --- каталоги SMA (независимый аудит; единица - report_unit, для охвата
    #     «вся глава» - отдельная единица CH_SCOPE_SMA_UNIT) ---
    @property
    def sma_unit(self) -> str:
        return CH_SCOPE_SMA_UNIT if self.is_chapter_scope else self.report_unit

    @property
    def sma_rel(self) -> str:
        return f"WORKFLOW/reports/sma/{self.chapter_id}/{self.sma_unit}"

    def sma_dir(self, kind: str) -> str:
        return os.path.join(ROOT, "WORKFLOW", "reports", "sma", self.chapter_id,
                            self.sma_unit, kind)

    # --- служебное ---
    def describe(self) -> str:
        """Краткая строка состояния части для консоли (ASCII + кириллица)."""
        if self.is_chapter_scope:
            units = self.scope_units
            reports = sum(1 for u in units if os.path.isfile(
                os.path.join(ROOT, "WORKFLOW", "reports", self.chapter_id, f"{u}.md")))
            return (f"{self.scope_label}  (глава {self.chapter}; "
                    f"частей: {len(self.scope_parts)}; "
                    f"отчётов {reports} из {len(units)})")
        return (f"{self.part_id}  (глава {self.chapter}, часть {self.part}; "
                f"скрипт: {self.exists_text}; "
                f"отчёт: {'есть' if self.report_exists else 'нет'})")


def tl_display() -> str:
    """Краткое описание tl-путей для промптов (без длинного перечисления)."""
    return (f"RENPY_GAME/game/tl/<lang>/<bucket>.rpy  (lang: {', '.join(TL_LANGS)}; "
            f"bucket: {', '.join(TL_BUCKETS)})")


# ============================================================================
# ВВОД И НАВИГАЦИЯ
# ============================================================================
def _input(prompt: str) -> str:
    """input() с дружелюбным выходом при EOF (пайп/исчерпанный ввод)."""
    try:
        return input(prompt)
    except EOFError:
        say()
        say("  Ввод закончился - выход.")
        raise SystemExit(0) from None


def ask_int(prompt: str, minimum: int = 0, maximum: int | None = None) -> int:
    """Запросить целое число в допустимом диапазоне."""
    while True:
        try:
            value = int(_input(prompt).strip())
        except ValueError:
            say("  Введите целое число.")
            continue
        if value < minimum or (maximum is not None and value > maximum):
            limit = f"до {maximum}" if maximum is not None else "больше"
            say(f"  Число должно быть не меньше {minimum} и {limit}.")
            continue
        return value


def ask_chapter() -> Chapter:
    """Выбрать часть свободной целью (как в TOOLS/chapter_pipeline.py).

    Формы: <N> | <доп.глава> | <N>_<M> | script-ch<N>_<M>.rpy | <файл доп.главы>,
    путь от корня RENPY_GAME/game/chapters/<N>/script-ch<N>_<M>.rpy. Выбор - в ОДИН ввод:
    цель с частью (<N>_<M>) разрешается сразу; для цели-папки печатается список
    частей с прогрессом, где Enter/номер/«в» (вся глава)/новая цель тоже
    выбирают объект работы. Охват «вся глава» доступен и переключением
    пункта меню «Охват».
    Пустой ввод - полный инвентарь проекта по всем главам.
    """
    say()
    say("Выбор части или охвата")
    separator()
    say()
    _print_target_help()
    say()
    while True:
        raw = (_input("  Цель: ") or "").strip()
        if not raw:
            print_full_inventory()
            say()
            _print_target_help(include_progress=False)
            say()
            continue
        try:
            target = targets.resolve_target(Path(ROOT), raw)
        except targets.TargetError as exc:
            say(f"  {exc}")
            say()
            continue
        chs = _chapters_of_dir(target)
        if not chs:
            say(f"  В цели нет файлов .rpy: {raw}")
            say()
            continue
        ch = chs[0] if len(chs) == 1 else _pick_part(chs)
        say()
        say(f"  Выбрано: {ch.scope_label}")
        return ch


def _chapters_of_dir(t: targets.ResolvedTarget) -> list[Chapter]:
    """Все части цели-папки как Chapter (отсортировано по имени файла)."""
    return [chapter_from_file(t.chapter_dir, f) for f in t.files]


def chapter_from_file(d: Path, f: Path) -> Chapter:
    """Chapter из фактического файла части (папка d, файл f).

    Имя файла запоминается: конкретика именования берётся из источника,
    а не из фиксированных констант для какой-либо главы.
    """
    name = f.name
    m = re.fullmatch(r"script-ch\d+_(.+)\.rpy", name)
    if m:
        return Chapter(chapter=d.name, part=m.group(1), script_name=name)
    # Файл первой/единственной части без суффикса части: номер части
    # выводится из самого имени, а не из номера конкретной главы.
    m = re.fullmatch(r"script-ch(\d+)\.rpy", name)
    if m:
        return Chapter(chapter=d.name, part=m.group(1), script_name=name)
    return Chapter(chapter=d.name, part=f.stem, script_name=name)


def with_scope(ch: Chapter, scope: str) -> Chapter:
    """Та же глава с другим охватом.

    В охвате «вся глава» поле part нормализуется в первую существующую
    часть (представитель): заголовки и навигация не показывают случайно
    выбранную часть как объект работы.
    """
    if scope == SCOPE_CHAPTER:
        parts = _chapter_files(ch)
        part = parts[0].part if parts else ch.part
        script_name = ch.script_name if part == ch.part else (
            parts[0].script_name if parts else None)
        return Chapter(chapter=ch.chapter, part=part, scope=SCOPE_CHAPTER,
                       script_name=script_name)
    return Chapter(chapter=ch.chapter, part=ch.part, scope=SCOPE_PART,
                   script_name=ch.script_name)


def resolve_chapter(raw: str) -> Chapter:
    """Разрешить цель в ОДНУ часть.

    Для цели-папки - первая по порядку часть; пустая папка главы - первая
    часть к созданию (режим first-launch новой главы). Несуществующая часть
    вида N_M при существующей папке главы - часть к созданию (режим port-part
    очередной части: файла ещё нет, имя и границы детерминированы); цель
    без совпадения шаблона N_M и любые прочие цели по-прежнему отклоняются
    резолвером с перечнем доступных файлов.
    """
    try:
        t = targets.resolve_target(Path(ROOT), raw)
    except targets.TargetError:
        m = re.fullmatch(r"(\d+)_([A-Za-z0-9]+)", (raw or "").strip())
        if m:
            folder = Path(ROOT) / "RENPY_GAME" / "game" / "chapters" / m.group(1)
            if folder.is_dir() and not any(folder.glob(
                    f"script-ch{m.group(1)}_{m.group(2)}.rpy")):
                say(f"  Часть {m.group(1)}_{m.group(2)} ещё не создана - "
                    f"цель к созданию (port-part новой части).")
                return Chapter(chapter=m.group(1), part=m.group(2))
        raise
    if not t.files:
        # Глава без файлов: первая часть к созданию.
        return _next_part_synthetic(
            Chapter(chapter=t.chapter_dir.name, part="1"))
    return chapter_from_file(t.chapter_dir, t.files[0])


# --- ПРОГРЕСС (файлы частей / отчёты по единице report_unit) ---
def _plural_word(n: int, one: str, few: str, many: str) -> str:
    """Форма существительного при числе (1 файл, 2 файла, 5 файлов)."""
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def _plural(n: int, one: str, few: str, many: str) -> str:
    """Число с существительным (1 файл, 2 файла, 5 файлов)."""
    return f"{n} {_plural_word(n, one, few, many)}"


def _chapter_dirs_sorted() -> list[Path]:
    """Папки глав в порядке: 0..28 числом, затем non-цифровые (extra)."""
    chapters_dir = Path(ROOT) / "RENPY_GAME" / "game" / "chapters"
    if not chapters_dir.is_dir():
        return []
    dirs = [d for d in chapters_dir.iterdir() if d.is_dir()]

    def key(d: Path):
        return (0, int(d.name)) if d.name.isdigit() else (1, d.name)

    return sorted(dirs, key=key)


def _compact_ranges(names: list[str]) -> str:
    """['4','5','7','8'] -> '4..5, 7..8' (для пустых глав)."""
    nums = sorted(int(x) for x in names if x.isdigit())
    parts: list[str] = []
    i = 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        parts.append(str(nums[i]) if i == j else f"{nums[i]}..{nums[j]}")
        i = j + 1
    rest = [x for x in names if not x.isdigit()]
    return ", ".join(parts + rest)


def chapter_progress(chapter_name: str) -> dict:
    """Прогресс главы: parts - файлы частей, units - единицы отчётов,
    reports - сколько единиц уже имеют отчёт WORKFLOW/reports/ch*/<номер>.md."""
    # Базовый номер нужен только как затравка: реальные части перечисляются
    # по фактическим файлам (_chapter_files), особых глав нет.
    ch = Chapter(chapter=chapter_name, part="1")
    parts = _chapter_files(ch)
    units = {p.report_unit for p in parts}
    reports = sum(1 for u in units if os.path.isfile(
        os.path.join(ROOT, "WORKFLOW", "reports", ch.chapter_id, f"{u}.md")))
    return {"parts": len(parts), "units": len(units), "reports": reports}


def progress_table() -> list[str]:
    """Строки таблицы прогресса: глава | файлы частей | написанные отчёты."""
    rows: list[str] = []
    empty: list[str] = []
    for d in _chapter_dirs_sorted():
        if not list(d.glob("*.rpy")):
            empty.append(d.name)
            continue
        prog = chapter_progress(d.name)
        name = f"глава {d.name}" if d.name.isdigit() else d.name
        n = prog["parts"]
        word = _plural_word(n, "файл", "файла", "файлов")
        rows.append(
            f"    {name:<12}{n:>3} {word:<9}"
            f"отчётов {prog['reports']} из {prog['units']}")
    if empty:
        rows.append(f"    без файлов: {_compact_ranges(empty)}")
    return rows


_TARGET_EXAMPLES = (
    ("<N>", "вся глава - дальше список её частей"),
    ("<N>_<M>", "сразу часть M главы N"),
    ("script-ch<N>_<M>.rpy", "имя файла (ищется по всем главам)"),
    ("<доп.глава>  или  <файл доп.главы>", "глава дополнительных сцен"),
    ("(пусто)", "полный инвентарь проекта"),
)


def _print_target_help(include_progress: bool = True) -> None:
    """Подсказка формата цели; по умолчанию - сразу с таблицей прогресса."""
    say("  Цель одним вводом:")
    for sample, desc in _TARGET_EXAMPLES:
        say(f"    {sample:<21}{desc}")
    if include_progress:
        say()
        say("  Прогресс по главам (файлы частей / написанные отчёты):")
        for row in progress_table():
            say(row)


def _parts_table(chs: list[Chapter]) -> None:
    """Таблица частей: №, часть, файл, строки, голоса, отчёт."""
    say(f"    {'№':>3}  {'часть':<9} {'файл':<19} {'строк':>5} "
        f"{'голосов':>7}  отчёт")
    for i, c in enumerate(chs, 1):
        inv = part_inventory(c)
        mark = "есть" if c.report_exists else "нет"
        say(f"    {i:>3}  {c.part_id:<9} {c.script_file_name:<19} "
            f"{inv['lines']:>5} {inv['voice']:>7}  {c.report_unit}.md: {mark}")


def print_full_inventory() -> None:
    """Полный инвентарь: все главы, все части, строки/голоса/отчёты."""
    say()
    say("  ИНВЕНТАРЬ ПРОЕКТА: все части, строки, голоса, отчёты")
    shown = False
    for d in _chapter_dirs_sorted():
        if not list(d.glob("*.rpy")):
            continue
        shown = True
        prog = chapter_progress(d.name)
        say()
        say(f"  Глава {d.name}: "
            f"{_plural(prog['parts'], 'файл части', 'файла частей', 'файлов частей')}; "
            f"отчётов {prog['reports']} из {prog['units']}")
        _parts_table(_chapter_files(Chapter(chapter=d.name, part="1")))
    if not shown:
        say("  Файлов частей пока нет.")


def _show_parts_list(chs: list[Chapter]) -> None:
    """Список частей главы (таблица с прогрессом каждой части)."""
    say()
    say(f"  Части главы {chs[0].chapter}:")
    _parts_table(chs)


def _pick_part(chs: list[Chapter]) -> Chapter:
    """Выбор части (или всей главы) из списка в ОДИН ввод.

    Enter - первая часть; номер 1..N (0) - часть по номеру; «в»/«вся глава»/
    «*» - охват всей главы; любая другая строка - новая цель (<N>_<M>, файл
    дополнительной главы, путь): если она разрешается в одну часть - сразу
    возвращается, в список - показывается новый список.
    """
    while True:
        _show_parts_list(chs)
        say("    «в» или «*» - вся глава сразу (для проверочных промптов)")
        raw = _input(f"  Выбор (Enter - первая, 1..{len(chs)}, в - вся глава, "
                     f"или цель): ").strip()
        if raw == "":
            return chs[0]
        if raw.lower() in ("в", "вся", "вся глава", "chapter", "all", "*"):
            return with_scope(chs[0], SCOPE_CHAPTER)
        if raw.isdigit():
            n = int(raw)
            if 1 <= n <= len(chs):
                return chs[n - 1]
            if n == 0:
                return chs[0]
            say(f"  Номер вне диапазона 0..{len(chs)}.")
            continue
        try:
            target = targets.resolve_target(Path(ROOT), raw)
        except targets.TargetError as exc:
            say(f"  {exc}")
            continue
        new_chs = _chapters_of_dir(target)
        if not new_chs:
            say(f"  В цели нет файлов .rpy: {raw}")
            continue
        if len(new_chs) == 1:
            return new_chs[0]
        chs = new_chs      # новая цель-папка: показать её список частей


def _natural_key(name: str):
    """Натуральная сортировка имён: ch<N>_2 перед ch<N>_10, _4 перед _4b."""
    return [(1, int(t)) if t.isdigit() else (0, t)
            for t in re.split(r"(\d+)", name)]


def _chapter_files(ch: Chapter) -> list[Chapter]:
    """Все части главы ch по фактическим файлам папки (натуральный порядок)."""
    folder = os.path.join(ROOT, "RENPY_GAME", "game", "chapters", ch.chapter)
    result: list[Chapter] = []
    if os.path.isdir(folder):
        base = Path(folder)
        for name in sorted(os.listdir(folder), key=_natural_key):
            if name.endswith(".rpy"):
                result.append(chapter_from_file(base, base / name))
    return result


def _next_part_synthetic(ch: Chapter) -> Chapter:
    """Первая часть к созданию для главы без файлов.

    Для дополнительной главы имя файла берётся из профиля/фактических файлов;
    здесь используется нейтральный образец.
    """
    if not ch.chapter.isdigit():
        part = "sp_new" if ch.chapter == "extra" else "1"
        return Chapter(chapter=ch.chapter, part=part)
    return Chapter(chapter=ch.chapter, part="1")


def _part_after(ch: Chapter) -> Chapter:
    """Часть к созданию после последней существующей (цифровой номер + 1).

    Для главы extra нумерации частей нет: следующая часть не выводится
    (возвращается та же - навигация "вперёд" у extra не имеет смысла).
    """
    if ch.chapter == "extra":
        return ch
    m = re.match(r"(\d+)", ch.part)
    nxt = str(int(m.group(1)) + 1) if m else "1"
    return Chapter(chapter=ch.chapter, part=nxt)


def navigate_next_part(ch: Chapter) -> Chapter:
    """Следующая часть той же главы (по фактическим файлам; после последней
    существующей - часть к созданию)."""
    chs = _chapter_files(ch)
    if not chs:
        return _next_part_synthetic(ch)
    names = [c.script_file_name for c in chs]
    if ch.script_file_name in names:
        i = names.index(ch.script_file_name)
        if i + 1 < len(chs):
            return chs[i + 1]
        return _part_after(ch)
    return chs[0]


def navigate_prev_part(ch: Chapter) -> Chapter | None:
    """Предыдущая часть той же главы (None - уже первая)."""
    chs = _chapter_files(ch)
    if not chs:
        return None
    names = [c.script_file_name for c in chs]
    if ch.script_file_name not in names:
        return None
    i = names.index(ch.script_file_name)
    return chs[i - 1] if i > 0 else None


def navigate_next_chapter(ch: Chapter) -> Chapter | None:
    """Первая часть следующей главы (None - последняя; extra вне цепочки)."""
    if not ch.chapter.isdigit() or int(ch.chapter) >= PROJECT_CHAPTER_MAX:
        return None
    nxt = Chapter(chapter=str(int(ch.chapter) + 1), part="1")
    chs = _chapter_files(nxt)
    return chs[0] if chs else nxt


# ============================================================================
# ИНВЕНТАРЬ ЧАСТИ (подсчёт строк и реплик; вместо старого инвентаря блоков)
# ============================================================================
def part_inventory(ch: Chapter) -> dict:
    """Подсчёт строк/реплик части: скрипт (строки, voice, menu, jump, label).

    Ничего не пишет и не изменяет; используется в контексте промптов SMA,
    чтобы у аудитора/анализатора была численная картина части.
    """
    info = {
        "exists": ch.script_exists,
        "lines": 0,
        "nonempty": 0,
        "voice": 0,
        "menu": 0,
        "jump": 0,
        "labels": 0,
        "strings": 0,
    }
    if not ch.script_exists:
        return info
    try:
        with open(ch.script_path, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()
    except OSError:
        return info
    info["lines"] = len(lines)
    voice_re = re.compile(r'^\s*voice\s+"')
    str_re = re.compile(r'"(?:[^"\\]|\\.)*"')
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        info["nonempty"] += 1
        if voice_re.match(raw):
            info["voice"] += 1
        if line == "menu:" or (line.endswith(":") and line.startswith("menu")):
            info["menu"] += 1
        if line.startswith("jump "):
            info["jump"] += 1
        if line.startswith("label "):
            info["labels"] += 1
        if str_re.search(raw):
            info["strings"] += 1
    return info


def inventory_text(inv: dict) -> str:
    """Человекочитаемая строка инвентаря части (без японского)."""
    if not inv.get("exists"):
        return "файл части ещё не создан"
    return (f"строк: {inv['lines']} (непустых: {inv['nonempty']}), "
            f"строк со звуком: {inv['voice']}, строк с текстом: {inv['strings']}, "
            f"menu: {inv['menu']}, jump: {inv['jump']}, label: {inv['labels']}")


# ============================================================================
# ОХВАТ «ВСЯ ГЛАВА»: ПЕРЕЧНИ ФАЙЛОВ/ОТЧЁТОВ, СУММАРНЫЙ ИНВЕНТАРЬ
# ============================================================================
def scope_scripts_text(ch: Chapter) -> str:
    """Проверяемые скрипты охвата построчно с отступом (для блока)."""
    return "\n".join(f"  {p.script_rel}" for p in ch.scope_parts)


def scope_area(ch: Chapter) -> str:
    """«этой части» либо «всех частей главы» (для вставки в фразу)."""
    if ch.is_chapter_scope:
        return "всех частей главы"
    return "этой части"


def scope_walk(ch: Chapter) -> str:
    """Как обозначить проход по репликам в приказе промпта."""
    if ch.is_chapter_scope:
        return "по репликам каждой части в порядке её сценария"
    return "по репликам части в порядке сценария"


def scope_noun(ch: Chapter) -> str:
    """«охват» / «часть» в родительном падеже («картина охвата», ...)."""
    if ch.is_chapter_scope:
        return "охвата"
    return "части"


def scope_file_field(ch: Chapter) -> str:
    """Правило поля «file» в JSON SMA (нужно только для главового охвата).

    В охвате «вся глава» номера строк повторяются в разных частях, поэтому
    находка обязана назвать script-файл своей части. Возвращает строку с
    ведущим переводом строки (для вставки в конец списка) либо "".
    """
    if not ch.is_chapter_scope:
        return ""
    return ('\n- в каждой находке обязательно поле "file" - имя script-файла\n'
            "  той части, где находится строка: номера строк разных частей\n"
            "  совпадают, без file находки неразличимы.")


def scope_file_json(ch: Chapter) -> str:
    """Вставка поля «file» в примеры JSON SMA (пусто для охвата «часть»)."""
    if not ch.is_chapter_scope:
        return ""
    return '\n      "file": "<имя script-файла части>",'


def scope_candidate_id(ch: Chapter) -> str:
    """Паттерн candidate_id: с file в главовом охвата (номера строк коллидируют)."""
    if ch.is_chapter_scope:
        return "C-<file>-<line>-<NN>"
    return "C-<line>-<NN>"


def report_in(ch: Chapter) -> str:
    """«в отчёте части X» либо «в отчётах всех частей» (для вставки в фразу)."""
    if ch.is_chapter_scope:
        return "в отчётах всех частей (перечень - в блоке ЕДИНИЦА РАБОТЫ)"
    return f"в отчёте части {ch.report_rel}"


def report_of(ch: Chapter) -> str:
    """Путь одного отчёта либо перечень отчётов охвата (после двоеточия)."""
    if ch.is_chapter_scope:
        return "отчёты всех частей (перечень - в блоке ЕДИНИЦА РАБОТЫ)"
    return ch.report_rel


def scope_reports_text(ch: Chapter) -> str:
    """Отчёты всех единиц охвата построчно с отступом (без дублей)."""
    return "\n".join(f"  WORKFLOW/reports/{ch.chapter_id}/{u}.md"
                     for u in ch.scope_units)


def scope_inventory(ch: Chapter) -> dict:
    """Суммарный инвентарь охвата (по всем частям главы)."""
    total = {"exists": False, "parts": 0, "lines": 0, "nonempty": 0,
             "voice": 0, "menu": 0, "jump": 0, "labels": 0, "strings": 0}
    for p in ch.scope_parts:
        inv = part_inventory(p)
        total["parts"] += 1
        if inv["exists"]:
            total["exists"] = True
        for key in ("lines", "nonempty", "voice", "menu", "jump",
                    "labels", "strings"):
            total[key] += inv[key]
    return total


def scope_inventory_text(ch: Chapter) -> str:
    """Человекочитаемая численная картина охвата (без японского)."""
    if not ch.is_chapter_scope:
        return inventory_text(part_inventory(ch))
    inv = scope_inventory(ch)
    if not inv["exists"]:
        return "файлы частей главы ещё не созданы"
    return (f"частей: {inv['parts']}, строк: {inv['lines']} "
            f"(непустых: {inv['nonempty']}), "
            f"строк со звуком: {inv['voice']}, "
            f"строк с текстом: {inv['strings']}, menu: {inv['menu']}, "
            f"jump: {inv['jump']}, label: {inv['labels']}")


def chapter_scope_context(ch: Chapter) -> str:
    """Блок контекста для охвата «вся глава» (добавляется к project_context).

    Перечни файлов и отчётов уже даны в блоке «ЕДИНИЦА РАБОТЫ» (см.
    _unit_block) - здесь только правила охвата, чтобы не дублировать списки.
    """
    sma_dirs = "\n".join(f"  {d}/" for d in sma_input_dirs(ch))
    return f"""
ОХВАТ ЭТОГО ЗАДАНИЯ - ВСЯ ГЛАВА {ch.chapter_id}, а не одна часть
(файлы главы и отчёты частей перечислены в блоке ЕДИНИЦА РАБОТЫ выше).
Единица проверки - строка/реплика КАЖДОЙ из перечисленных частей в порядке
её сценария. Итоговые разделы аудита пишутся в отчёт КАЖДОЙ затронутой
части (список отчётов - в блоке ЕДИНИЦА РАБОТЫ), а не в один общий файл;
спорное - в {ch.log_rel}.
Каталоги SMA этого охвата (аудит C и pre-check пишут в главовый,
Analyzer Фазы 2 читает все перечисленные):
{sma_dirs}
Части, не входящие в список файлов выше, в работу не берутся.
""".strip()


# ============================================================================
# КОНТЕКСТ ПРОЕКТА
# ============================================================================
def _unit_block(ch: Chapter) -> str:
    """Блок «единица работы» для project_context (часть либо вся глава)."""
    if ch.is_chapter_scope:
        return (
            f"части главы (охват «вся глава»; три файла каждой части пишутся\n"
            f"синхронно):\n{scope_scripts_text(ch)}\n"
            f"  RENPY_GAME/game/tl/japanese/<bucket>.rpy\n"
            f"  RENPY_GAME/game/tl/russian/<bucket>.rpy\n"
            f"Отчёты частей:\n{scope_reports_text(ch)}\n"
            f"Журнал решений: {ch.log_rel}"
        )
    return (
        f"часть главы (итерация; три файла пишутся синхронно):\n"
        f"  {ch.script_rel}\n"
        f"  RENPY_GAME/game/tl/japanese/<bucket>.rpy\n"
        f"  RENPY_GAME/game/tl/russian/<bucket>.rpy\n"
        f"Лейблы части: {ch.label}\n"
        f"Файл существует: {ch.exists_text}\n"
        f"Отчёт части: {ch.report_rel}\n"
        f"Журнал решений: {ch.log_rel}"
    )


def project_context(ch: Chapter) -> str:
    """Общий контекст, добавляемый в каждый промпт."""
    text = f"""
КОНТЕКСТ ПРОЕКТА <PROJECT>
Проект: <PROJECT> (порт PS2-новеллы в Ren'Py: EN-база + перевод EN/RU).
ПРОФИЛЬ ПРОЕКТА: WORKFLOW/reports/project_profile.md — прочитай ПЕРЕД работой.
Там зафиксированы структура источника, speaking roles, события, ресурсы,
аномалии и открытые вопросы; конкретные числа и имена игр здесь не приводятся.
Корень проекта: <root> (реальный путь определяется окружением, в промпт не пишется).
СНАЧАЛА ПРОВЕРЬ НАЛИЧИЕ HANDOFF: если существует .tmp/{ch.part_id}_handoff.md
(или .tmp/ch{ch.chapter}_*_handoff.md) — это разведка прошлой сессии;
прочитай его ЦЕЛИКОМ ОДИН РАЗ и используй как готовый план; повторно
разведывать источник, эталоны и словари НЕ нужно.

ЕДИНИЦА РАБОТЫ - {_unit_block(ch)}
Бакеты tl (плоские): {', '.join(TL_BUCKETS)}

ИСТОЧНИК JA (КАНОН), проектная глава {ch.chapter} = источник {ch.source_name}:
  {ch.source_chapter_glob}            (реплики и события в порядке источника)
  {ch.source_events_glob}             (точные аргументы set/next/selectItem/dateItem)
  SOURCE/decoded_resources/chapter_stats.json       (ключ "{ch.stats_key}")
Глобы даны без японских имён: в командные строки и в вывод консоли передавай
только глобы, никогда - полные японские имена файлов.

ПРОВЕРКИ, СПРАВОЧНИКИ И ГЛАВНЫЕ ФАЙЛЫ:
  python TOOLS/chapter_pipeline.py --chapter <цель части> --run
                                      # ЕДИНАЯ проверка: синтаксис, типографика RU/EN, заглушки,
                                      #   ассеты, голоса, check_project, omission; rc=1 -> правь и повтори
  python TOOLS/check_project.py       -> WORKFLOW/reports/check_project.md (E1-E10, W1-W6, I1)
  {PS2_TO_RENPY_CSV}   (карта событий PS2 -> Ren'Py; если файл ещё не создан —
                       уточнять по source и скиллу renpy-remaster-api)
  {IMAGE_MAP_CSV}  (справочник image id; заполняется пользователем)
  TRANSLATION/dictionary.md  (канон имён, названий, терминов, заклинаний)
  TRANSLATION/addresses.md   (формы обращений к персонажам)
  TRANSLATION/PROMTS.md     (правила перевода: 3 варианта, "-сан", троеточие, кавычки)
  transcriptions_ja_ru.csv, RENPY_GAME/game/audio/voices/, RENPY_GAME/game/characters.rpy  (голоса)

ОБЯЗАТЕЛЬНОЕ ЧТЕНИЕ (минимальный набор, не более — это режим записи, не
режим исследования):
  WORKFLOW/reports/project_profile.md - профиль <PROJECT>: фактические параметры
    источника, соответствие глав, speaking roles, события, ресурсы, вопросы.
  AGENTS.md - разделы 3 (единица работы и резка), 4 (порядок работы),
    5 (правила, сигнал, неопределённость), 8 (отчёты) и §9 по ссылке на
    скилл project-checks. Разделы 6-7 — по потребности.
  Скиллы читай ТОЛЬКО те, что нужны шагу, на котором стоишь:
    сейчас порт -> ps2-source, renpy-remaster-api; голоса -> voice-workflow;
    перевод -> tl-en-ru; ассеты -> assets. Скилл project-checks — перед
    финальным прогоном; self-review — перед записью; save-progress — при
    записи порции. Остальные скиллы (russian-*, аудиторы, novel-editor) —
    только если задача прямо про них.
  Справочники — ПО ТРЕБОВАНИЮ, не целиком: TRANSLATION/dictionary.md
    (ищи термин, не читай весь файл), TRANSLATION/addresses.md (только
    нужный персонаж), TRANSLATION/PROMTS.md (правила оформления, 33 строки).

ИЕРАРХИЯ ИСТОЧНИКОВ
JA - канон (authoritative source of truth): SOURCE/decoded_resources/chapters/*.txt.
EN - база сценария; готового эталонного EN НЕТ, EN пишем мы из JA прямо
     в .rpy. RU - перевод из JA в RENPY_GAME/game/tl/russian.
JA > EN и JA > RU при любом конфликте. Ни EN, ни RU не являются
доказательством исходного смысла, даже если написаны этой же сессией.
Совпадение RU с EN само по себе доказательством не является.
Расхождение EN <-> RU не решается молча: обе формы сверяются по JA; неверна
одна из форм - правится эта форма; сомнение - флаг и запись в журнал.

GIT
Завершённая порция коммитится сразу после проверок и отчёта части: сообщи
сообщение и состав коммита в ответе. `git clean` и массовые `git add -A/-a/--all/-u/.`
запрещены; при отказе -A добавь файлы порции точечным `git add <явные пути>` из
`git status`. Если ты служебный аудитор и коммит тебе не поручен — оставь evidence
и result-маркер, не трогай индекс.

КОДИРОВКА И КАНАЛ ТЕКСТА
Консоль PowerShell здесь cp1251. Японский текст НИКОГДА не передавай в аргументы
командной строк и не пиши в print()/input() - это UnicodeEncodeError. Пути с
японскими именами передавай глобом (см. выше). Длинный или японский текст сначала
пиши в UTF-8 файл инструментом записи, а команде передавай только путь.
Кириллица печатается нормально - её не избегай.

ЗАПРЕТЫ
Промежуточных каталогов и служебных файлов-копий текста не создавай: единица
записи - файлы проекта (script-*.rpy, оба tl/, WORKFLOW/reports/*, журнал).
Существующее не переписывай без нужды; работа идёт добавлением.
Модальность реплики неприкосновенна. Обнаружение сигнала - не вердикт:
каждый кандидат получает classification и disposition (AGENTS.md, раздел 5).
UNCERTAINTY != STOP: локальные и средние неопределённости решай сам
(PROVISIONAL + запись в {ch.log_rel} + продолжение); блокирующая - останови
минимальный участок и задай ровно один вопрос.
""".strip()
    if ch.is_chapter_scope:
        text += "\n\n" + chapter_scope_context(ch) + "\n"
    return text


# ============================================================================
# SMA (НЕЗАВИСИМЫЙ АУДИТ): ID, ПУТИ, КОНТЕКСТ
# ============================================================================
# Архитектура: изолированные аудиторские сессии кладут evidence в
#   WORKFLOW/reports/sma/ch<N>/<part>/{a,b,c,precheck}/,
# а двухфазный Analyzer читает всё evidence и пишет свой результат в
#   WORKFLOW/reports/sma/ch<N>/<part>/analysis/.
# Оркестратор ведёт трёх независимых аудиторов (A, B, C) и Analyzer (две фазы).
SMA_REL_ROOT = "WORKFLOW/reports/sma"
SMA_KINDS = ("a", "b", "c", "analysis")   # каталоги результатов внутри части
SMA_PRECHECK_KIND = "precheck"            # детерминированное evidence (не аудитор)
SMA_EXT = "md"                            # формат: .md c JSON-блоком
_SMA_ISSUED_IDS: set[str] = set()         # гарантия уникальности в процессе

# Формулировки изоляции (используются и в промптах, и в self-test).
SMA_AUTONOMY_NOTE = (
    "РАБОТАЙ АВТОНОМНО. Все данные для аудита приведены в этом задании. "
    "Не перечисляй содержимое каталогов и не открывай никакие файлы, кроме "
    "перечисленных в задании; единственное исключение - OWN SKILL, если он "
    "явно указан в задании (это инструкции самого аудитора, а не чужие "
    "результаты)."
)
def sma_own_file_note(ch: Chapter) -> str:
    """Изоляция: что аудитор создаёт сам и что в задание не входит."""
    where = "каталоге охвата" if ch.is_chapter_scope else "каталоге части"
    return (
        "Единственный файл, который ты создаёшь, - результат этого запуска "
        f"(см. OUTPUT FILE). Любые другие файлы в {where} в задание не "
        "входят: не читай их, не сравнивай с ними свой результат и не делай "
        "выводов из их наличия или отсутствия."
    )


def sma_forbidden_inputs_note(ch: Chapter) -> str:
    """Изоляция: какие чужие материалы запрещены."""
    where = "этого охвата" if ch.is_chapter_scope else "этой части"
    return (
        "ЗАПРЕЩЁННЫЕ ВХОДЫ (не читай и не используй, даже если попадутся): "
        f"чужие evidence-каталоги {where} (a/, b/, c/, precheck/, analysis/), "
        "отчёты частей, WORKFLOW/reports/log.md, результаты и findings других запусков. "
        "Если такой материал оказался в задании - не используй его и сообщи "
        "об ошибке генерации."
    )

# Иерархия источников для промптов C и Analyzer ОБЕИХ фаз.
SMA_SOURCE_HIERARCHY_NOTE = (
    "ИЕРАРХИЯ ИСТОЧНИКОВ (SOURCE PRIORITY)\n"
    "JA - authoritative source of truth (авторитетный источник истины):\n"
    "     SOURCE/decoded_resources/chapters/*.txt; точные аргументы событий - SOURCE/decoded_resources/events_full/*.txt.\n"
    "RU - text under review (проверяемый перевод): RENPY_GAME/game/tl/russian/<bucket>.rpy.\n"
    "EN - reference only (справочная база сценария, НЕ источник смысла):\n"
    "     RENPY_GAME/game/chapters/<N>/script-*.rpy - наш собственный текст, готового\n"
    "     эталонного EN нет.\n"
    "Основная проверка - JA -> RU. Не EN -> RU и не JA -> EN -> RU: EN не\n"
    "является промежуточным эталоном перевода.\n"
    "JA has priority over EN (JA > EN) и JA > RU при любом конфликте:\n"
    "конфликтующую с JA интерпретацию EN игнорируй.\n"
    "EN must not be treated as authority.\n"
    "Совпадение RU с EN само по себе не является доказательством правильности\n"
    "перевода. Конфликтный случай JA = X, EN = Y, RU = Y: вывод «RU корректен,\n"
    "потому что совпадает с EN» запрещён - оценивай соответствие RU японскому\n"
    "оригиналу (JA -> RU)."
)


def sma_chapter_rel(ch: Chapter) -> str:
    """Каталог охвата SMA относительно корня проекта (прямые слэши).

    Единица: у охвата «часть» - базовый номер части (ch.report_unit),
    у охвата «вся глава» - CH_SCOPE_SMA_UNIT.
    """
    return ch.sma_rel


def sma_chapter_dir(ch: Chapter, kind: str) -> str:
    """Абсолютный путь каталога одного типа результатов этой части."""
    return ch.sma_dir(kind)


def sma_result_rel_path(ch: Chapter, kind: str, run_id: str) -> str:
    """Путь результата относительно корня проекта (прямые слэши)."""
    return f"{sma_chapter_rel(ch)}/{kind}/{run_id}.{SMA_EXT}"


def sma_result_abs_path(ch: Chapter, kind: str, run_id: str) -> str:
    """Абсолютный путь файла результата (kind: a / b / c / analysis)."""
    return os.path.join(sma_chapter_dir(ch, kind), f"{run_id}.{SMA_EXT}")


def sma_input_dirs(ch: Chapter) -> list[str]:
    """Каталоги SMA, которые читает Analyzer в текущем охвате (прямые слэши).

    Охват «часть» - каталог самой части. Охват «вся глава» - главовый
    каталог (CH_SCOPE_SMA_UNIT) плюс каталоги всех частей: история
    по частям не теряется, evidence складывается в один прогон Фазы 2.
    """
    if not ch.is_chapter_scope:
        return [ch.sma_rel]
    return [f"WORKFLOW/reports/sma/{ch.chapter_id}/{unit}"
            for unit in [CH_SCOPE_SMA_UNIT] + ch.scope_units]


def _sma_unit_chapters(ch: Chapter) -> list["Chapter"]:
    """Представители каталогов SMA охвата (для reader-функций ниже)."""
    if not ch.is_chapter_scope:
        return [ch]
    units = [ch]                       # главовый каталог (sma_unit = chapter)
    units += [p for p in ch.scope_parts if p is not ch]
    return units


def sma_runs_in_scope(ch: Chapter, kind: str) -> list[str]:
    """Все run_id одного типа во всех каталогах охвата (уникальные)."""
    ids: set[str] = set()
    for unit in _sma_unit_chapters(ch):
        ids.update(sma_existing_runs(unit, kind))
    return sorted(ids)


def sma_phase1_in_scope(ch: Chapter) -> list[str]:
    """Слепые выводы Фазы 1 во всех каталогах охвата (уникальные)."""
    ids: set[str] = set()
    for unit in _sma_unit_chapters(ch):
        ids.update(sma_existing_phase1_runs(unit))
    return sorted(ids)


def sma_precheck_in_scope(ch: Chapter) -> list[str]:
    """Запуски pre-check во всех каталогах охвата (уникальные)."""
    ids: set[str] = set()
    for unit in _sma_unit_chapters(ch):
        ids.update(sma_existing_precheck(unit))
    return sorted(ids)


def sma_precheck_first_rel(ch: Chapter) -> str | None:
    """Rel-путь первого файла pre-check охвата (для поля inputs.precheck)."""
    for unit_dir in sma_input_dirs(ch):
        folder = os.path.join(ROOT, unit_dir, SMA_PRECHECK_KIND)
        if not os.path.isdir(folder):
            continue
        names = sorted(n for n in os.listdir(folder)
                       if n.lower().endswith(f".{SMA_EXT}"))
        if names:
            return f"{unit_dir}/{SMA_PRECHECK_KIND}/{names[0]}"
    return None


def sma_dirs_block(ch: Chapter, kind: str) -> str:
    """Перечень каталогов одного типа evidence в охвата (с отступом)."""
    return "\n".join(f"  {d}/{kind}/" for d in sma_input_dirs(ch))


def _sma_run_id_taken(ch: Chapter, run_id: str) -> bool:
    """True, если идентификатор запуска уже занят файлом результата."""
    for kind in SMA_KINDS:
        folder = sma_chapter_dir(ch, kind)
        if os.path.exists(os.path.join(folder, f"{run_id}.{SMA_EXT}")):
            return True
        if os.path.exists(os.path.join(folder, f"{run_id}.phase1.{SMA_EXT}")):
            return True
    return False


def new_audit_run_id(ch: Chapter | None = None) -> str:
    """Уникальный идентификатор запуска: YYYYMMDD-HHMMSS-xxxx.

    Генерируется при создании промпта, поэтому повторные запуски не
    перезаписывают предыдущие результаты: каждый запуск пишет свой файл.
    Номер вручную увеличивать не нужно.
    """
    while True:
        run_id = f"{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:4]}"
        if run_id in _SMA_ISSUED_IDS:
            continue
        if ch is not None and _sma_run_id_taken(ch, run_id):
            continue
        _SMA_ISSUED_IDS.add(run_id)
        return run_id


def sma_existing_runs(ch: Chapter, kind: str) -> list[str]:
    """Существующие run_id результатов одного типа (без слепых Фазы 1).

    Используется Analyzer'ом: он учитывает ВСЕ существующие запуски (механизма
    ручного выбора отдельных run_id нет). Ничего не создаёт и не изменяет.
    """
    folder = sma_chapter_dir(ch, kind)
    if not os.path.isdir(folder):
        return []
    ids = [os.path.splitext(name)[0] for name in os.listdir(folder)
           if name.lower().endswith(f".{SMA_EXT}")
           and not name.lower().endswith(f".phase1.{SMA_EXT}")]
    return sorted(ids)


def sma_existing_phase1_runs(ch: Chapter) -> list[str]:
    """Существующие слепые выводы Фазы 1 (analysis/<id>.phase1.md)."""
    folder = sma_chapter_dir(ch, "analysis")
    if not os.path.isdir(folder):
        return []
    return sorted(os.path.splitext(os.path.splitext(name)[0])[0]
                  for name in os.listdir(folder)
                  if name.lower().endswith(f".phase1.{SMA_EXT}"))


def sma_existing_precheck(ch: Chapter) -> list[str]:
    """Существующие evidence детерминированного pre-check (precheck/*.md)."""
    folder = sma_chapter_dir(ch, SMA_PRECHECK_KIND)
    if not os.path.isdir(folder):
        return []
    return sorted(os.path.splitext(name)[0] for name in os.listdir(folder)
                  if name.lower().endswith(f".{SMA_EXT}"))


def sma_phase1_rel_path(ch: Chapter, phase1_id: str) -> str:
    """Путь слепого вывода Фазы 1 (её собственный результат, не evidence)."""
    return f"{sma_chapter_rel(ch)}/analysis/{phase1_id}.phase1.{SMA_EXT}"


def sma_phase1_abs_path(ch: Chapter, phase1_id: str) -> str:
    return os.path.join(sma_chapter_dir(ch, "analysis"),
                        f"{phase1_id}.phase1.{SMA_EXT}")


def semantic_audit_context(ch: Chapter) -> str:
    """Минимальный контекст для прагматического аудита C и Analyzer.

    В отличие от project_context не раскрываются журнал, чек-листы и
    прочие пути: аудитору нужны только источник JA, EN-строки сценария,
    RU-бакеты, соседний контекст и численная картина.
    """
    if ch.is_chapter_scope:
        return f"""КОНТЕКСТ АУДИТА (охват: вся глава {ch.chapter_id})
Проект: <PROJECT>. Охват: {ch.scope_label}; глава {ch.chapter}, все части.
Профиль проекта: WORKFLOW/reports/project_profile.md (читать перед работой).
Сценарий (EN-база, соседние реплики, номера строк) - файлы:
{scope_scripts_text(ch)}
Японский источник (JA - канон): {ch.source_chapter_glob}
Точные аргументы событий: {ch.source_events_glob}
Русский перевод (RU - предмет проверки): {tl_display()}
Японские пары к EN-строкам: RENPY_GAME/game/tl/japanese/<bucket>.rpy
Соседние реплики {("всех частей главы" if ch.is_chapter_scope else "той же части")} - ТОЛЬКО как контекст.
Численная картина охвата: {scope_inventory_text(ch)}.
Единица проверки - реплика/строка КАЖДОЙ перечисленной части в порядке её
сценария. Находка относится только к той реплике, в которой найдена;
принадлежность части указывай по имени файла. Соседние реплики нужны
исключительно для понимания контекста.
Материал задания ограничен перечисленным выше; никакие другие материалы,
каталоги и прошлые результаты в задание не входят."""
    inv = part_inventory(ch)
    return f"""КОНТЕКСТ АУДИТА ЧАСТИ
Проект: <PROJECT>. Часть: {ch.part_id} (глава {ch.chapter}, часть {ch.part}).
Профиль проекта: WORKFLOW/reports/project_profile.md (читать перед работой).
Сценарий (EN-база, соседние реплики, номера строк): {ch.script_rel}
Японский источник (JA - канон): {ch.source_chapter_glob}
Точные аргументы событий: {ch.source_events_glob}
Русский перевод (RU - предмет проверки): {tl_display()}
Японские пары к EN-строкам: RENPY_GAME/game/tl/japanese/<bucket>.rpy
Соседние реплики этой же части - ТОЛЬКО как контекст.
Численная картина части: {inventory_text(inv)}.
Единица проверки - реплика/строка части в порядке сценария. Находка
относится только к той реплике, в которой найдена. Соседние реплики нужны
исключительно для понимания контекста.
Материал задания ограничен перечисленным выше; никакие другие материалы,
каталоги и прошлые результаты в задание не входят."""

# ============================================================================
# ПРОМПТЫ: ТИПЫ ДАННЫХ
# ============================================================================
@dataclass
class PromptInfo:
    """Один режим LLM-промпта (id - стабильный ключ для --prompt)."""
    id: str
    title: str
    description: str
    guide: str
    generator: Callable[[Chapter], str] | None = None


@dataclass
class ActionInfo:
    """Техническое действие оркестратора (НЕ LLM-промпт).

    В отличие от PromptInfo действие не генерирует задание для агента, а
    выполняет детерминированный шаг проекта: ``execute`` получает текущую
    часть и возвращает код завершения процесса (0 - успех).

    ActionInfo НЕ наследуется от PromptInfo и НЕ входит в PROMPTS.
    """
    id: str
    name: str
    description: str
    execute: Callable[[Chapter], int]


# ============================================================================
# ПРОМПТЫ: РАБОЧИЕ РЕЖИМЫ ПОРТА
# ============================================================================
def prompt_first_launch(ch: Chapter) -> str:
    first = (_chapter_files(ch) or [_next_part_synthetic(ch)])[0]
    return f"""
{project_context(ch)}
РЕЖИМ: ПЕРВЫЙ ЗАПУСК ГЛАВЫ {ch.chapter_id}
Подготовь среду для главы {ch.chapter_id} и сразу начни работу над её
первой частью. Пользователь уже поручил обработать эту главу - это разрешение
на выполнение; отдельного подтверждения «начинать ли?» не требуется.
ПОДГОТОВИТЕЛЬНЫЙ ЭТАП (выполни в ЭТОМ же запуске, без остановки):
1. AGENTS.md уже в контексте: сразу работай по разделам 3, 4, 5, 8, 9,
   НЕ открывай файл повторно инструментом чтения.
2. Прочитай только нужные для резки скиллы ps2-source и renpy-remaster-api;
   словари/адреса/PROMTS — точечно, при первом же конкретном термине.
3. Прочитай ВСЮ главу источника: {ch.source_chapter_glob} целиком, затем
   {ch.source_events_glob} (точные set/next/selectItem/dateItem);
   статистика - SOURCE/decoded_resources/chapter_stats.json (ключ "{ch.stats_key}").
4. Определи структуру главы: локации, переходы "next scene", ветки
   (перемещение/выбор/свидания), сцены, уводящие в extra scenes.
5. Разрежь главу на части по AGENTS.md, раздел 3: целевой размер
   115 +/- 25 голосовых на часть, резать только на СИЛЬНОЙ границе,
   окно 90...140, не раньше 90; имена файлов и лейблов детерминированы
   (script-ch<N>_<M>.rpy; лейблы ch<N>, ch<N>_2, ...), концы частей связать
   jump, последняя часть главы заканчивается переход к следующему режиму/сцене по соглашению проекта.
6. Прогони python TOOLS/check_project.py и зафиксируй базовое состояние
   (в отчёте первой части укажи, что проверка прогнана до начала работы).
7. Для первой части определи границы, события, реплики, [voice N], BGM и фоны.
И СРАЗУ ПЕРЕХОДИ К ИСПОЛНЕНИЮ: портируй первую часть по режиму
«Порт части» (события -> voice -> реплика EN -> menu/choice -> jump,
параллельно old/new в оба tl), затем python TOOLS/chapter_pipeline.py --chapter {first.script_rel} --run
и отчёт {first.report_rel}.
После успешной подготовки НЕ останавливайся и НЕ проси разрешения начать:
ANALYSIS -> CLASSIFICATION -> PROVISIONAL RESOLUTION -> EXECUTION.
Неопределённости: UNCERTAINTY != STOP; локальные и средние решай сам:
обоснованная форма + пометка PROVISIONAL + запись в {ch.log_rel} + продолжение
(PROVISIONAL != CANONICAL, PROVISIONAL != WAIT); новый PROVISIONAL-термин
обязательно укажи в отчёте части. Действительно блокирующая неопределённость -
останови минимальный участок и задай ровно один вопрос.
Запрещено в этом режиме: спрашивать «начинать ли / продолжать ли»,
возвращать только план, завершаться после подготовки, ждать следующего
сообщения пользователя.
""".strip()


def prompt_continue(ch: Chapter) -> str:
    return f"""
{project_context(ch)}
РЕЖИМ: ПРОДОЛЖЕНИЕ РАБОТЫ НАД ЧАСТЬЮ {ch.part_id}
Продолжи работу над частью {ch.part_id} с её текущего состояния.
Сначала проверь (без переспрашивания):
- AGENTS.md уже в контексте: разделы 4, 5, 9 по ссылке, не перечитывай файл;
  скиллы ps2-source, renpy-remaster-api, tl-en-ru, project-checks — при шаге;
- сам файл части {ch.script_rel} (что уже портировано, где обрыв);
- оба tl-бакета: какие строки уже получили old/new;
- отчёт части {ch.report_rel}, если он есть;
- журнал {ch.log_rel} и отчёт автопроверки WORKFLOW/reports/check_project.md;
- состояние источника {ch.source_chapter_glob} (сколько части осталось).
Определи следующий незакрытый этап обычного порядка (события *_fx -> voice ->
реплика EN -> menu/choice -> jump + параллельные old/new в оба tl) и выполни
его до конца в этом запуске: не повторяй уже сделанное, не переписывай
работающее без нужды, но и не останавливайся на «плане».
После записи файлов - самопроверка (self-review),
python TOOLS/chapter_pipeline.py --chapter {ch.script_rel} --run
(единая проверка; rc=1 -> правь ошибки своей части и повторяй до rc=0),
дописка отчёта части и журнальных записей по необходимости.
Ничего не удаляй молча; расхождения JA <-> EN <-> RU фиксируй в журнале.
""".strip()


def prompt_port_part(ch: Chapter) -> str:
    return f"""
{project_context(ch)}
РЕЖИМ: ПОРТ ЧАСТИ {ch.part_id}
Цель: превратить границы части в готовый скрипт и обе переводные пары.
ПРАВИЛО РАБОТЫ: никакой полной разведки перед первой записью. Границы и
содержимое части — только из источника; наработки прошлой сессии
(.tmp/*.md, .tmp/*.txt) — лишь подсказка, не работа. Каждая строка
порта пишется и записывается в файл проекта сразу, без выноса в
scratch и без откладывания «пока не разберу всё». Лимит подготовительного
этапа — не более 15 минут на чтение перед первой записью файла проекта;
если есть handoff (.tmp/{ch.part_id}_handoff.md) — возьми его за готовую
базу, не перечитывай источник и эталоны повторно.
0. AGENTS.md уже в контексте — используй раздел 4 (порядок работы) по ссылке,
   НЕ открывай файл повторно. Скиллы ps2-source и renpy-remaster-api —
   по началу порта; остальные — на соответствующем шаге. Справочники
   (dictionary/addresses/PROMTS) не читай целиком — точечный поиск по мере
   надобности.
1. Границы и содержимое части бери ТОЛЬКО из источника:
   {ch.source_chapter_glob} (порядок реплик и событий) и
   {ch.source_events_glob} (точные аргументы). Ни один вызов не переносится
   «на глазок».
2. Портируй по порядку:
   a) события -> игровые вызовы: [BG]/[EVENT_CG] -> фон/CG-событие,
      [SPRITE] -> show_sprites, [BGM play=+K] -> t{{K-1}} (никогда по
      названию!), [SE] -> точечный перенос по assets, [LAYER] -> flash_fx
      или переход по образцу из профиля проекта; соответствие — таблица
      соответствий PS2 → Ren'Py (WORKFLOW/references/ps2_to_renpy.csv, если создана)
      и скилл renpy-remaster-api; образцы — утверждённые эталонные части из профиля <PROJECT>;
   b) title-карточки -> call overlay_screen(...) с новым уникальным K;
   c) voice: [voice N] -> id -> .STV -> .ogg -> имя -> строка voice "..."
      (скилл voice-workflow; имя - по номеру части: часть 1 - ch<N>_<spk>_<NNN>.ogg,
      части 2+ - ch<N>.<M>_<spk>_<NNN>.ogg);
   d) реплика EN: пишется из JA прямо в .rpy (готового EN нет); правила -
      TRANSLATION/PROMTS.md и скилл tl-en-ru; мысли остаются мыслями, реплики -
      репликами;
   e) menu / *_choice (portrait_choice, sprite_choice), симпатия -
      update_sympathy(N, char_key="...");
   f) jump: конец части -> jump ch<N>_<M+1>; конец главы -> переход к следующему режиму/сцене по соглашению проекта.
   Нереализуемые вызовы (movie, coffee, waitAction, waitSEStop, waitLoad, sync,
   create, setZoom, msgon/msgoff, beginSkip/endSkip и прочие из AGENTS.md,
   раздел 6) НЕ переносятся - одна строка в отчёте части, без повторного
   разбора на каждой главе.
3. Параллельно с каждой новой EN-строкой добавляй old/new в ОБА tl:
   RENPY_GAME/game/tl/japanese/<bucket>.rpy и RENPY_GAME/game/tl/russian/<bucket>.rpy.
   old - дословная строка сценария (переносы склеены); new - перевод;
   бакет - по типу строки; JA-мысли в японских скобках.
4. Перед записью каждой строки - self-review (галлюцинации, пропуски,
   искажение смысла); термины сверяй с dictionary.md, обращения - с addresses.md.
5. Запись - только файлами проекта (скилл save-progress): порция части целиком
   (script + оба tl), без промежуточных каталогов.
6. После записи - ЕДИНАЯ команда проверки:
   python TOOLS/chapter_pipeline.py --chapter {ch.script_rel} --run
   (синтаксис, типографика RU/EN, заглушки, ассеты, голоса, check_project,
   omission pre-check - одним прогоном, с кэшем; агентные фазы остаются
   pending - их ведёт супервизор). Отдельные сканеры руками НЕ запускай.
   rc=1 -> исправляй ошибки своей части по отчётам фаз, не откладывая;
   повтори до rc=0. Итог - WORKFLOW/reports/check_project.md.
7. Отчёт части: {ch.report_rel} по шаблону AGENTS.md, раздел 8
   (источники и границы -> соответствие сцен -> неперенесённые вызовы ->
   голоса -> перевод EN/RU -> PROVISIONAL/??? -> чек-лист раздела 9).
Запреты контекста (git, кодировка, промежуточные каталоги) действуют полностью.
""".strip()


def prompt_translate_edit(ch: Chapter) -> str:
    return f"""
{project_context(ch)}
РЕЖИМ: ПЕРЕВОД / РЕДАКТУРА EN <-> RU {ch.scope_object}
Вход (EN-база, написанная нами из JA): {ch.script_rel if not ch.is_chapter_scope else "файлы из блока ЕДИНИЦА РАБОТЫ выше"};
плюс оба tl; готового эталонного EN в проекте нет.
1. Определи объём: строки сценария без пары old/new в каждом языке
   (python TOOLS/check_project.py; E4 - нет в japanese, E5 - нет в russian;
   отчёт - WORKFLOW/reports/check_project.md).
2. Перевод по скиллу tl-en-ru и TRANSLATION/PROMTS.md: old дословно равен строке
   сценария, new - перевод по правилам (варианты, "-сан", троеточие, кавычки,
   мысли), бакеты плоские, оба языка обязательны.
3. Сверка смысла JA -> EN и JA -> RU построчно (JA - арбитр): пропуски,
   добавления, смысловые сдвиги, модальность, местоимения и пол, отрицания,
   время и аспект, эмоциональные оттенки, действия персонажей, соответствие
   обращений addresses.md и терминов dictionary.md.
   Каждый кандидат получает classification (ERROR / WARNING / CANDIDATE / PASS)
   и disposition (FIXED / FALSE POSITIVE / PRESERVED - ... / USER DECISION / ???);
   обнаружение сигнала - повод для проверки, а не разрешение на правку.
4. Правка EN-базы возможна только если по JA неверна именно она; правка RU -
   если по JA неверна RU; расхождение, где обе формы допустимы по JA, - флаг
   RECONCILE в журнал, не молчаливая правка.
5. Оформление русского - russian-prose-rules; после каждой правки строки
   в RENPY_GAME/game/tl/russian - russian-grammar-control; перед каждой записью -
   self-review.
6. Запись - порция работы (save-progress); после неё - python
   TOOLS/check_project.py; итог и изменения - {report_in(ch)} и в {ch.log_rel}.
Существующее не переписывай без нужды; ноль правок - допустимый итог.
Предпочтение редактора не доказательство ошибки.
""".strip()


def prompt_voice_work(ch: Chapter) -> str:
    return f"""
{project_context(ch)}
РЕЖИМ: ПОРТИРОВАНИЕ ГОЛОСОВ ЧАСТИ {ch.part_id}
Обязательный порядок - скилл voice-workflow (.agents/skills/voice-workflow/SKILL.md).
1. Выпиши все [voice N] этой части из {ch.source_chapter_glob}
   в порядке источника; точные привязки сцен - {ch.source_events_glob}.
2. Для каждого id: файл .STV из архива -> .ogg в RENPY_GAME/game/audio/voices/ ->
   имя по правилу части -> строка voice "имя" в {ch.script_rel}.
   Именование: часть 1 - ch<N>_<spk>_<NNN>.ogg, части 2+ -
   ch<N>.<M>_<spk>_<NNN>.ogg; нумерация по говорящему с 001.
3. Иди по ID, а НЕ по тексту: не подбирай голос «по похожести» и не угадывай
   id по реплике. Использованную строку transcriptions_ja_ru.csv удали или
   пометь как использованную.
4. Говорящие: RENPY_GAME/game/characters.rpy (define + char_data). Нового говорящего
   добавляй только по правилу скилла; идентификатор реплики должен быть
   определён (иначе W4 в проверке).
5. Проверка: python TOOLS/check_project.py - E3 (строка voice без .ogg),
   W2 (.ogg, на которые никто не ссылается), W4 (неизвестный говорящий).
Конвертация STV -> wav выполняется утилитой из архива источника (см. скилл
assets); голоса кладутся сразу в RENPY_GAME/game/audio/voices/, временных папок не создаётся.
Ни один голос не переносится «на глазок»: без подтверждённого id не двигай.
""".strip()


def prompt_full_audit(ch: Chapter) -> str:
    return f"""
{project_context(ch)}
РЕЖИМ: ПОЛНЫЙ АУДИТ {ch.scope_object}
Проведи полный аудит по слоям (порядок обязателен):
0. AGENTS.md уже в контексте: разделы 5 (жизненный цикл сигнала,
   неопределённость), 8 (отчёт) и 9 (чек-лист) по ссылке, не перечитывай файл;
   dictionary.md, addresses.md, TRANSLATION/PROMTS.md — точечно; скилл
   project-checks — перед финальным прогоном.
1. СМЫСЛОВАЯ СВЕРКА JA -> EN и JA -> RU: построчно по файлам {scope_area(ch)}
   и русским бакетам против {ch.source_chapter_glob} (аргументы событий -
   {ch.source_events_glob}). Ищи пропуски, добавления, смысловые сдвиги,
   смену субъекта/роли, модальность, время/аспект, отрицания, обращения,
   эмоциональные оттенки. Обратный перевод - диагностический инструмент,
   не арбитр над JA.
2. russian-prose-rules: прямая/косвенная речь, мысли, курсив, тире, кавычки,
   числа, отбивка реплик от наррации.
3. russian-humanizer: канцелярит, кальки с английского, шаблоны, AI-штампы;
   защита от переисправления - .agents/skills/russian-humanizer/references/false-positives.md этого скилла;
   голос персонажей и модальность не «улучшаются».
4. russian-grammar-control: морфология, согласование, управление, падежи,
   актанты и залог - после humanizer и после КАЖДОЙ правки строки в
   RENPY_GAME/game/tl/russian.
5. russian-style-audit: тавтология, повторы, семантическая избыточность,
   неудачные словосочетания, кальки, номинализации, монотонность эпитетов.
6. Перед каждой записью - self-review; запись - порция работы (save-progress).
7. python TOOLS/check_project.py -> RESULT: OK (E1-E10, W1-W6, I1), отчёт
   WORKFLOW/reports/check_project.md; ручные пункты приёмки - скилл project-checks.
8. Итоговый отчёт: {report_of(ch)} - по шаблону AGENTS.md, раздел 8; по
   каждому кандидату - classification + disposition; PROVISIONAL/??? - в
   {ch.log_rel}.
Правило правок: обнаружение сигнала не разрешает правку; исправляй только
подтверждённые ошибки; грамматически допустимую форму не меняй ради
«более естественного» варианта; ноль правок - допустимый итог аудита.
Если порция завершена и проверки пройдены — закоммить её точечным git add
(см. контекст GIT); иначе оставь evidence для оркестратора.
""".strip()


def prompt_grammar_audit(ch: Chapter) -> str:
    return f"""
{project_context(ch)}
РЕЖИМ: ГРАММАТИЧЕСКИЙ АУДИТ {ch.scope_object}
Используй скилл russian-grammar-control (.agents/skills/russian-grammar-control/SKILL.md).
Область: строки RENPY_GAME/game/tl/russian/<bucket>.rpy {scope_area(ch)} и
соответствующие им EN-строки (для сверки структуры с JA); файлы сценария -
в блоке ЕДИНИЦА РАБОТЫ выше.
Порядок:
1. python TOOLS/check_project.py - механическая рамка (E6 пустой new,
   W1 устаревший old, E4/E5 пропущенные пары).
2. Разбор по предложениям: схема «кто -> что делает -> кого/чего», голос,
   управление, согласование, референция.
3. Проверь: залог и актанты (пассив в JA/EN - сигнал проверки, не ошибка;
   сначала установи синтаксическую структуру), возвратные глаголы, управление
   глаголов, согласование, падежи, местоименные связи, пунктуацию,
   связанную с грамматикой.
Каждый кандидат обязан получить вердикт: ИСПРАВЛЕНО (disposition FIXED,
правка в файл), ОТКЛОНЕНО (FALSE POSITIVE) с обоснованием, PRESERVED - ...
или ??? (решение пользователя). «Звучит по-русски» - не аргумент: разбор
схемы и падежей обязателен.
После каждой правки - повторный грамматический контроль изменённой строки и
python TOOLS/check_project.py; перед записью - self-review.
Не переписывай художественный текст без необходимости; авторский стиль и
смысл сохраняй; ноль исправлений - допустимый итог.
Итог - раздел {report_in(ch)}; спорное - в {ch.log_rel}.
""".strip()


def prompt_style_audit(ch: Chapter) -> str:
    return f"""
{project_context(ch)}
РЕЖИМ: СТИЛЕВОЙ АУДИТ {ch.scope_object}
Используй скилл russian-style-audit (.agents/skills/russian-style-audit/SKILL.md).
Проверь: тавтологию; повторы и повтор однокоренных слов; семантическую
избыточность; неудачные словосочетания; кальки; избыточные номинализации;
неестественный порядок слов; монотонность эпитетов (один описательный эпитет
слишком часто без синонимов - chapter-level кандидат).
Не дублируй другие слои: смысл JA -> EN/RU - шаг 1 полного аудита; залог и
актанты - russian-grammar-control; оформление речи и мыслей -
russian-prose-rules; канцелярит и AI-штампы - russian-humanizer.
Не убирай нормальную авторскую повторность, если она выполняет
художественную функцию; не превращай текст в стерильный пересказ.
Предпочтение редактора не является доказательством ошибки: нельзя менять
корректный текст ради варианта «красивее / естественнее / без повтора»
(AGENTS.md, раздел 5, жизненный цикл сигнала).
Каждый кандидат получает classification (ERROR / WARNING / CANDIDATE) и
disposition (FIXED / FALSE POSITIVE / PRESERVED - FUNCTIONAL / PRESERVED - JA /
PRESERVED - CHARACTER VOICE / ACCEPTABLE ADAPTATION / USER DECISION / ???);
формулировка «все кандидаты разобраны» без судьбы каждого - нарушение.
Правки - с self-review и python TOOLS/check_project.py после записи;
ноль правок - допустимый итог. Итог - раздел {report_in(ch)}.
""".strip()


def prompt_humanizer(ch: Chapter) -> str:
    return f"""
{project_context(ch)}
РЕЖИМ: HUMANIZER / MACHINE-LIKE ДЛЯ {ch.scope_object}
Используй скилл russian-humanizer (.agents/skills/russian-humanizer/SKILL.md,
каталог WORKFLOW/references/ внутри скилла: patterns, translationese,
kantselyarit-dict, false-positives, style-rules, automation-policy).
Ищи: кальки с английского (главный источник машинности), канцелярит,
шаблонные конструкции, чрезмерно книжные связки, неестественный порядок слов,
повторяющиеся синтаксические схемы, формально правильные, но неживые формулы.
Ограничения этого проекта (перекрывают каталог скилла):
- курсив - разметка по russian-prose-rules, а не «следы Markdown»;
- реплики персонажей - голос персонажа: характер речи не «улучшается»;
- модальные слова и оттенки уверенности правятся только после сверки с JA;
- маркеры риска - сигнал, а не разрешение: автоматически - только
  однозначный низкорисковый мусор (опечатки, технические артефакты,
  нарушение обязательного формата); рискованное - предложить, не навязывать.
После каждой внесённой правки - повторный контроль: self-review, сверка с JA,
терминология (dictionary.md), грамматика (russian-grammar-control),
оформление (russian-prose-rules), затем python TOOLS/check_project.py.
Не делай текст просто «красивее», не меняй смысл, не удаляй намеренную
стилистику, не чини нормальную разговорную речь. Ноль правок - допустимый
итог: humanizer не создаёт stylistic churn.
Итог - раздел {report_in(ch)}; спорные предложения - в {ch.log_rel}.
""".strip()


def prompt_resolve_decisions(ch: Chapter) -> str:
    return f"""
{project_context(ch)}
РЕЖИМ: РЕШЕНИЯ ПОЛЬЗОВАТЕЛЯ - OPEN / DEFERRED И PROVISIONAL
Пользователь даёт решения по ранее отложенным вопросам (статусы OPEN/DEFERRED
в {ch.log_rel} и в отчётах частей) и/или по временным значениям словаря
(записи PROVISIONAL в dictionary.md и addresses.md). Задача - применить
решение, а не пересказать вопрос: в одном проходе найти ВСЕ места, где
встречается затронутое сомнение или форма, и привести их в соответствие.
Основания: AGENTS.md, раздел 5 - «Жизненный цикл любого сигнала»,
«Неопределённость», PROVISIONAL != CANONICAL
(PROVISIONAL -> USER CONFIRMED -> CANONICAL;
 PROVISIONAL -> REJECTED -> заменить ВСЕ места использования).
1. РАЗОБРАТЬ РЕШЕНИЯ: выпиши каждый пункт отдельно (что разрешено, что
   запрещено, к чему относится: одна часть / вся глава / правило проекта /
   термин словаря). Формулировка двояка - задай ровно один конкретный вопрос
   и до ответа текст не меняй.
2. СОСТАВИТЬ ПОЛНЫЙ СПИСОК ЗАТРОНУТЫХ МЕСТ (решение почти всегда шире одной
   части): script-файлы главы RENPY_GAME/game/chapters/{ch.chapter}/*.rpy, оба tl-языка
   (все бакеты), dictionary.md, addresses.md, отчёты частей
   WORKFLOW/reports/{ch.chapter_id}/*.md и журнал {ch.log_rel}. Перечисли найденные
   файлы и строки ДО правки.
3. ПРИМЕНИТЬ: единая новая форма во всех найденных местах (REPLACE ALL),
   без «пилотных» частичных правок; правки только файлами проекта, перед
   каждой записью - self-review; если решение подтверждает текущий текст -
   не менять ничего.
4. ОБНОВИТЬ СТАТУСЫ: OPEN/DEFERRED -> RESOLVED (правка внесена) либо CLOSED
   (оставлено как есть, решение явное); dictionary.md: PROVISIONAL ->
   подтверждена (снять пометку, указать «решение пользователя») либо
   отклонена (заменить во всех местах); в {ch.log_rel} - отдельная запись на
   каждый пункт: решение, затронутые файлы, что именно изменено.
5. ПОВТОРНЫЙ КОНТРОЛЬ: после изменений - self-review, сверка с JA,
   russian-grammar-control по изменённым русским строкам, python
   TOOLS/check_project.py; убедись, что незатронутый текст не пострадал и
   что ни одно место с той же формой не пропущено.
Запрещено: закрывать OPEN/DEFERRED без явного решения пользователя; менять
текст «заодно» или по своей инициативе; применять решение только к текущей
части, если оно относится ко всем файлам; записывать неподтверждённую форму
как канон; считать вопрос закрытым без записи в журнале.
""".strip()


def prompt_encoding_check(ch: Chapter) -> str:
    return f"""
{project_context(ch)}
РЕЖИМ: ПРОВЕРКА КОДИРОВКИ И ЦЕЛОСТНОСТИ ФАЙЛОВ {ch.scope_object}
Проверяемые файлы сценария (перечень - в блоке ЕДИНИЦА РАБОТЫ выше), все
бакеты RENPY_GAME/game/tl/japanese/*.rpy и RENPY_GAME/game/tl/russian/*.rpy (участвующие в
{scope_area(ch)}), при необходимости {report_of(ch)} и {ch.log_rel}.
Проверь:
- кодировку UTF-8 (без BOM-сюрпризов, без смешения кодировок);
- NUL-байты, управляющие и невидимые символы;
- mojibake и подмену букв на '?' внутри файлов (в консоли '?' - допустимая
  замена, в файлах - повреждение);
- кавычки, тире, многоточия, многоточия внутри реплик;
- парность old/new: каждая строка сценария имеет ровно одну пару на язык,
  new не пуст (E6), старые old без строки в сценарии (W1);
- незакрытый курсив и слитые реплики (W3 - незакрытая кавычка).
Не меняй содержимое без подтверждённой ошибки: находка сначала классифицируется
(ERROR / WARNING / CANDIDATE / PASS), потом решается (disposition), правка -
только после решения, с записью в {ch.log_rel}.
Порядок действий при исправлении: правка файлом -> self-review -> python
TOOLS/check_project.py -> запись в журнал.
Скрипты запускай только с путями без японских имён (глобы из контекста).
""".strip()


# ============================================================================
# ПРОМПТЫ: НЕЗАВИСИМЫЕ АУДИТОРЫ (A, B, C) И ANALYZER (ДВЕ ФАЗЫ)
# ============================================================================
# Оркестратор генерирует задания для трёх независимых аудиторов A, B, C
# и двухфазного Analyzer. Evidence кладётся в WORKFLOW/reports/sma/ch<N>/<part>/{a,b,c}/,
# pre-check (детерминированный) — в precheck/. Analyzer читает всё evidence
# и пишет решения в analysis/.
def prompt_pragmatic_c(ch: Chapter) -> str:
    """Prompt ТОЛЬКО для Pragmatic Auditor C (прагматика, речевые акты).

    C - НЕ третий универсальный смысловой аудитор: он закрывает отдельный
    слой смысла - коммуникативный смысл высказывания - и не дублирует ни
    микро-, ни макро-семантику.

    Полностью изолирован: в тексте нет ссылок на других аудиторов, на их
    результаты, на Analyzer и на прошлые отчёты. Аудитор получает свой
    уникальный run_id и единственный выходной файл внутри
    WORKFLOW/reports/sma/ch<N>/<part>/c/.
    """
    run_id = new_audit_run_id(ch)
    out_rel = sma_result_rel_path(ch, "c", run_id)
    out_abs = sma_result_abs_path(ch, "c", run_id)
    return f"""ЗАДАЧА: независимый прагматический аудит перевода JA -> RU. Ты - Pragmatic Auditor C.

{SMA_AUTONOMY_NOTE}

OWN SKILL (единственный разрешённый файл за пределами задания):
.agents/skills/pragmatic-audit/SKILL.md
{sma_forbidden_inputs_note(ch)}

{semantic_audit_context(ch)}

{SMA_SOURCE_HIERARCHY_NOTE}

ФОКУС AUDITOR C - коммуникативный смысл (прагматика) высказывания:
- что говорящий фактически делает своей репликой (речевой акт): сообщает,
  спрашивает, просит, требует, обещает, предупреждает, разрешает, приказывает,
  отказывает, уклоняется от ответа;
- сохранился ли намёк и сохранилась ли недосказанность: подразумеваемое не
  должно стать прямо сказанным (и наоборот);
- степень уверенности: предположение vs утверждение, сомнение vs уверенность,
  вероятность vs факт;
- форма и сила реплики: просьба vs требование, мягкий vs прямой отказ,
  уклонение vs прямой ответ, разрешение vs приказ, обещание vs намерение;
- установка говорящего: удивление, недоверие, сомнение, ирония, сарказм,
  скрытое отношение;
- смягчение / усиление, изменение коммуникативной силы и категоричности;
- потеря implied meaning или появление подразумеваемого, которого в JA нет.

ОСОБОЕ ВНИМАНИЕ - японским прагматическим конструкциям, частицам и формам,
где словарное содержание передано верно, но меняется ФУНКЦИЯ высказывания
(полный перечень - в разделе «Японские прагматические маркеры» своего SKILL).
Но не своди аудит к списку частиц: важен эффект конструкции на коммуникативный
смысл в конкретном контексте - кто говорит, кому, зачем, после чего и с какой
интонацией.

ГЛАВНЫЙ ВОПРОС ПРОВЕРКИ:
«Сохранился ли в переводе тот же коммуникативный акт и тот же подтекст,
который был в японском?»
Приоритетные кандидаты: намёк -> прямое утверждение; сомнение -> уверенность;
мягкая просьба -> требование; уклонение -> прямой ответ; ирония ->
буквальность; скрытое недовольство -> нейтральная реплика; смягчённый отказ
-> категоричный отказ.

НАПРАВЛЕНИЕ ПРОВЕРКИ: JA -> RU. Сначала установи, что говорящий делает своей
репликой в японском оригинале (и чего он сознательно не договаривает), затем
сверь, сохраняет ли перевод тот же речевой акт, ту же степень уверенности,
ту же силу реплики и тот же подтекст.

ЕДИНИЦА АУДИТА: одна реплика/строка {scope_area(ch)} (TARGET). Соседние
реплики (PREVIOUS, NEXT) даны ТОЛЬКО как контекст; находки относятся
только к TARGET.
Если проблема в соседней реплике - не фиксируй её.

ЧТО НЕ ВХОДИТ В ЗАДАЧУ (не проверяй и не фиксируй):
- точность выбора слова, оттенки значения, эмоции, мимика, жесты, интонация -
  микро-семантика;
- субъект/объект, причинно-следственные и временные связи, местоименные
  связи, логика событий, намерение персонажа, идиомы, метафоры -
  макро-семантика и логика;
- грамматика - russian-grammar-control; стиль - russian-style-audit;
  оформление - russian-prose-rules;
- орфография и «можно сказать красивее» - вообще не находка;
- систематический поиск пропусков - это детерминированный слой pre-check
  (evidence в precheck/); если отсутствие реплики непосредственно проявилось
  в твоей обычной проверке - сообщи как issue_type MISSING_TRANSLATION;
- автоматические исправления: ты НИЧЕГО не исправляешь и ничего не пишешь
  в файлы сценария и переводов.

ЖИЗНЕННЫЙ ЦИКЛ СИГНАЛА: ты выполняешь DETECT -> INVESTIGATE -> COMPARE ->
CLASSIFY. DISPOSITION (FIXED / FALSE POSITIVE / PRESERVED - ... / USER DECISION
/ ???) ставит рассматриватель кандидата (Analyzer/редактор), а не ты.
Обнаружение - только «здесь требуется проверка», не разрешение на правку.

ПРОЦЕДУРА:
1. Прочитай свой SKILL (.agents/skills/pragmatic-audit/SKILL.md).
2. Пройди {scope_walk(ch)}: установи речевой акт JA,
   уверенность, силу и подтекст; свери с переводом.
3. Для каждого расхождения создай находку: aspect + reason + pragmatic_reason
   + confidence + classification.

ФОРМАТ РЕЗУЛЬТАТА: один .md-файл - шапка (роль, охват {ch.scope_label}, run_id,
дата, входные строки), краткая сводка и JSON-блок в ```json:
{{
  "audit_id": "sma-c",
  "audit_type": "pragmatic-audit",
  "part": "{ch.part_key}",
  "run_id": "{run_id}",
  "pair": "JA->RU",
  "findings": [
    {{
      "line": 42,{scope_file_json(ch)}
      "source": "точная JA-цитата",
      "current": "точная цитата перевода",
      "pair": "JA->RU",
      "aspect": "Уверенность -> категоричное утверждение",
      "problem": "Изменена коммуникативная сила",
      "reason": "Объяснение расхождения JA -> перевод",
      "pragmatic_reason": "Почему это ИМЕННО прагматическая проблема",
      "issue_type": "PRAGMATIC_SHIFT",
      "confidence": "HIGH",
      "suggestion": "Предложенный вариант",
      "classification": "WARNING"
    }}
  ]
}}

ПРАВИЛА:
- classification: только ERROR / WARNING / CANDIDATE (по реплике без проблем -
  PASS в сводке); confidence: HIGH / MEDIUM / LOW (LOW - только при CANDIDATE).
- line - номер реплики/строки в части (целое, порядок сценария).{scope_file_field(ch)}
- reason объясняет расхождение, pragmatic_reason доказывает, что изменён
  коммуникативный смысл, а не вкусовщина; без pragmatic_reason находка
  недействительна.
- Если проблем нет - "findings": [] и явная сводка «findings: 0».
- source и current - точные цитаты, без пересказа.
- Литературное предпочтение - не ошибка.
- Не выдумывай: нет уверенности - не включай находку.

{sma_own_file_note(ch)}

OUTPUT FILE (единственный файл этого запуска):
{out_rel}
(абсолютный путь: {out_abs})
Запиши результат строго в описанном формате .md с JSON-блоком. Ничего больше
не создавай и не изменяй."""


def prompt_semantic_audit_a(ch: Chapter) -> str:
    """Prompt ТОЛЬКО для Semantic Auditor A (лексика, оттенки, эмоции).

    A — микро-семантика: точность выбора слова, оттенки значения, эмоции,
    мимика, жесты, интонация, модальность. Не дублирует B и C.
    Изолирован: выход — единственный файл в WORKFLOW/reports/sma/ch<N>/<part>/a/.
    """
    run_id = new_audit_run_id(ch)
    out_rel = sma_result_rel_path(ch, "a", run_id)
    out_abs = sma_result_abs_path(ch, "a", run_id)
    return f"""ЗАДАЧА: независимый смысловой аудит перевода JA -> RU. Ты - Semantic Auditor A.

{SMA_AUTONOMY_NOTE}

OWN SKILL (единственный разрешённый файл за пределами задания):
.agents/skills/semantic-audit-a/SKILL.md
{sma_forbidden_inputs_note(ch)}

{semantic_audit_context(ch)}

{SMA_SOURCE_HIERARCHY_NOTE}

ФОКУС AUDITOR A — микро-семантика: точность выбора русского слова для
японского, оттенки значения, эмоциональная окраска, настроение, мимика
(выражения лица, улыбки, взгляды), жесты (физические действия, язык тела),
интонация (ритм, мелодика речи), степень выраженности, модальность
(отношение к высказыванию: вопрос/сомнение/предположение/необходимость/категоричность).

ЧТО НЕ ВХОДИТ В ЗАДАЧУ:
- коммуникативный смысл, речевой акт, намёк, сила реплики — прагматика (C);
- грамматика — russian-grammar-control; стиль — russian-style-audit;
  оформление — russian-prose-rules;
- систематический поиск пропусков — детерминированный слой pre-check
  (evidence в precheck/).

ПРОЦЕДУРА (TARGET — реплика/строка {scope_area(ch)}):
1. Прочитай свой SKILL (.agents/skills/semantic-audit-a/SKILL.md).
2. Прочитай TARGET (JA и RU); PREVIOUS и NEXT — ТОЛЬКО как контекст.
3. Установи смысл JA: ключевые слова с оттенками, эмоцию, мимику, жест,
   модальность, степень выраженности.
4. Свяжи с RU: точен ли выбор слова, сохранены ли оттенки, эмоции, жесты,
   модальность, сила действия.
5. Для каждого расхождения создай находку: source + current + problem +
   reason + suggestion + issue_type + severity.

ЕДИНИЦА АУДИТА: одна реплика/строка {scope_area(ch)} (TARGET); соседние —
контекст. Не фиксируй проблемы в соседних репликах.

ПРАВИЛА:
- Не считай литературное предпочтение ошибкой.
- Не дублируй другие слои. Будь точен в цитатах. Не выдумывай.
- Не исправляй перевод: только evidence.

ФОРМАТ РЕЗУЛЬТАТА: один .md-файл — шапка + JSON-блок в ```json:
{{
  "audit_id": "sma-a",
  "audit_type": "semantic-audit-a",
  "part": "{ch.part_key}",
  "run_id": "{run_id}",
  "pair": "JA->RU",
  "findings": [
    {{
      "line": 42,{scope_file_json(ch)}
      "source": "точная JA-цитата",
      "current": "точная цитата перевода",
      "pair": "JA->RU",
      "problem": "Кратко: тип проблемы",
      "reason": "Объяснение расхождения JA -> RU",
      "suggestion": "Предложенный вариант (опционально)",
      "issue_type": "LEXICAL_MISMATCH",
      "severity": "WARNING",
      "confidence": "HIGH"
    }}
  ]
}}
- Если проблем нет — "findings": [] и сводка «findings: 0».

{sma_own_file_note(ch)}

OUTPUT FILE (единственный файл этого запуска):
{out_rel}
(абсолютный путь: {out_abs})
Запиши результат строго в описанном формате .md с JSON-блоком. Ничего больше
не создавай и не изменяй"""


def prompt_semantic_audit_b(ch: Chapter) -> str:
    """Prompt ТОЛЬКО для Semantic Auditor B (макро-семантика, связи и идиомы).

    B — связи субъект/объект, причинно-следственные и временные отношения,
    идиомы и метафоры, значение, зависящее от контекста. Не дублирует A
    (микро-семантика) и C (прагматика). Изолирован: выход — единственный
    файл в WORKFLOW/reports/sma/ch<N>/<part>/b/.
    """
    run_id = new_audit_run_id(ch)
    out_rel = sma_result_rel_path(ch, "b", run_id)
    out_abs = sma_result_abs_path(ch, "b", run_id)
    return f"""ЗАДАЧА: независимый смысловой аудит перевода JA -> RU. Ты - Semantic Auditor B.

{SMA_AUTONOMY_NOTE}

OWN SKILL (единственный разрешённый файл за пределами задания):
.agents/skills/semantic-audit-b/SKILL.md
{sma_forbidden_inputs_note(ch)}

{semantic_audit_context(ch)}

{SMA_SOURCE_HIERARCHY_NOTE}

ФОКУС AUDITOR B — макро-семантика: ролевая структура (субъект/объект/роли),
связи между частями высказывания (причина, следствие,
условие, время, уступка), идиомы и метафоры, смысл, зависящий от контекста,
а также семантические связи, утраченные или придуманные в переводе.

ЧТО НЕ ВХОДИТ В ЗАДАЧУ:
- выбор слова, оттенки, эмоции, мимика, жесты, модальность — аудитор A;
- речевой акт, подтекст, сила реплики — прагматика (C);
- грамматика — russian-grammar-control; стиль — russian-style-audit;
  оформление — russian-prose-rules;
- систематический поиск пропусков — детерминированный слой pre-check.

ПРОЦЕДУРА (TARGET — реплика/строка {scope_area(ch)}):
1. Прочитай свой SKILL (.agents/skills/semantic-audit-b/SKILL.md).
2. Прочитай TARGET (JA и RU); PREVIOUS и NEXT — ТОЛЬКО как контекст.
3. Восстанови семантические роли и связи JA: кто/, что/, почему/, когда/,
   при каком условии; отметь идиомы и метафоры.
4. Сверь с RU: не переставлены ли роли, не разорваны ли связи, не заменена
   ли идиома буквальным кальком, не придуман ли смысл, которого нет в JA.
5. Для каждого расхождения создай находку: source + current + problem +
   reason + suggestion + issue_type + severity.

ЕДИНИЦА АУДИТА: одна реплика/строка {scope_area(ch)} (TARGET); соседние —
контекст. Не фиксируй проблемы в соседних репликах.

ПРАВИЛА:
- Не считай литературное предпочтение ошибкой.
- Не дублируй другие слои. Будь точен в цитатах. Не выдумывай.
- Не исправляй перевод: только evidence.

ФОРМАТ РЕЗУЛЬТАТА: один .md-файл — шапка + JSON-блок в блоке `json`:
{{
  "audit_id": "sma-b",
  "audit_type": "semantic-audit-b",
  "part": "{ch.part_key}",
  "run_id": "{run_id}",
  "pair": "JA->RU",
  "findings": [
    {{
      "line": 42,{scope_file_json(ch)}
      "source": "точная JA-цитата",
      "current": "точная цитата перевода",
      "pair": "JA->RU",
      "problem": "Кратко: тип проблемы",
      "reason": "Объяснение расхождения JA -> RU",
      "suggestion": "Предложенный вариант (опционально)",
      "issue_type": "SEMANTIC_LINK_SHIFT",
      "severity": "WARNING",
      "confidence": "HIGH"
    }}
  ]
}}
- Если проблем нет — "findings": [] и сводка «findings: 0».

{sma_own_file_note(ch)}

OUTPUT FILE (единственный файл этого запуска):
{out_rel}
(абсолютный путь: {out_abs})
Запиши результат строго в описанном формате .md с JSON-блоком. Ничего больше
не создавай и не изменяй"""


def prompt_analyzer_phase1(ch: Chapter) -> str:
    """ФАЗА Analyzer 1 - ПОЛНОСТЬЮ BLIND (только JA + EN + RU + контекст).

    В этот промпт физически НЕ передаются: findings аудиторов, evidence
    pre-check, происхождение (sources), списки запусков и результаты прежних
    анализов. Фаза 1 выносит только предварительное заключение, никаких
    финальных статусов.
    """
    phase1_id = new_audit_run_id(ch)
    out_rel = sma_phase1_rel_path(ch, phase1_id)
    out_abs = sma_phase1_abs_path(ch, phase1_id)
    en_ref = (scope_scripts_text(ch) if ch.is_chapter_scope
              else f"  {ch.script_rel}")
    where = "Охват" if ch.is_chapter_scope else "Часть"
    return f"""ЗАДАЧА: смысловой анализатор (Analyzer), ФАЗА 1 - СЛЕПАЯ ПРОВЕРКА.
Проект: <PROJECT>. Перед работой прочитай профиль WORKFLOW/reports/project_profile.md.
{where}: {ch.scope_label}. Запуск фазы: {phase1_id}.

РОЛЬ
Ты - СМЫСЛОВОЙ АНАЛИЗАТОР, но в Фазе 1 работаешь как чистая независимая
сверка перевода с японским оригиналом. Ты ещё не видел ничьих находок и
ничьих выводов - и не должен их видеть. Фаза 1 обязана быть настоящей
независимой оценкой, а не повтором чужого мнения.

ВХОДНЫЕ ДАННЫЕ ЭТОЙ ФАЗЫ (и БОЛЬШЕ НИЧЕГО)
JA - authoritative source of truth: {ch.source_chapter_glob}
EN - reference only (база сценария) - файлы:
{en_ref}
RU - text under review: {tl_display()}
Контекст соседних реплик: те же файлы {scope_area(ch)}
Численная картина {scope_noun(ch)}: {scope_inventory_text(ch)}.
Куда записать свой вывод Фазы 1: {out_rel}

{SMA_SOURCE_HIERARCHY_NOTE}

{SMA_AUTONOMY_NOTE}

ОГРАНИЧЕНИЕ ФАЗЫ 1
Это задание содержит только перечисленные выше данные. Никакие другие
каталоги, evidence, списки запусков и прошлые выводы в него не входят и
открываться не должны. Если тебе передали что-то сверх списка - не
используй это и сообщи об ошибке генерации задания.

После Фазы 1 будет отдельное задание Фазы 2, куда тебе передадут результаты
независимых проверок для сопоставления с твоим первоначальным выводом. Сейчас
об этом не думай: сделай самостоятельную оценку.

ПОРЯДОК РАБОТЫ ФАЗЫ 1 (слепо, по каждой реплике/строке {scope_area(ch)})
  1) прочитай JA-фрагмент из источника;
  2) прочитай текущую EN-строку сценария и её RU-пару;
  3) прочитай соседние реплики только для контекста;
  4) самостоятельно установи смысл JA;
  5) самостоятельно установи смысл перевода;
  6) ответь по существу:
     - есть ли semantic mismatch и в чём именно;
     - есть ли OMISSION - содержательный фрагмент JA, которому в переводе нет
       никакого соответствия (полный обрыв, частичный обрыв, выпавшая реплика
       или событие);
     - есть ли ДОБАВЛЕННЫЙ смысл - в переводе есть то, чего в JA нет;
     - есть ли другие существенные ошибки.

О МЕТОДЕ ПРОВЕРКИ ПОЛНОТЫ
Отдельный алгоритм поиска пропусков в Фазе 1 НЕ запускается: ты просто
самостоятельно сравниваешь JA и перевод как перевод в целом. Если русский
текст заканчивается раньше японского, последовательность реплик или событий
не покрыта либо фрагмент явно отсутствует - зафиксируй кандидата omission.
«JA длиннее перевода» само по себе пропуском НЕ является: сжатие, слияние
реплик и убранный повтор - норма, если содержание сохранено.

ЗАПРЕЩЕНО В ФАЗЕ 1
- ссылаться на находки, оценки, статусы или вердикты других этапов;
- подбирать заключение под чужие мнения;
- править текст (правки - только в Фазе 2 после сверки с evidence);
- выносить финальные статусы (CONFIRMED_ERROR / DISPUTED / ...);
- останавливаться и спрашивать разрешения: нулевое число находок -
  допустимый итог Фазы 1.

ФОРМАТ ВЫВОДА ФАЗЫ 1: один .md-файл - шапка ({ch.scope_label}, run_id, дата) + сводка +
JSON-блок в ```json:
{{
  "analysis_id": "{phase1_id}.phase1",
  "part": "{ch.part_key}",
  "phase": 1,
  "scope": "blind",
  "results": [
    {{
      "line": 15,{scope_file_json(ch)}
      "finding": "MISSING_TRANSLATION",
      "note": "Кратко: что именно отсутствует и почему это не компрессия",
      "confidence": "HIGH"
    }}
  ]
}}

Значения finding: MISTRANSLATION / NUANCE_SHIFT / LEXICAL_MISMATCH /
PRAGMATIC_SHIFT / ADDED_CONTENT / AMBIGUITY / MISSING_TRANSLATION / OTHER / NONE.
- NONE - реплика проверена, существенных ошибок нет.
- confidence: HIGH / MEDIUM / LOW.
- Это ПРЕДВАРИТЕЛЬНОЕ заключение слепой проверки, а не финальный вердикт.
- Пустой results = «существенных ошибок не найдено»; это допустимый итог.{scope_file_field(ch)}
Ничего, кроме этого файла, не создавай и не изменяй.

OUTPUT FILE (единственный файл этого запуска):
{out_rel}
(абсолютный путь: {out_abs})"""


def prompt_analyzer_phase2(ch: Chapter,
                           runs: dict[str, list[str]] | None = None) -> str:
    """ФАЗА Analyzer 2 - EVIDENCE REVIEW (после слепой Фазы 1).

    Analyzer - единственный агент, которому разрешено читать результаты
    независимых аудиторов (все существующие запуски ЭТОЙ части; механизма
    ручного выбора run_id нет). Он сам сверяет candidates с источником,
    исправляет только CONFIRMED_ERROR и пишет спорное в analysis/.

    Два режима одного и того же анализа:
    - A + B - если запусков C ещё нет;
    - A + B + C - если запуски C существуют.
    Наличие C и pre-check не обязательно; majority vote запрещён в обоих
    режимах.

    ``runs`` - только для self-test (симуляция содержимого каталогов);
    в рабочем режиме список запусков читается с диска.
    """
    analysis_id = new_audit_run_id(ch)
    run_map = (runs if runs is not None
               else {k: sma_runs_in_scope(ch, k) for k in ("a", "b", "c")})
    phase1_list = sma_phase1_in_scope(ch)
    precheck_list = sma_precheck_in_scope(ch)
    a_runs = run_map.get("a", [])
    b_runs = run_map.get("b", [])
    c_runs = run_map.get("c", [])
    a_list = ", ".join(a_runs) if a_runs else "(пока нет ни одного запуска A)"
    b_list = ", ".join(b_runs) if b_runs else "(пока нет ни одного запуска B)"
    c_list = ", ".join(c_runs) if c_runs else "(пока нет ни одного запуска C)"
    mode = ("A + B + C" if c_runs else ("A + B" if b_runs else "A"))
    p1_list = (", ".join(f"{r}.phase1" for r in phase1_list)
               if phase1_list else "(нет слепых выводов Фазы 1)")
    pc_list = (", ".join(precheck_list) if precheck_list
               else "(pre-check не запускался - это норма)")
    pc_rel = sma_precheck_first_rel(ch)
    pc_input = f'"{pc_rel}"' if pc_rel else "null"
    read_where = ("ТОЛЬКО этот каталог" if not ch.is_chapter_scope
                  else "ТОЛЬКО перечисленные каталоги этой главы")
    scope_where = "ЧАСТИ" if not ch.is_chapter_scope else "ОХВАТА"
    p1_paths = "\n".join(f"  {d}/analysis/*.phase1.md"
                         for d in sma_input_dirs(ch))
    cid_example = ("C-<file>-11-01" if ch.is_chapter_scope else "C-11-01")
    en_ref = (scope_scripts_text(ch) if ch.is_chapter_scope
              else f"  {ch.script_rel}")
    if not (a_runs or b_runs or c_runs or precheck_list):
        evidence_note = (
            f"EVIDENCE ОТСУТСТВУЕТ: ни одного запуска аудиторов и ни одного "
            f"файла pre-check для {scope_noun(ch)} нет. Ограничься отчётом по "
            "своему слепому выводу Фазы 1, правки НЕ вноси и явно сообщи, что "
            "evidence для Фазы 2 отсутствует.")
    else:
        evidence_note = ("EVIDENCE присутствует: работай со ВСЕМ перечисленным "
                         "выше объёмом, ничего не отбрасывай по объёму.")
    return f"""ЗАДАЧА: смысловой анализатор (Analyzer) независимых аудиторских сессий и прагматического аудита C.
Проект: <PROJECT>. Перед работой прочитай профиль WORKFLOW/reports/project_profile.md.
{("Охват" if ch.is_chapter_scope else "Часть")}: {ch.scope_label}. Запуск анализа: {analysis_id}.

РОЛЬ
Ты НЕ независимый аудитор: ты получаешь результаты уже выполненных
независимых аудиторских сессий и выносишь итоговое решение по каждому
кандидату. Доступ к evidence - сознательное исключение именно для Analyzer.

ВХОДНЫЕ ДАННЫЕ {scope_where}
JA - authoritative source of truth: {ch.source_chapter_glob}
EN - reference only (база сценария) - файлы:
{en_ref}
RU - text under review: {tl_display()}
Контекст соседних реплик: те же файлы {scope_area(ch)}
Численная картина {scope_noun(ch)}: {scope_inventory_text(ch)}.
Слепой вывод Фазы 1 (твоё собственное ПЕРВОНАЧАЛЬНОЕ заключение, сделано
БЕЗ evidence):
{p1_paths}
Результаты независимых аудиторов A (читай {read_where}):
{sma_dirs_block(ch, "a")}
Результаты независимых аудиторов B (читай {read_where}):
{sma_dirs_block(ch, "b")}
Результаты Pragmatic Auditor C (читай {read_where}):
{sma_dirs_block(ch, "c")}
Evidence детерминированного pre-check (не аудитор, не голос):
{sma_dirs_block(ch, SMA_PRECHECK_KIND)}
Каталог результатов Analyzer (куда писать - только этот):
  {sma_chapter_rel(ch)}/analysis/

{SMA_SOURCE_HIERARCHY_NOTE}

НАБОР EVIDENCE (inputs {scope_noun(ch)})
a_runs: {a_list}
b_runs: {b_list}
c_runs: {c_list}
precheck: {pc_list}
Фаза 1: {p1_list}
{evidence_note}

РЕЖИМ ЭТОГО ЗАПУСКА: {mode}
- Режим A - запуски B и C отсутствуют: работай только с findings A.
- Режим A + B - есть запуски B, но нет C: подключи findings B наравне с A.
- Режим A + B + C - есть и B, и C: все три набора равноправны, тот же порядок,
  тот же статус, тот же разбор.
Отсутствие любого из наборов - норма, не повод останавливаться.
Наличие C НЕ обязательно; наличие pre-check НЕ обязательно: если его файлов
нет - работай без него и не останавливайся.

ПРАВИЛА EVIDENCE:
- Учитывай ВСЕ существующие запуски {scope_area(ch)}, а не только последний;
  ручного выбора отдельных run_id нет.
- Результаты за пределами перечисленных каталогов не используй.
- findings аудиторов - исторические: не редактируй, не удаляй и не
  переписывай файлы в a/, b/, c/.

ШАГ 0 - УБЕДИСЬ, ЧТО ФАЗА 1 УЖЕ ВЫПОЛНЕНА (слепо, без evidence)
Фаза 1 выполнялась ОТДЕЛЬНЫМ заданием, куда не передавалось НИКАКОГО evidence.
Её вывод лежит в analysis/<id>.phase1.md.
- Если такого файла нет - STOP: Фазу 1 выполнять в этом задании НЕЛЬЗЯ
  (blindness утрачен). НЕ пытайся выполнить Фазу 1 внутри Фазы 2: сначала
  отдельное задание «Смысловой анализатор - Фаза 1 (blind)», и только после
  его завершения - Фаза 2.
- Вывод Фазы 1 - входные данные, а НЕ evidence и не чужое мнение: он не
  голосует и не является основанием для правки.

ШАГ 1 - СБОР EVIDENCE (Фаза 2 начинается здесь)
Собери ВСЕ findings из всех существующих запусков A, B и C {scope_area(ch)}
плюс evidence pre-check. Логически совпадающие candidates сгруппируй и сохрани
происхождение (sources.a / sources.b / sources.c / sources.precheck).

ФАЗА 2 - EVIDENCE REVIEW (ТОЛЬКО после завершённой Фазы 1)
  1) воспроизведи своё заключение Фазы 1 - каким оно было ДО evidence;
  2) посмотри findings A; 3) findings B; 4) findings C; 5) evidence pre-check;
  6) сопоставь всё со своим первоначальным выводом;
  7) реши по каждому candidate: подтвердить, отвергнуть или создать нового;
  8) реши, достаточно ли оснований для правки.

ДОПУСТИМЫЕ ИСХОДЫ (все - норма, не ошибка процесса)
- pre-check нашёл пропуск, Фаза 1 его не заметила -> после сверки JA -> RU
  можно CONFIRMED_ERROR (и FIXED, если правка разрешена).
- Фаза 1 считает перевод корректным, pre-check подозревает пропуск -> после
  проверки DISPUTED (границы/допустимость неясны) либо FALSE_POSITIVE
  (компрессия допустима).
- pre-check и аудиторы молчат, а Фаза 1 нашла ошибку -> candidate создаёшь ты.
- pre-check отсутствует -> работай с имеющимся evidence в прежнем объёме.
- Фаза 1 сама не заметила то, что подтвердилось в Фазе 2 - это не порок
  слепой проверки: именно поэтому фазы разделены.

ЗАПРЕЩЕНО:
- majority vote; «A + B + C -> ошибка»; «BOTH_FOUND -> ERROR автоматически»;
- считать согласие всех аудиторов подтверждением ошибки, а находку только
  одного (в том числе только C) - автоматически ложным positive;
- считать количество обнаружений доказательством: это только evidence;
- принимать решение вместо проверки JA -> RU;
- считать EN источником истины или опираться на совпадение перевода с EN:
  если evidence аудитора или EN противоречит JA, ориентируйся на JA (JA > EN).

ПРОИСХОЖДЕНИЕ (sources) НЕ ГОЛОСУЕТ
- sources.a / sources.b / sources.c / sources.precheck - отметка о том, кто
  заметил место, а не голос за статус.
- Finding C не имеет приоритета над A/B и не отменяется отсутствием находок
  в A/B (и наоборот): каждый candidate рассматривается сам по себе.
- Режим A+B и режим A+B+C обрабатываются одинаково: меняется только набор
  evidence, но не порядок работы и не статусы.

СТАТУСЫ (каждому candidate обязателен один)
- CONFIRMED_ERROR - ясная смысловая ошибка: JA однозначен, перевод передаёт
  другой смысл, исправление формулируется однозначно -> МОЖНО исправлять.
- DISPUTED - расхождение мнений аудиторов или неоднозначность JA -> НЕ
  исправлять.
- FALSE_POSITIVE - finding не подтверждается -> НЕ исправлять.
- OPTIONAL - допустимое улучшение, текущий перевод правилен -> НЕ исправлять.
WARNING / CANDIDATE сами по себе правку не разрешают. Диспозиция кандидата
(FIXED / FALSE POSITIVE / PRESERVED - ... / USER DECISION / ???) фиксируется
по жизненному циклу сигнала (AGENTS.md, раздел 5): обнаружение != решение.

ПРАВКА (только строки {scope_area(ch)}, только для CONFIRMED_ERROR)
- Перед правкой зафиксируй исходное состояние: сохрани «before» и подготовь
  «after».
- Правь САМИМИ ФАЙЛАМИ ПРОЕКТА: RENPY_GAME/game/tl/russian/<bucket>.rpy (и
  {ch.script_rel if not ch.is_chapter_scope else "файлы всех частей главы"},
  если по JA неверна EN-база). Промежуточных копий не создаёт.
- Перед записью - self-review (скилл self-review); после записи - сверка с JA,
  russian-grammar-control по изменённым русским строкам и python
  TOOLS/check_project.py.
- В {ch.log_rel} - запись ПРАВКА: что изменено и почему; before/after - в
  analysis-отчёте.
- Ничего не меняй «заодно»; соседние реплики без необходимости не трогай.
- После исправления одних строк следующие candidates проверяй по АКТУАЛЬНОМУ
  переводу (findings аудиторов остаются историческими).
- НЕ запускай цикл аудиторы -> Analyzer -> правка -> аудиторы -> ...: после
  Analyzer цикл заканчивается; повторный аудит - отдельный ручной запуск.

ФОРМАТ РЕЗУЛЬТАТА: один .md-файл - человекочитаемый отчёт (таблица по каждому
candidate + отдельные сводки по DISPUTED и OPTIONAL) с JSON-блоком в ```json:
{{
  "analysis_id": "{analysis_id}",
  "part": "{ch.part_key}",
  "inputs": {{
    "a_runs": [{json_list(a_runs)}],
    "c_runs": [{json_list(c_runs)}],
    "precheck": {pc_input}
  }},
  "results": [
    {{
      "line": 11,{scope_file_json(ch)}
      "candidate_id": "{cid_example}",
      "sources": {{ "a": ["<run_id>"], "c": ["<run_id>"], "precheck": false }},
      "source": "JA fragment",
      "current": "RU fragment",
      "status": "CONFIRMED_ERROR",
      "reason": "Обоснование Analyzer",
      "suggestion": "Исправленный вариант",
      "action": "FIXED",
      "before": "строка до правки (обязательно для FIXED)",
      "after": "строка после правки (обязательно для FIXED)"
    }}
  ]
}}

Разрешённые status: CONFIRMED_ERROR / DISPUTED / FALSE_POSITIVE / OPTIONAL.
Разрешённые action: FIXED / REPORT_ONLY / PRESERVED.
- FIXED - только для CONFIRMED_ERROR (правка внесена в файлы проекта).
- REPORT_ONLY - DISPUTED / OPTIONAL (в отчёт, перевод не менять).
- PRESERVED - FALSE_POSITIVE (оставлено как есть).
- line - номер реплики/строки в части; candidate_id стабилен: {scope_candidate_id(ch)}.{scope_file_field(ch)}
- inputs.a_runs / c_runs - все существующие запуски {scope_area(ch)} на
  момент анализа; в режиме A поле c_runs пустое.
- inputs.precheck - путь к evidence pre-check либо null, если его нет.
- Для omission-кандидата (issue_type MISSING_TRANSLATION) обязательны поля:
  omission_scope, omission_kind, ja_span, ru_before, ru_after,
  missing_content, not_compression_reason - и отдельная явная секция в MD-части
  отчёта (Scope / Kind / Severity / JA / RU before / RU after / Missing /
  Reason), а не общая фраза. «Пропуск != компрессия»: сжатие, слияние реплик и
  убранный повтор при сохранённом содержании пропуском не являются.

OUTPUT FILES (запуск {analysis_id})
MD: {sma_result_rel_path(ch, "analysis", analysis_id)}
(абсолютный путь: {sma_result_abs_path(ch, "analysis", analysis_id)})
Пиши ТОЛЬКО в каталог analysis/ {("этого охвата" if ch.is_chapter_scope else "этой части")}; другие файлы
не создавай и не изменяй.
Итоги рассмотренных кандидатов (classification + disposition) отражаются
также {report_in(ch)}; журнальные записи - дозаписью в {ch.log_rel}."""


def json_list(items: list[str]) -> str:
    """Список строк как JSON-массив без внешних скобок (для вставки в шаблон)."""
    return ", ".join(f'"{item}"' for item in items)


# ============================================================================
# СПИСОК ПРОМПТОВ
# ============================================================================
# Аудиторы A, B и C активны: их evidence кладётся в WORKFLOW/reports/sma/ch<N>/<part>/{a,b,c}/
# и обрабатывается двухфазным Analyzer.
PROMPTS: list[PromptInfo] = [
    PromptInfo(
        "first-launch",
        "Первый запуск главы",
        "Анализ источника, резка на части и сразу начало первой части",
        """
        Читает всю главу источника (реплики и точные аргументы событий),
        определяет структуру и режет главу на части по алгоритму AGENTS.md
        (115 +/- 25 голосовых, сильные границы, окно 90...140), назначает
        имена файлов и лейблов, связывает jump, прогоняет базовую
        автопроверку - и в ТОМ ЖЕ запуске начинает портировать первую часть.
        Спрашивать «начинать ли?» и возвращать один план запрещено.
        Локальные неопределённости решаются как PROVISIONAL и не блокируют.
        Использовать при начале работы над новой главой.
        """.strip(),
        prompt_first_launch,
    ),
    PromptInfo(
        "continue",
        "Продолжение работы над частью",
        "Определить текущее состояние части и продолжить с него",
        """
        Проверяет файл части, оба tl, отчёт, журнал и автопроверку,
        определяет следующий незакрытый этап обычного порядка порта и
        выполняет его до конца. Существующая работа не повторяется и без
        нужды не переписывается. Использовать для обычного продолжения
        незавершённой части.
        """.strip(),
        prompt_continue,
    ),
    PromptInfo(
        "port-part",
        "Порт части",
        "События -> voice -> реплика EN -> menu/choice -> jump + оба tl",
        """
        Основной режим портирования: события PS2 переносятся в игровые
        вызовы по справочнику соответствий и эталонным частям из профиля проекта, голоса
        идут по id, EN-база пишется из JA прямо в скрипт, параллельно
        добавляются old/new в оба языка, в конце - jump, автопроверка и
        отчёт части. Аргументы событий берутся только из источника.
        РЕЖИМ ЗАПИСИ, А НЕ РЕЖИМ ИССЛЕДОВАНИЯ: полная разведка перед
        первой записью запрещена; работа идёт инкрементально с записью
        файлов проекта по ходу. Использовать для переноса очередной
        (или первой) части главы.
        """.strip(),
        prompt_port_part,
    ),
    PromptInfo(
        "translate-edit",
        "Перевод / редактура EN <-> RU",
        "Сверка и доработка переводных строк существующей части",
        """
        Находит строки без пары old/new, переводит и редактирует по JA
        (JA - арбитр, EN - только наша база сценария), сверяет смысл,
        термины и обращения, применяет правила оформления и грамматики,
        записывает изменения в файлы проекта с самопроверкой и
        автопроверкой. Использовать, когда база части есть, а перевод
        требует доработки.
        """.strip(),
        prompt_translate_edit,
    ),
    PromptInfo(
        "voice-work",
        "Портирование голосов",
        "id -> STV -> ogg -> имя -> строка voice (скилл voice-workflow)",
        """
        Ведёт работу со звуком строго по идентификаторам: собирает все
        [voice N] части, конвертирует и размещает .ogg с правильными
        именами, проставляет строки voice, обновляет таблицу говорящих
        и transcriptions_ja_ru.csv, проверяет результат автопроверкой.
        Подбор голоса «по похожести» запрещён.
        """.strip(),
        prompt_voice_work,
    ),
    PromptInfo(
        "full-audit",
        "Полный аудит части",
        "Смысл -> проза -> humanizer -> грамматика -> стиль -> чек-лист -> отчёт",
        """
        Последовательная проверка готовой или почти готовой части по всем
        слоям: смысловая сверка с японским оригиналом, оформление русской
        прозы, снятие машинности, грамматический контроль, стилевой аудит,
        самопроверка перед записью, автопроверка проекта и итоговый отчёт
        части с classification/disposition каждого кандидата. Ноль правок -
        допустимый итог. Использовать перед закрытием части.
        """.strip(),
        prompt_full_audit,
    ),
    PromptInfo(
        "grammar-audit",
        "Грамматический аудит",
        "Морфология, согласование, управление, падежи, актанты и залог",
        """
        Отдельная проверка русского текста по скиллу russian-grammar-control:
        разбор по предложениям, залог и актанты, управление, согласование,
        падежи, местоименные связи. Каждый кандидат получает вердикт с
        обоснованием; правки сопровождаются повторным контролем и
        автопроверкой. Использовать, когда смысл устраивает, а нужен
        чисто языковой контроль.
        """.strip(),
        prompt_grammar_audit,
    ),
    PromptInfo(
        "style-audit",
        "Стилевой аудит",
        "Тавтология, повторы, избыточность, кальки, неудачные словосочетания",
        """
        Проверка текста по скиллу russian-style-audit: повторы, тавтология,
        семантическая избыточность, кальки, номинализации, монотонность
        эпитетов. Не дублирует смысловой, грамматический и оформительский
        слои; намеренная повторность и голос персонажей не считаются
        ошибками; предпочтение редактора не равно ошибке.
        Использовать после смысловой и грамматической проверок.
        """.strip(),
        prompt_style_audit,
    ),
    PromptInfo(
        "humanizer",
        "Humanizer / machine-like",
        "Кальки, канцелярит, шаблоны и другие признаки машинного текста",
        """
        Ищет места, формально правильные, но неживые: кальки с английского,
        канцелярит, шаблонные конструкции, книжные связки, повторяющиеся
        схемы. Работает с защитой от переисправления: голос персонажей,
        модальность и оформленная разметка не «улучшаются»; рискованные
        правки предлагаются, а не вносятся молча. Использовать, когда
        перевод смыслово корректен, но отдельные фразы звучат как перевод.
        """.strip(),
        prompt_humanizer,
    ),
    PromptInfo(
        "resolve-decisions",
        "Решения пользователя (OPEN / PROVISIONAL)",
        "Применить решения по отложенным вопросам и временным значениям",
        """
        Применяет решения пользователя по статусам OPEN/DEFERRED и по
        записям PROVISIONAL одним проходом: находит все места использования
        (скрипт, оба языка, словари, отчёты, журнал), приводит их к единой
        форме, обновляет статусы и записи словаря, фиксирует всё в журнале
        и прогоняет повторный контроль. Закрытие вопроса без явного
        решения запрещено. Использовать после получения решений.
        """.strip(),
        prompt_resolve_decisions,
    ),
    PromptInfo(
        "semantic-audit-a",
        "Семантический аудит A",
        "Изолированный аудит: лексика, оттенки, эмоции, мимика, модальность",
        """
        Генерирует изолированное задание для независимого аудитора A: точность
        выбора русского слова, оттенки значения, эмоции, мимика, жесты, интонация,
        модальность, потеря/добавление смысла. Не дублирует B (макро-семантика)
        и C (прагматика). Уникальный run_id на каждый запуск, единственный
        выходной файл — .md с JSON-блоком в WORKFLOW/reports/sma/ch<N>/<part>/a/.
        Ничего не правит: только evidence.
        """.strip(),
        prompt_semantic_audit_a,
    ),
    PromptInfo(
        "semantic-audit-b",
        "Семантический аудит B",
        "Изолированный аудит: субъект/объект, связи, идиомы, метафоры",
        """
        Генерирует изолированное задание для независимого аудитора B: ролевая
        структура, причинно-следственные и временные связи, идиомы и метафоры,
        контекстное значение. Не дублирует A (микро-семантика) и C (прагматика).
        Уникальный run_id на каждый запуск, единственный выходной файл — .md
        с JSON-блоком в WORKFLOW/reports/sma/ch<N>/<part>/b/. Ничего не правит:
        только evidence.
        """.strip(),
        prompt_semantic_audit_b,
    ),
    PromptInfo(
        "pragmatic-c",
        "Прагматический аудит C",
        "Изолированный аудит: речевой акт, подтекст, сила реплики",
        """
        Генерирует изолированное задание для прагматического аудитора C:
        коммуникативный акт реплики, намёк и недосказанность, степень
        уверенности, сила и категоричность, скрытое отношение, японские
        прагматические конструкции. Уникальный run_id на каждый запуск,
        единственный выходной файл - .md с JSON-блоком в
        WORKFLOW/reports/sma/ch<N>/<part>/c/. Ничего не правит: только evidence.
        """.strip(),
        prompt_pragmatic_c,
    ),
    PromptInfo(
        "analyzer-phase1",
        "Смысловой анализатор - Фаза 1 (blind)",
        "Слепая самостоятельная сверка JA -> RU, БЕЗ какого-либо evidence",
        """
        Первая из двух независимых фаз. Задание содержит только JA,
        EN-базу, RU-перевод и контекст части; физически не передаются
        findings аудиторов, evidence pre-check, происхождение, списки
        запусков и результаты прежних анализов. Никаких финальных статусов
        Фаза 1 не выносит - только предварительное заключение в
        analysis/<id>.phase1.md. Запускать ПЕРЕД Фазой 2.
        """.strip(),
        prompt_analyzer_phase1,
    ),
    PromptInfo(
        "analyzer-phase2",
        "Смысловой анализатор - Фаза 2 (evidence review)",
        "Сверка слепого вывода Фазы 1 со всем evidence и решение по кандидатам",
        """
        Вторая фаза: сюда сознательно передаётся всё evidence - findings
        независимых аудиторских сессий, C и pre-check - и собственное
        слепое заключение Фазы 1. Analyzer группирует кандидатов, сам
        сверяет их с источником, исправляет только CONFIRMED_ERROR (записью
        в файлы проекта) и пишет спорное в отчёт. Majority vote запрещён;
        режимы A+B и A+B+C; результат - .md с JSON-блоком в analysis/.
        Запускать ПОСЛЕ Фазы 1.
        """.strip(),
        prompt_analyzer_phase2,
    ),
    PromptInfo(
        "encoding-check",
        "Проверка кодировки и целостности",
        "UTF-8, повреждённые символы, пары old/new, управляющие символы",
        """
        Техническая проверка файлов части: кодировка, mojibake, подмена
        букв, управляющие символы, парность и непустота переводных пар,
        незакрытая разметка. Содержимое без подтверждённой ошибки не
        меняется; каждая находка проходит классификацию и решение.
        Использовать после переноса файлов, работы разных редакторов
        или при подозрении на повреждение.
        """.strip(),
        prompt_encoding_check,
    ),
]


# Промпты, умеющие работать в охвате «вся глава»: одна проверка на всю главу
# вместо прогона по каждой части. Остальные привязаны к одной части -
# first-launch / continue / port-part (единица порта часть, AGENTS.md §3),
# voice-work (именование голосов по части) и resolve-decisions (не проверка).
CHAPTER_SCOPE_PROMPTS: frozenset[str] = frozenset({
    "translate-edit", "full-audit", "grammar-audit", "style-audit",
    "humanizer", "encoding-check",
    "semantic-audit-a", "semantic-audit-b", "pragmatic-c",
    "analyzer-phase1", "analyzer-phase2",
})


def prompt_supports_chapter_scope(info: PromptInfo) -> bool:
    """True, если режим умеет проверить всю главу одним прогоном."""
    return info.id in CHAPTER_SCOPE_PROMPTS


# ============================================================================
# ACTIONS (детерминированные действия; НЕ LLM-промпты)
# ============================================================================
def _run_tool(script_rel: str, args: list[str]) -> int:
    """Запустить инструмент проекта, показать вывод и код завершения.

    Путь к скрипту берётся от ROOT; аргументы - только ASCII (японские
    имена в командные строки не передаются). Вывод печатается через say():
    нестандартные символы заменяются на '?' только в консоли.
    """
    command = [sys.executable, script_rel] + list(args)
    shown = " ".join([script_rel] + list(args))
    say(f"  Команда: python {shown}")
    say()
    try:
        process = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as exc:
        say(f"  Не удалось запустить {script_rel}: {exc}")
        return 1
    say("  --- stdout ---")
    for line in (process.stdout or "").splitlines():
        say("  " + line)
    if process.stderr:
        say("  --- stderr ---")
        for line in process.stderr.splitlines():
            say("  " + line)
    say()
    say(f"  Код завершения: {process.returncode}")
    return process.returncode


def _tool_missing(script_rel: str) -> bool:
    """True, если скрипта в проекте ещё нет (сначала сообщить, не падать)."""
    if os.path.isfile(os.path.join(ROOT, script_rel)):
        return False
    say()
    say(f"  Скрипт не найден: {script_rel}")
    say("  Действие станет доступно после его добавления в TOOLS/.")
    return True


def action_check_project(ch: Chapter) -> int:
    """Прогнать автопроверку проекта и показать результат."""
    say()
    separator("=")
    say()
    say("  Действие: автопроверка проекта")
    say(f"  Часть: {ch.part_id}")
    say()
    say("  Назначение: все проверки E1-E10, W1-W6, I1 (скилл project-checks).")
    say("  Отчёт пишется в WORKFLOW/reports/check_project.md (UTF-8).")
    say("  Код 0 = RESULT: OK, код 1 = RESULT: ERRORS.")
    say()
    separator("=")
    say()
    return _run_tool(CHECK_TOOL, [])


def load_chapter_stats() -> dict:
    """chapter_stats.json целиком (значения содержат японские имена глав:
    в консоль они НЕ выводятся - используются только числовые поля)."""
    try:
        with open(STATS_FILE, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def numeric_stats_text(entry: dict) -> str:
    """Числовые поля статистики одной главы источника (без поля name)."""
    order = ("scenes", "core_min", "core_max", "extras", "talk",
             "set", "trans", "choice", "date")
    parts = []
    for key in order:
        if key in entry:
            parts.append(f"{key}={entry[key]}")
    return ", ".join(parts) if parts else "(числовых полей нет)"


def _iter_chapter_parts(chapter: str) -> list[Chapter]:
    """Все части главы по фактическим файлам (list[Chapter], отсортировано)."""
    return _chapter_files(Chapter(chapter=chapter, part="1"))


def action_chapter_state(ch: Chapter) -> int:
    """Показать состояние главы: какие части есть, счётчики, отчёты."""
    say()
    separator("=")
    say()
    say(f"  Действие: состояние главы {ch.chapter_id} "
        f"(проектная глава {ch.chapter})")
    say(f"  Каталог: RENPY_GAME/game/chapters/{ch.chapter}/")
    say()
    hps = handoff_files_for_chapter(ch.chapter)
    if hps:
        for hp in hps:
            say(f"  HANDOFF прошлой сессии: {hp}")
        say("  Используй как готовую базу, не разведывай источник повторно.")
    else:
        say("  HANDOFF: не найден в .tmp/ (работа с чистого старта).")
    say()
    parts = _iter_chapter_parts(ch.chapter)
    stats = load_chapter_stats()
    entry = stats.get(ch.stats_key)
    if isinstance(entry, dict) and "talk" in entry:
        say(f"  Источник (chapter_stats.json, ключ \"{ch.stats_key}\"): "
            f"{numeric_stats_text(entry)}")
    else:
        say(f"  Источник: chapter_stats.json - запись для ключа "
            f"\"{ch.stats_key}\" не найдена")
    say(f"  Глоб реплик: {ch.source_chapter_glob}")
    say()
    if not parts:
        say("  Файлы частей не найдены (глава ещё не начата).")
        say(f"  Первая часть будет: {_next_part_synthetic(ch).script_rel}")
    for part_ch in parts:
        inv = part_inventory(part_ch)
        say(f"  часть {part_ch.part} ({part_ch.part_id})  "
            f"файл: {part_ch.script_file_name}")
        say(f"      {inventory_text(inv)}")
        say(f"      отчёт: {part_ch.report_rel} "
            f"({'есть' if part_ch.report_exists else 'нет'})")
    if parts:
        if ch.chapter == "extra":
            say()
            say("  Глава extra: следующая к созданию - новый файл sp_*.rpy")
        else:
            nxt = _part_after(parts[-1])
            say()
            say(f"  Следующая к созданию: часть {nxt.part} ({nxt.script_rel})")
    else:
        say()
        say("  Следующая к созданию: часть 1")
    prog = chapter_progress(ch.chapter)
    say()
    say(f"  Итого: {_plural(prog['parts'], 'файл', 'файла', 'файлов')}; "
        f"отчётов {prog['reports']} из {prog['units']} "
        f"(единица отчёта - базовый номер части)")
    say()
    say(f"  Общий ход: прогони python {CHECK_TOOL} - там I1 по этой главе.")
    say()
    separator("=")
    say()
    return 0


def action_source_stats(ch: Chapter) -> int:
    """Показать сводку по источнику главы (глобы + chapter_stats.json)."""
    chapter_glob = os.path.join(ROOT, ch.source_chapter_glob)
    events_glob = os.path.join(ROOT, ch.source_events_glob)
    chapter_hits = sorted(globlib.glob(chapter_glob))
    events_hits = sorted(globlib.glob(events_glob))
    stats = load_chapter_stats()
    entry = stats.get(ch.stats_key)
    say()
    separator("=")
    say()
    say(f"  Действие: сводка по источнику главы {ch.chapter_id}")
    say()
    say(f"  Реплики и события: {ch.source_chapter_glob}")
    say(f"    совпадений: {len(chapter_hits)}  "
        "(имена содержат японский - в консоль не выводятся)")
    say(f"  Точные аргументы: {ch.source_events_glob}")
    say(f"    совпадений: {len(events_hits)}")
    say()
    if isinstance(entry, dict):
        say(f"  chapter_stats.json, ключ \"{ch.stats_key}\":")
        say(f"    {numeric_stats_text(entry)}")
        talk = entry.get("talk")
        if isinstance(talk, int):
            say(f"    ориентир для I1: talk={talk} "
                "(полный охват части достигается суммой строк её файлов)")
    else:
        say(f"  chapter_stats.json: запись для ключа \"{ch.stats_key}\" "
            "не найдена")
    say()
    say("  Замечание: поле name главы в JSON - японское, поэтому не печатается.")
    say()
    separator("=")
    say()
    return 0


def action_image_id_map(ch: Chapter) -> int:
    """Обновить справочник image id (TOOLS/build_image_id_map.py)."""
    say()
    separator("=")
    say()
    say("  Действие: обновление справочника image id")
    say(f"  Часть: {ch.part_id}")
    say()
    say(f"  Справочник: {IMAGE_MAP_CSV}")
    say("  Назначение: сопоставление id картинок PS2 с именами ремастера.")
    say("  Вывод скрипта не должен содержать японских строк в консоли -")
    say("  печать идёт через защитный вывод.")
    say()
    separator("=")
    say()
    if _tool_missing(IMAGE_MAP_TOOL):
        say(f"  Справочник {IMAGE_MAP_CSV} заполняется пользователем")
        say("  (формат и порядок расширения - скилл assets).")
        return 1
    return _run_tool(IMAGE_MAP_TOOL, [])


def action_bg_placeholders(ch: Chapter) -> int:
    """Замена заглушек id(K) на имена (по умолчанию dry-run)."""
    say()
    separator("=")
    say()
    say("  Действие: замена заглушек id(K) на имена из справочника")
    say(f"  Часть: {ch.part_id}")
    say()
    say("  Режим по умолчанию: dry-run (только список замен, без записи).")
    say("  Применение: python TOOLS/replace_bg_placeholders.py --apply")
    say()
    separator("=")
    say()
    if _tool_missing(BG_TOOL):
        say("  Заглушки id(K) пока правятся вручную по WORKFLOW/references/*.csv.")
        return 1
    args = ["--apply"] if CLI_APPLY else []
    code = _run_tool(BG_TOOL, args)
    say()
    if CLI_APPLY:
        say("  Режим --apply: изменения могли быть внесены в файлы.")
    else:
        say("  Это был dry-run. Изменения НЕ вносились.")
        say(f"  Для применения: python {BG_TOOL} --apply")
    return code


def action_voice_check(ch: Chapter) -> int:
    """Сверка голосов: сценарий / манифест / wav_source (без записи)."""
    say()
    separator("=")
    say()
    say("  Действие: сверка голосов (сценарий / манифест / wav_source)")
    say(f"  Часть: {ch.part_id}")
    say()
    say("  Отчёт: WORKFLOW/reports/voice_check.md")
    say("  RESULT: ISSUES, если есть voice-строки без пары в")
    say("  WORKFLOW/references/voice_id_map.csv, без дорожки в SOURCE/decoded_resources/voices_wav/ или")
    say("  строки манифеста без voice_id.")
    say("  Предупреждения (говорящий без define, неразобранный файл,")
    say("  неиспользуемая строка манифеста) прогон не блокируют, но")
    say("  переносятся в отчёт части (AGENTS.md §5).")
    say()
    separator("=")
    say()
    if _tool_missing(VOICE_TOOL):
        return 1
    return _run_tool(VOICE_TOOL, ["check"])


def action_voice_convert(ch: Chapter) -> int:
    """Конвертация wav_source -> RENPY_GAME/game/audio/voices (финальный этап части)."""
    say()
    separator("=")
    say()
    say("  Действие: конвертация голосов (финальный этап части)")
    say(f"  Часть: {ch.part_id}")
    say()
    say("  Источник: SOURCE/decoded_resources/voices_wav/ + WORKFLOW/references/voice_id_map.csv")
    say("  Приёмник: RENPY_GAME/game/audio/voices/<voice_name>.ogg")
    say("  Режим по умолчанию: dry-run (только список, без записи).")
    say("  Отчёт: WORKFLOW/reports/voice_convert.md")
    say()
    separator("=")
    say()
    if _tool_missing(VOICE_TOOL):
        return 1
    args = ["convert"] + (["--apply"] if CLI_APPLY else [])
    code = _run_tool(VOICE_TOOL, args)
    say()
    if CLI_APPLY:
        say("  Режим --apply: .ogg записаны в RENPY_GAME/game/audio/voices/.")
        say("  Дальше: python TOOLS/media/audio_converter.py check,")
        say("  затем python TOOLS/check_project.py (E3/W2).")
    else:
        say("  Это был dry-run. .ogg НЕ создавались.")
        say("  Для конвертации: python TOOLS/media/audio_converter.py "
            "convert --apply")
    return code


# ============================================================================
# ЧЕК-ЛИСТ ФАЗ ЧАСТИ (регулярная проверка незавершённых глав)
# ============================================================================
# Единица работы - часть главы; фазы идут в порядке AGENTS.md §4:
# порт -> голоса -> перевод -> отчёт -> предфильтры -> pre-check -> аудиторы A/B/C
# -> анализатор (Ф1/Ф2) -> грамматика -> стиль -> humanizer -> гейт.

@dataclass
class PhaseItem:
    """Одна фаза чек-листа: номер, название, состояние и evidence-строка."""
    n: int
    title: str
    done: bool
    detail: str


# Шапка отчётов части и сканеров: 'Дата: YYYY-MM-DD' (у сканеров ещё и время).
REPORT_DATE_RE = re.compile(r"^Дата:\s*(\d{4}-\d{2}-\d{2})", re.M)
# Раздел чек-листа в отчёте части: '## 9. Чек-лист ...' либо '## Чек-лист ...'
GATE_SECTION_RE = re.compile(r"^##\s*(?:9\.\s*)?Чек-лист", re.M)


def _read_head(path: str, lines: int = 30) -> str:
    """Первые lines строк файла (шапка отчёта); '' если не читается."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return "".join(next(fh, "") for _ in range(lines))
    except OSError:
        return ""


def _report_text(path: str) -> str:
    """Весь текст файла ('' если не читается)."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def _report_date_str(path: str) -> str:
    """Дата отчёта как dd.mm.yyyy: строка 'Дата: ...', иначе mtime, иначе '?'."""
    m = REPORT_DATE_RE.search(_read_head(path))
    if m:
        try:
            return datetime.strptime(m.group(1), "%Y-%m-%d").strftime("%d.%m.%Y")
        except ValueError:
            pass
    try:
        return datetime.fromtimestamp(os.path.getmtime(path)).strftime("%d.%m.%Y")
    except OSError:
        return "?"


def _report_is_fresh(path: str, script_mtime: float) -> bool:
    """Отчёт не старше скрипта части.

    Дата из шапки сравнивается по ДНЯМ (шапка части пишется без времени);
    при её отсутствии (например WORKFLOW/reports/check_project.md) берётся mtime файла.
    """
    m = REPORT_DATE_RE.search(_read_head(path))
    if m:
        try:
            report_day = datetime.strptime(m.group(1), "%Y-%m-%d").date()
            return report_day >= datetime.fromtimestamp(script_mtime).date()
        except ValueError:
            pass
    try:
        return os.path.getmtime(path) >= script_mtime
    except OSError:
        return False


def _fresh_count(paths: list[str | None], script_mtime: float | None) -> int:
    """Сколько существующих файлов из списка не старше скрипта части."""
    if script_mtime is None:
        return 0
    n = 0
    for p in paths:
        if not p or not os.path.isfile(p):
            continue
        try:
            if os.path.getmtime(p) >= script_mtime:
                n += 1
        except OSError:
            pass
    return n


def _typography_report(chapter: str, part: str, lang: str,
                       whole_chapter: bool = False) -> str | None:
    """Отчёт check_typography с fallback: область части -> главы -> глобальный.

    Имя файла: check_typography_<lang>_ch<ключ цели>.md (TOOLS/check_typography.py);
    ключ цели части - '<глава>_<часть>', главы - '<глава>'. Если запуск был
    на всю главу, его отчёт покрывает и эту часть.
    whole_chapter - отчёт должен покрывывать ВСЮ главу: промежуточный
    fallback на отчёт одной части не подходит (он покрывает только её).
    """
    if whole_chapter:
        candidates = [
            os.path.join(ROOT, "WORKFLOW", "reports", f"check_typography_{lang}_ch{chapter}.md"),
            os.path.join(ROOT, "WORKFLOW", "reports", f"check_typography_{lang}.md"),
        ]
    else:
        candidates = [
            os.path.join(ROOT, "WORKFLOW", "reports",
                         f"check_typography_{lang}_ch{chapter}_{part}.md"),
            os.path.join(ROOT, "WORKFLOW", "reports", f"check_typography_{lang}_ch{chapter}.md"),
            os.path.join(ROOT, "WORKFLOW", "reports", f"check_typography_{lang}.md"),
        ]
    return next((p for p in candidates if os.path.isfile(p)), None)


def _voice_names(ch: Chapter) -> list[str]:
    """Имена голосовых дорожек из скрипта части (voice "имя"; без .ogg)."""
    if not ch.script_exists:
        return []
    try:
        with open(ch.script_path, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()
    except OSError:
        return []
    pat = re.compile(r'^\s*voice\s+"([^"]+)"')
    names: list[str] = []
    for raw in lines:
        m = pat.match(raw)
        if m:
            name = m.group(1)
            if name.endswith(".ogg"):
                name = name[:-4]
            names.append(name)
    return names


def _voice_manifest_names() -> set[str]:
    """Имена из WORKFLOW/references/voice_id_map.csv (первый столбец; '#' пропускается)."""
    path = os.path.join(ROOT, "WORKFLOW", "references", "voice_id_map.csv")
    names: set[str] = set()
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                first = line.split(",")[0].strip()
                if first and first != "voice_name":
                    names.add(first)
    except OSError:
        pass
    return names


def _tl_coverage_paths(paths: list[str]) -> tuple[int, int, int] | None:
    """(уникальных строк, есть в tl/japanese, есть в tl/russian) для файлов.

    Та же механика, что в TOOLS/check_project.py (E4/E5): говорящие собираются
    по ``define <имя> = Character(``, строки - collect_strings, ключи - parse_tl.
    Строки складываются в множество: один и тот же текст в разных частях
    учитывается один раз. Скриптов нет - (0, 0, 0).
    None - если check_project недоступен (не должен случаться: он в TOOLS/).
    """
    try:
        import check_project as cp
    except Exception:
        return None
    speakers: set[str] = set()
    for path in cp.walk_rpy(cp.GAME):
        if cp.excluded(path):
            continue
        for line in cp.read_lines(path):
            m = cp.SPEAKER_DEF_RE.match(line)
            if m:
                speakers.add(m.group(1))
    texts: set[str] = set()
    for path in paths:
        if not os.path.isfile(path):
            continue
        found, _unknown, _bad = cp.collect_strings(path, speakers)
        texts.update(t for t, _kind, _line in found)
    ja_keys = cp.parse_tl(os.path.join(cp.TL_DIR, "japanese"))[0]
    ru_keys = cp.parse_tl(os.path.join(cp.TL_DIR, "russian"))[0]
    ja = sum(1 for t in texts if t in ja_keys)
    ru = sum(1 for t in texts if t in ru_keys)
    return (len(texts), ja, ru)


def _tl_coverage(ch: Chapter) -> tuple[int, int, int] | None:
    """Покрытие tl одной части (см. _tl_coverage_paths)."""
    return _tl_coverage_paths([ch.script_path])


def _run_date_str(run_id: str) -> str:
    """Дата из run_id вида YYYYMMDD-HHMMSS-xxxx -> dd.mm.yyyy (иначе '?')."""
    m = re.match(r"^(\d{4})(\d{2})(\d{2})-", run_id)
    if not m:
        return "?"
    return f"{m.group(3)}.{m.group(2)}.{m.group(1)}"


def phase_checklist(ch: Chapter) -> list[PhaseItem]:
    """13 фаз работы с evidence из файлов проекта.

    Единица зависит от охвата ch.scope: у «часть» - состояние одной части,
    у «вся глава» - агрегат по всем частям главы (см.
    _phase_checklist_part и _phase_checklist_chapter).

    Ничего не пишет и не изменяет: читает скрипты, оба tl, отчёты
    сканеров (WORKFLOW/reports/check_*.md), отчёты частей и evidence SMA. Честно
    показывает незакрытую фазу там, где записи в отчёте нет: чек-лист
    отражает задокументированное состояние, а не предположения.
    """
    if ch.is_chapter_scope:
        return _phase_checklist_chapter(ch)
    return _phase_checklist_part(ch)


def _prefilter_item(ch: Chapter, script_mtime: float | None) -> PhaseItem:
    """Фаза 5: 6 отчётов сканеров (для главового охвата typography - главный)."""
    whole = ch.is_chapter_scope
    prefilters: list[tuple[str, str | None]] = [
        ("check_renpy_syntax.md",
         os.path.join(ROOT, "WORKFLOW", "reports", "check_renpy_syntax.md")),
        ("typography ru",
         _typography_report(ch.chapter, ch.part, "ru", whole)),
        ("typography en",
         _typography_report(ch.chapter, ch.part, "en", whole)),
        ("check_placeholders.md",
         os.path.join(ROOT, "WORKFLOW", "reports", "check_placeholders.md")),
        ("check_assets.md",
         os.path.join(ROOT, "WORKFLOW", "reports", "check_assets.md")),
        ("check_voice_transcriptions.md",
         os.path.join(ROOT, "WORKFLOW", "reports", "check_voice_transcriptions.md")),
    ]
    paths = [p for _label, p in prefilters]
    present = [p for p in paths if p and os.path.isfile(p)]
    fresh_n = _fresh_count(paths, script_mtime)
    missing = [label for label, p in prefilters if not (p and os.path.isfile(p))]
    detail = f"отчётов: {len(present)}/6, свежих: {fresh_n}"
    if missing:
        detail += f" (нет: {', '.join(missing)})"
    return PhaseItem(5, "Предфильтры (сканеры)",
                     len(present) == 6 and fresh_n == 6, detail)


def _phase_checklist_part(ch: Chapter) -> list[PhaseItem]:
    """13 фаз одной части (исходная единица работы проекта)."""
    items: list[PhaseItem] = []
    script_mtime: float | None = None
    if ch.script_exists:
        try:
            script_mtime = os.path.getmtime(ch.script_path)
        except OSError:
            script_mtime = None

    # --- 1. Порт части
    inv = part_inventory(ch)
    if not inv["exists"]:
        items.append(PhaseItem(1, "Порт части", False,
                               f"файл не создан: {ch.script_rel}"))
    else:
        items.append(PhaseItem(
            1, "Порт части", inv["lines"] > 0,
            f"строк: {inv['lines']} (непустых {inv['nonempty']}), "
            f"голосов: {inv['voice']}, menu: {inv['menu']}, "
            f"jump: {inv['jump']}"))

    # --- 2. Голоса: строки voice -> .ogg в RENPY_GAME/game/audio/voices -> манифест
    names = _voice_names(ch)
    n = len(names)
    if not ch.script_exists:
        items.append(PhaseItem(2, "Голоса", False, "скрипт не создан"))
    elif n == 0:
        items.append(PhaseItem(2, "Голоса", False, "строк voice в скрипте нет"))
    else:
        voices_dir = os.path.join(ROOT, "RENPY_GAME", "game", "audio", "voices")
        have_ogg = sum(1 for v in names
                       if os.path.isfile(os.path.join(voices_dir, v + ".ogg")))
        manifest = _voice_manifest_names()
        have_map = sum(1 for v in names if v in manifest)
        # Главы 0/1/extra озвучены раньше манифеста: там .ogg достаточен
        # (WORKFLOW/references/voice_id_map.csv, шапка файла).
        if ch.chapter in ("0", "1", "extra"):
            detail = (f"строк: {n}, ogg: {have_ogg}/{n}, "
                      f"манифест: не требуется (гл. 0/1/extra)")
            ok = have_ogg == n
        else:
            detail = (f"строк: {n}, ogg: {have_ogg}/{n}, "
                      f"манифест: {have_map}/{n}")
            ok = have_ogg == n and have_map == n
        items.append(PhaseItem(2, "Голоса", ok, detail))

    # --- 3. Перевод JA/RU: покрытие строк скрипта обеими tl-папками
    if not ch.script_exists:
        items.append(PhaseItem(3, "Перевод JA/RU", False, "скрипт не создан"))
    else:
        cov = _tl_coverage(ch)
        if cov is None:
            items.append(PhaseItem(3, "Перевод JA/RU", False,
                                   "покрытие не посчитано: check_project недоступен"))
        else:
            total, ja, ru = cov
            ok = total > 0 and ja == total and ru == total
            detail = (f"строк: {total}, JA: {ja}/{total}, RU: {ru}/{total}"
                      if total else "переводимых строк в скрипте нет")
            items.append(PhaseItem(3, "Перевод JA/RU", ok, detail))

    # --- 4. Отчёт части
    if not ch.report_exists:
        items.append(PhaseItem(4, "Отчёт части", False,
                               f"не написан: {ch.report_rel}"))
    else:
        fresh = (_report_is_fresh(ch.report_path, script_mtime)
                 if script_mtime is not None else False)
        note = "" if ch.report_unit == ch.part else \
            f" (общий для {ch.report_unit}*)"
        detail = f"{ch.report_rel} от {_report_date_str(ch.report_path)}{note}"
        if not fresh:
            detail += "; не свежий относительно скрипта"
        items.append(PhaseItem(4, "Отчёт части", fresh, detail))

    # --- 5. Предфильтры: 6 отчётов сканеров
    items.append(_prefilter_item(ch, script_mtime))

    # --- 6. Pre-check SMA (детерминированное evidence)
    pre = sma_existing_precheck(ch)
    if pre:
        pre_paths = [os.path.join(ch.sma_dir(SMA_PRECHECK_KIND),
                                  f"{r}.{SMA_EXT}") for r in pre]
        items.append(PhaseItem(
            6, "Pre-check SMA", True,
            f"файлов: {len(pre)}, свежих: {_fresh_count(pre_paths, script_mtime)}"))
    else:
        items.append(PhaseItem(6, "Pre-check SMA", False, "нет запусков"))

    # --- 7. Независимые аудиторы A и C (SMA evidence)
    a_runs = sma_existing_runs(ch, "a")
    c_runs = sma_existing_runs(ch, "c")
    audit_runs = {kind: runs for kind, runs in
                  [("a", a_runs), ("c", c_runs)] if runs}
    if audit_runs:
        summary = "; ".join(
            f"A: {len(r)} ({_run_date_str(max(r))})" if kind == "a"
            else f"C: {len(r)} ({_run_date_str(max(r))})"
            for kind, r in audit_runs.items())
        items.append(PhaseItem(7, "Независимые аудиторы A+B+C", True, summary))
    else:
        items.append(PhaseItem(7, "Независимые аудиторы A+B+C", False,
                               "нет запусков ни A, ни C"))

    # --- 8. Analyzer: Фаза 1 (blind)
    p1 = sma_existing_phase1_runs(ch)
    items.append(PhaseItem(8, "Analyzer: Фаза 1 (blind)", bool(p1),
                           f"файлов: {len(p1)}" if p1 else "нет запусков"))

    # --- 9. Analyzer: Фаза 2 (evidence)
    a2 = sma_existing_runs(ch, "analysis")
    items.append(PhaseItem(9, "Analyzer: Фаза 2 (evidence)", bool(a2),
                           f"файлов: {len(a2)}" if a2 else "нет запусков"))

    # --- 10...12. Ручные аудиты: следы скиллов в отчёте части
    report_text = _report_text(ch.report_path) if ch.report_exists else ""
    for n_item, title, pattern in (
            (10, "Грамматический контроль",
             r"russian-grammar-control|Грамматическ"),
            (11, "Стилевой аудит", r"russian-style-audit|стилев"),
            (12, "Humanizer", r"russian-humanizer")):
        if not ch.report_exists:
            items.append(PhaseItem(n_item, title, False, "отчёт не написан"))
        elif re.search(pattern, report_text, re.I):
            items.append(PhaseItem(
                n_item, title, True,
                f"секция в отчёте есть (отчёт {_report_date_str(ch.report_path)})"))
        else:
            items.append(PhaseItem(n_item, title, False, "секции в отчёте нет"))

    # --- 13. Гейт: раздел чек-листа в отчёте части + автопроверка без ERROR
    if not ch.report_exists:
        items.append(PhaseItem(13, "Гейт (чек-лист + автопроверка)", False,
                               "отчёт не написан"))
    else:
        has_gate = bool(GATE_SECTION_RE.search(report_text))
        cp_path = os.path.join(ROOT, "WORKFLOW", "reports", "check_project.md")
        err_m = re.search(r"## ERROR \((\d+)\)", _report_text(cp_path))
        errors_n = int(err_m.group(1)) if err_m else -1
        cp_fresh = (os.path.isfile(cp_path) and script_mtime is not None
                    and os.path.getmtime(cp_path) >= script_mtime)
        err_text = str(errors_n) if errors_n >= 0 else "отчёт не найден"
        items.append(PhaseItem(
            13, "Гейт (чек-лист + автопроверка)",
            has_gate and errors_n == 0 and cp_fresh,
            f"чек-лист в отчёте: {'есть' if has_gate else 'нет'}; "
            f"ошибок автопроверки: {err_text}; "
            f"{'свежая' if cp_fresh else 'автопроверка устарела/нет'}"))

    return items


def _phase_checklist_chapter(ch: Chapter) -> list[PhaseItem]:
    """13 фаз в охвате «вся глава»: агрегат по всем частям главы.

    Правила агрегации:
    * 1-4, 10-13 - фаза закрыта, когда закрыта у КАЖДОЙ части (и у каждой
      её единицы отчёта);
    * 5 - те же глобальные/главовые отчёты сканеров, но typography берётся
      только главового ключа: отчёт одной части главу не покрывает;
    * 6-9 - закрыто, если есть главовый запуск ИЛИ запуск у каждой части:
      главовый каталог WORKFLOW/reports/sma/ch<N>/chapter/ и каталоги частей
      равноправны.
    """
    items: list[PhaseItem] = []
    parts = ch.scope_parts
    n = len(parts)

    script_mtime: float | None = None
    unit_mtime: dict[str, float] = {}
    for p in parts:
        if not p.script_exists:
            continue
        try:
            m = os.path.getmtime(p.script_path)
        except OSError:
            continue
        script_mtime = m if script_mtime is None else max(script_mtime, m)
        cur = unit_mtime.get(p.report_unit)
        unit_mtime[p.report_unit] = m if cur is None else max(cur, m)

    # --- 1. Порт главы
    invs = [part_inventory(p) for p in parts]
    missing = [p.script_file_name
               for p, iv in zip(parts, invs) if not iv["exists"]]
    if len(missing) == n:
        items.append(PhaseItem(1, "Порт главы", False,
                               "файлов частей ещё нет"))
    elif missing:
        items.append(PhaseItem(1, "Порт главы", False,
                               f"частей: {n}, без файла: {len(missing)}, "
                               f"первый: {missing[0]}"))
    else:
        items.append(PhaseItem(
            1, "Порт главы", any(iv["lines"] for iv in invs),
            f"частей: {n}, строк: {sum(iv['lines'] for iv in invs)}, "
            f"голосов: {sum(iv['voice'] for iv in invs)}, "
            f"menu: {sum(iv['menu'] for iv in invs)}, "
            f"jump: {sum(iv['jump'] for iv in invs)}"))

    # --- 2. Голоса всех частей
    names: list[str] = []
    for p in parts:
        names.extend(_voice_names(p))
    n_v = len(names)
    if n_v == 0:
        items.append(PhaseItem(2, "Голоса", False, "строк voice в скриптах нет"))
    else:
        voices_dir = os.path.join(ROOT, "RENPY_GAME", "game", "audio", "voices")
        have_ogg = sum(1 for v in names
                       if os.path.isfile(os.path.join(voices_dir, v + ".ogg")))
        manifest = _voice_manifest_names()
        have_map = sum(1 for v in names if v in manifest)
        if ch.chapter in ("0", "1", "extra"):
            detail = (f"строк: {n_v}, ogg: {have_ogg}/{n_v}, "
                      f"манифест: не требуется (гл. 0/1/extra)")
            ok = have_ogg == n_v
        else:
            detail = (f"строк: {n_v}, ogg: {have_ogg}/{n_v}, "
                      f"манифест: {have_map}/{n_v}")
            ok = have_ogg == n_v and have_map == n_v
        items.append(PhaseItem(2, "Голоса", ok, detail))

    # --- 3. Перевод JA/RU: покрытие строк всех скриптов обеими tl-папками
    cov = _tl_coverage_paths([p.script_path for p in parts])
    if cov is None:
        items.append(PhaseItem(3, "Перевод JA/RU", False,
                               "покрытие не посчитано: check_project недоступен"))
    else:
        total, ja, ru = cov
        ok = total > 0 and ja == total and ru == total
        detail = (f"строк: {total}, JA: {ja}/{total}, RU: {ru}/{total}"
                  if total else "переводимых строк в скриптах нет")
        items.append(PhaseItem(3, "Перевод JA/RU", ok, detail))

    # --- 4. Отчёты всех единиц охвата
    units = ch.scope_units
    report_paths = ch.scope_report_paths
    reports = list(zip(units, report_paths))
    present_n = sum(1 for _u, rp in reports if os.path.isfile(rp))
    fresh_units = [u for u, rp in reports
                   if os.path.isfile(rp) and u in unit_mtime
                   and _report_is_fresh(rp, unit_mtime[u])]
    absent = [u for u, rp in reports if not os.path.isfile(rp)]
    detail = f"отчётов: {present_n}/{len(units)}, свежих: {len(fresh_units)}"
    if absent:
        detail += f" (нет: {', '.join(absent)})"
    items.append(PhaseItem(4, "Отчёты частей",
                           bool(units) and not absent
                           and len(fresh_units) == len(units), detail))

    # --- 5. Предфильтры: 6 отчётов сканеров
    items.append(_prefilter_item(ch, script_mtime))

    # --- 6...9. Evidence SMA: главовый каталог ИЛИ каждая часть
    def _sma_item(n_item: int, title: str, reader, with_date: bool) -> PhaseItem:
        chapter_runs = reader(ch)
        covered = sum(1 for p in parts if reader(p))
        done = bool(chapter_runs) or (bool(parts) and covered == len(parts))
        detail = (f"главовых: {len(chapter_runs)}, "
                  f"частей с запуском: {covered}/{n}")
        if with_date and chapter_runs:
            detail += f", последний {_run_date_str(max(chapter_runs))}"
        return PhaseItem(n_item, title, done, detail)

    items.append(_sma_item(6, "Pre-check SMA",
                           sma_existing_precheck, False))
    items.append(_sma_item(7, "Аудит C (прагматика)",
                           lambda u: sma_existing_runs(u, "c"), True))
    items.append(_sma_item(8, "Analyzer: Фаза 1 (blind)",
                           sma_existing_phase1_runs, False))
    items.append(_sma_item(9, "Analyzer: Фаза 2 (evidence)",
                           lambda u: sma_existing_runs(u, "analysis"), False))

    # --- 10...12. Ручные аудиты: следы скиллов в отчётах всех частей
    report_text = {rp: _report_text(rp) for _u, rp in reports
                   if os.path.isfile(rp)}
    for n_item, title, pattern in (
            (10, "Грамматический контроль",
             r"russian-grammar-control|Грамматическ"),
            (11, "Стилевой аудит", r"russian-style-audit|стилев"),
            (12, "Humanizer", r"russian-humanizer")):
        hits = sum(1 for _u, rp in reports
                   if rp in report_text
                   and re.search(pattern, report_text[rp], re.I))
        items.append(PhaseItem(
            n_item, title, bool(units) and hits == len(units),
            f"секций в отчётах: {hits}/{len(units)}"))

    # --- 13. Гейт: раздел чек-листа в каждом отчёте + автопроверка без ERROR
    gate_hits = sum(1 for _u, rp in reports
                    if rp in report_text and GATE_SECTION_RE.search(report_text[rp]))
    cp_path = os.path.join(ROOT, "WORKFLOW", "reports", "check_project.md")
    err_m = re.search(r"## ERROR \((\d+)\)", _report_text(cp_path))
    errors_n = int(err_m.group(1)) if err_m else -1
    cp_fresh = (os.path.isfile(cp_path) and script_mtime is not None
                and os.path.getmtime(cp_path) >= script_mtime)
    err_text = str(errors_n) if errors_n >= 0 else "отчёт не найден"
    items.append(PhaseItem(
        13, "Гейт (чек-лист + автопроверка)",
        bool(units) and gate_hits == len(units)
        and errors_n == 0 and cp_fresh,
        f"чек-лист: {gate_hits}/{len(units)} отчётов; "
        f"ошибок автопроверки: {err_text}; "
        f"{'свежая' if cp_fresh else 'автопроверка устарела/нет'}"))

    return items


# Промпт -> номер фазы чек-листа, которую он обслуживает (для меню РЕЖИМЫ).
# Промпты без фазы (continue, resolve-decisions, encoding-check) метки не имеют.
PROMPT_PHASE_MAP: dict[str, int] = {
    "first-launch": 1,
    "port-part": 1,
    "voice-work": 2,
    "translate-edit": 3,
    "semantic-audit-a": 7,
    "semantic-audit-b": 7,
    "pragmatic-c": 7,
    "analyzer-phase1": 8,
    "analyzer-phase2": 9,
    "grammar-audit": 10,
    "style-audit": 11,
    "humanizer": 12,
    "full-audit": 13,
}


def phase_marks_for_prompts(ch: Chapter) -> dict[str, str]:
    """Компактные метки для меню РЕЖИМЫ: id промпта -> '[x]' / '[ ]'.

    Вычисляется один раз при входе в меню (не на каждую перерисовку):
    чек-лист читает tl и отчёты (~0.2 с), а перерисовка меню бывает часто.
    """
    try:
        done_by_n = {it.n: it.done for it in phase_checklist(ch)}
    except Exception:
        return {}
    marks: dict[str, str] = {}
    for prompt_id, phase_n in PROMPT_PHASE_MAP.items():
        if phase_n in done_by_n:
            marks[prompt_id] = "x" if done_by_n[phase_n] else " "
    return marks


def print_phase_checklist(ch: Chapter) -> None:
    """Экран чек-листа: 13 фаз с [x]/[ ], current phase помечена '->'."""
    items = phase_checklist(ch)
    next_item = next((it for it in items if not it.done), None)
    scope_word = "ВСЯ ГЛАВА" if ch.is_chapter_scope else "ЧАСТЬ"
    say()
    separator("=")
    say(f"  ЧЕК-ЛИСТ ФАЗ - {scope_word}")
    separator("=")
    say()
    say(f"  Текущий охват: {ch.describe()}")
    if ch.is_chapter_scope:
        say(f"    скриптов: {len(ch.scope_parts)}, "
            f"единиц отчётов: {len(ch.scope_units)}")
        say(f"    каталог SMA: {ch.sma_rel}/")
    else:
        say(f"    скрипт: {ch.script_rel}")
        say(f"    отчёт:  {ch.report_rel}")
    say()
    if next_item is None:
        say("  Текущая фаза: все 13 фаз закрыты")
    else:
        say(f"  Текущая фаза: {next_item.n}. {next_item.title}")
    say()
    say("  ФАЗЫ")
    for it in items:
        marker = "->" if (next_item is not None and it.n == next_item.n) else "  "
        say(f"  {marker} {it.n:>2}. {it.title}")
        print_wrapped(f"[{'x' if it.done else ' '}] {it.detail}",
                      indent=" " * 11)
    say()
    closed = sum(1 for it in items if it.done)
    say(f"  Готово: {closed} из {len(items)}.")
    if next_item is not None:
        say(f"  Следующая: {next_item.n}. {next_item.title}")
    say()
    if ch.is_chapter_scope:
        say("  Охват «вся глава»: фазы 1-4 и 10-13 закрыты, когда закрыты у")
        say("  каждой части; фазы 6-9 - при главовом запуске либо при запуске")
        say("  у каждой части.")
        say()
    say("  Примечание: аудиты A/B/C входят в чек-лист (фаза 7);")
    say("  запускаются через python WORKFLOW/agent_workflow.py --prompt semantic-audit-a/b /")
    say("  pragmatic-c. evidence ложится в WORKFLOW/reports/sma/ch<N>/<part>/{a,b,c}/.")
    say()
    separator("=")
    say()


def port_steps(ch: Chapter) -> list[str]:
    """Готовый порядок шагов порта части с путями (режим --apply чек-листа).

    Для узкоконтекстной модели: субагенту не нужно выбирать, что делать —
    он следует по этому списку, пишет файл проекта на каждом шаге и
    прогоняет chapter_pipeline после записи.
    """
    steps: list[str] = []
    hp = handoff_path_for(ch)
    if hp:
        steps.append(f"ШАГ 1 — Границы: прочитай handoff {hp} (сразу целиком, один раз)")
        steps.append(f"      и НЕ перечитывай {ch.source_chapter_glob} повторно.")
    else:
        steps.append(f"ШАГ 1 — Границы: открой {ch.source_chapter_glob}")
        steps.append(f"      и {ch.source_events_glob}; границы — только из источника.")
    m = re.match(r"(\d+)", ch.part)
    next_label = f"ch{ch.chapter}_{int(m.group(1))+1}" if m else "<следующая часть>"
    steps.append(f"ШАГ 2 — script {ch.script_rel}: портируй события → вызовы, voice по id,")
    steps.append(f"      реплика EN из JA, menu/choice, jump (конец → {next_label}).")
    steps.append(f"ШАГ 3 — tl: old/new в оба бакета (tl/japanese/<bucket>, tl/russian/<bucket>)")
    steps.append(f"      параллельно с каждой EN-строкой.")
    steps.append(f"ШАГ 4 — записи: перед каждой записью self-review; манифест voice_id_map.csv")
    steps.append(f"      + строки {ch.part_id}; audio_converter convert --apply --jobs 4;")
    steps.append(f"      audio_converter check.")
    steps.append(f"ШАГ 5 — проверка: python TOOLS/chapter_pipeline.py --chapter {ch.script_rel} --run")
    steps.append(f"      (rc=1 -> правь ошибки своей части, повтори до rc=0).")
    steps.append(f"ШАГ 6 — отчёт: {ch.report_rel} по шаблону AGENTS.md §8;")
    steps.append(f"      журнал log.md (только отклонения, PROVISIONAL/???);")
    steps.append(f"      запись в translation_plan.md (часть → ✅).")
    return steps


def handoff_path_for(ch: Chapter) -> str | None:
    """Путь к handoff-файлу прошлой сессии (если есть), иначе None."""
    base = f"{ch.part_id}_handoff.md"
    candidates = [os.path.join(ROOT, ".tmp", base)]
    if ch.chapter.isdigit():
        candidates.append(os.path.join(ROOT, ".tmp", f"ch{ch.chapter}_{ch.part}_handoff.md"))
    for c in candidates:
        if os.path.isfile(c):
            return c
    return None


def handoff_files_for_chapter(chapter: str) -> list[str]:
    """Все handoff-файлы главы в .tmp/ (для действия chapter-state)."""
    tmp = os.path.join(ROOT, ".tmp")
    if not os.path.isdir(tmp):
        return []
    try:
        names = os.listdir(tmp)
    except OSError:
        return []
    pat = re.compile(rf"^ch{re.escape(chapter)}_[0-9A-Za-z]+_handoff\.md$")
    return sorted(os.path.join(tmp, n) for n in names if pat.match(n))


def action_phase_checklist(ch: Chapter) -> int:
    """Действие: показать чек-лист фаз текущей части.

    При CLI_APPLY — также распечатать готовый порядок шагов порта
    (узкоконтекстная модель: не выбирает, а следует).
    """
    print_phase_checklist(ch)
    if CLI_APPLY:
        say()
        say("  ПОРЯДОК ШАГОВ ПОРТА (режим --apply, узкоконтекстная модель):")
        for s in port_steps(ch):
            say("  " + s)
        say()
        hp = handoff_path_for(ch)
        if hp:
            say(f"  HANDOFF найден: {hp}")
        else:
            say("  HANDOFF не найден — возьми границы из источника "
                f"{ch.source_chapter_glob} / {ch.source_events_glob}.")
        say()
    return 0


ACTIONS: list[ActionInfo] = [
    ActionInfo(
        "phase-checklist",
        "Чек-лист фаз части/главы",
        "13 фаз работы с отметками [x]/[ ] и evidence из файлов проекта; "
        "первую незакрытую фазу помечает '->'; в охвате «вся глава» "
        "фазы агрегированы по всем частям; --apply добавляет готовый "
        "порядок шагов порта для узкоконтекстной модели",
        action_phase_checklist,
    ),
    ActionInfo(
        "check-project",
        "Автопроверка проекта",
        "Прогнать python TOOLS/check_project.py и показать результат",
        action_check_project,
    ),
    ActionInfo(
        "chapter-state",
        "Состояние главы и частей",
        "Какие script-файлы есть, счётчики строк/голосов, отчёты",
        action_chapter_state,
    ),
    ActionInfo(
        "source-stats",
        "Сводка по источнику главы",
        "Глобы источника и числовые поля chapter_stats.json",
        action_source_stats,
    ),
    ActionInfo(
        "image-id-map",
        "Обновить справочник image id",
        "python TOOLS/build_image_id_map.py (если скрипт добавлен)",
        action_image_id_map,
    ),
    ActionInfo(
        "bg-placeholders",
        "Замена заглушек id(K)",
        "python TOOLS/replace_bg_placeholders.py - dry-run, --apply для записи",
        action_bg_placeholders,
    ),
    ActionInfo(
        "voice-check",
        "Сверка голосов",
        "python TOOLS/media/audio_converter.py check -> WORKFLOW/reports/voice_check.md",
        action_voice_check,
    ),
    ActionInfo(
        "voice-convert",
        "Конвертация голосов (финальный этап)",
        "python TOOLS/media/audio_converter.py convert - dry-run, --apply для записи",
        action_voice_convert,
    ),
]

# Режим применения для замены заглушек: False = dry-run (по умолчанию),
# True = --apply (задаётся только через CLI, в интерактиве - dry-run).
CLI_APPLY = False


# ============================================================================
# ГЕНЕРАЦИЯ ПРОМПТА, ФАЙЛ, БУФЕР ОБМЕНА
# ============================================================================
def generate_prompt(info: PromptInfo, ch: Chapter) -> str:
    """Сгенерировать текст промпта; пустая строка - режим без генератора."""
    if info.generator is None:
        return ""
    text = info.generator(ch)
    return text.strip() if isinstance(text, str) else ""


def save_prompt_to_file(text: str, path: str | None = None) -> str:
    """Сохранить промпт в файл (UTF-8) и вернуть путь.

    По умолчанию - agent_prompt.md в корне проекта (в .gitignore,
    перезаписывается при каждой генерации). Свой путь (path) используется
    оркестратором задач (TOOLS/task_board.py, скилл task-orchestrator):
    у каждого субагента свой файл промпта, параллельные запуски не затирают
    друг друга. Родительские каталоги создаются автоматически.
    В консоль текст промпта НЕ выводится - только путь.
    """
    target = path or PROMPT_FILE
    if not os.path.isabs(target):
        target = os.path.join(ROOT, target.replace("\\", "/"))
    parent = os.path.dirname(target)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
        if not text.endswith("\n"):
            fh.write("\n")
    return target


def copy_to_clipboard(text: str) -> bool:
    """Скопировать текст в системный буфер обмена (PowerShell + base64).

    base64 передаётся в stdin: командная строка остаётся короткой (нет лимита
    длины), а консоль cp1251 текст не искажает - искажения могли бы попасть
    и в буфер.
    """
    data = base64.b64encode(text.encode("utf-8")).decode("ascii")
    command = (
        "Set-Clipboard -Value "
        "([System.Text.Encoding]::UTF8.GetString("
        "[Convert]::FromBase64String([Console]::In.ReadToEnd())))"
    )
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
            input=data + "\n",
            capture_output=True,
            text=True,
            encoding="ascii",
            errors="replace",
        )
    except OSError:
        return False
    if result.returncode != 0:
        err = (result.stderr or "").strip()
        if err:
            say(f"  Буфер обмена: {err.splitlines()[-1]}")
        return False
    return True


def ask_confirmation(question: str) -> bool:
    """Да/нет одним числом (консоль здесь cp1251: только ASCII-цифры)."""
    return ask_int(question, 0, 1) == 1


# ============================================================================
# ИНТЕРАКТИВНЫЕ ЭКРАНЫ
# ============================================================================
def print_banner() -> None:
    say()
    say("=" * TERMINAL_WIDTH)
    say("  <PROJECT> - оркестратор порта PS2-новеллы в Ren'Py (промпты и действия)")
    say("  Профиль проекта: WORKFLOW/reports/project_profile.md")
    say("  Единица работы: часть главы RENPY_GAME/game/chapters/<N>/script-ch<N>_<M>.rpy")
    say("  Охват проверочных режимов: часть (по умолчанию) либо вся глава")
    say("=" * TERMINAL_WIDTH)


def show_prompt_info(info: PromptInfo, ch: Chapter) -> None:
    """Показать карточку режима: id, описание, что делает (без текста промпта)."""
    say()
    say("=" * TERMINAL_WIDTH)
    say(f"  {info.title}   [id: {info.id}]")
    say("=" * TERMINAL_WIDTH)
    print_wrapped(info.description, indent="  ")
    say()
    say("  Что делает:")
    print_wrapped(textwrap.dedent(info.guide), indent="    ")
    say()
    say(f"  Охват: {ch.describe()}")
    if ch.is_chapter_scope:
        say(f"    скриптов: {len(ch.scope_parts)}, "
            f"единиц отчётов: {len(ch.scope_units)}")
        say(f"    каталог SMA: {ch.sma_rel}/")
        if prompt_supports_chapter_scope(info):
            say("    режим выполняется на всей главе одним прогоном")
        else:
            say("    режим работает с ОДНОЙ частью - сначала переключите охват")
    else:
        say(f"    отчёт: {ch.report_rel}")
    say()
    say("=" * TERMINAL_WIDTH)


def prompts_menu(ch: Chapter) -> None:
    """Подменю режимов (промптов) с генерацией по подтверждению.

    Слева от названия - метка фазы чек-листа, которую промпт обслуживает
    ([x] - фаза закрыта, [ ] - нет; пусто - у промпта своей фазы нет).
    В охвате «вся глава» режимы, не умеющие проверять главу целиком,
    помечены (*) и к генерации не допускаются.
    Метки считаются один раз при входе в меню, а не на каждую перерисовку.
    """
    marks = phase_marks_for_prompts(ch)
    scope_head = (f"  РЕЖИМЫ (PROMPTS)   охват: {ch.scope_label}"
                  if ch.is_chapter_scope else "  РЕЖИМЫ (PROMPTS)")
    while True:
        say()
        say(scope_head)
        separator()
        for index, info in enumerate(PROMPTS, 1):
            if ch.is_chapter_scope and not prompt_supports_chapter_scope(info):
                cell = "(*)"
            else:
                mark = marks.get(info.id)
                cell = f"[{mark}]" if mark is not None else "   "
            say(f"    {index:>2}. {cell} {info.title}   [{info.id}]")
        say("     0. Назад в главное меню")
        say()
        say("  Метка [x]/[ ] - состояние фазы чек-листа (п.5 главного меню).")
        if ch.is_chapter_scope:
            say("  (*) - режим работает с одной частью; охват «вся глава»")
            say("        поддерживают только проверочные режимы.")
        say()
        choice = ask_int("  Ваш выбор: ", 0, len(PROMPTS))
        if choice == 0:
            return
        info = PROMPTS[choice - 1]
        show_prompt_info(info, ch)
        if ch.is_chapter_scope and not prompt_supports_chapter_scope(info):
            say(f"  Режим [{info.id}] нельзя прогнать на всю главу: его "
                f"единица - одна часть.")
            say("  Переключите охват (п.6 главного меню) либо выберите")
            say("  проверочный режим.")
            if not ask_confirmation("  Вернуться в меню режимов? (1 - да): "):
                return
            continue
        if not ask_confirmation(
                f"  Сгенерировать промпт для {ch.scope_label}? (1 - да, "
                f"0 - отмена): "):
            say("  Отменено.")
            continue
        text = generate_prompt(info, ch)
        if not text:
            say("  У режима нет генератора - промпт не создан.")
            continue
        path = save_prompt_to_file(text)
        say()
        say(f"  Готово: {len(text)} символов.")
        say(f"  Промпт сохранён: {path}")
        say("  Текст в консоль не выводится (кодировка консоли cp1251).")
        say("  Его можно открыть в редакторе или скопировать в буфер.")
        if ask_confirmation("  Скопировать в буфер обмена? (1 - да, 0 - нет): "):
            if copy_to_clipboard(text):
                say("  Скопировано в буфер обмена.")
            else:
                say("  Не удалось скопировать (буфер недоступен).")
        say()
        if not ask_confirmation("  Сгенерировать ещё один промпт? (1 - да, 0 - нет): "):
            return


def actions_menu(ch: Chapter) -> None:
    """Подменю детерминированных действий (промпт не создаётся)."""
    while True:
        say()
        say("  ДЕЙСТВИЯ (ACTIONS) - без генерации промпта")
        separator()
        for index, info in enumerate(ACTIONS, 1):
            say(f"    {index:>2}. {info.name}   [{info.id}]")
        say("     0. Назад в главное меню")
        say()
        choice = ask_int("  Ваш выбор: ", 0, len(ACTIONS))
        if choice == 0:
            return
        info = ACTIONS[choice - 1]
        say()
        say("=" * TERMINAL_WIDTH)
        say(f"  {info.name}   [id: {info.id}]")
        say("=" * TERMINAL_WIDTH)
        print_wrapped(info.description, indent="  ")
        say()
        say(f"  Охват: {ch.describe()}")
        say()
        if not ask_confirmation("  Выполнить? (1 - да, 0 - отмена): "):
            say("  Отменено.")
            continue
        code = info.execute(ch)
        say(f"  Действие завершено: {info.id} (код {code}).")
        if not ask_confirmation("  Выполнить ещё одно действие? (1 - да, 0 - нет): "):
            return


def navigation_menu(ch: Chapter) -> Chapter:
    """Навигация по частям; возвращает (возможно, новую) текущую часть.

    В охвате «вся глава» переход на соседнюю часть переключает охват на
    «часть» (иначе выбор был бы неотличим от пребывания в главе), а переход
    на соседнюю главу сохраняет текущий охват.
    """
    while True:
        prev_part = navigate_prev_part(ch)
        next_part = navigate_next_part(ch)
        next_chapter = navigate_next_chapter(ch)
        say()
        say(f"  Текущий охват: {ch.describe()}")
        say()
        say("  НАВИГАЦИЯ")
        say(f"    1. Следующая часть: {next_part.part_id}")
        if prev_part is None:
            say("    2. Предыдущая часть: недоступно (это первая часть)")
        else:
            say(f"    2. Предыдущая часть: {prev_part.part_id}")
        if next_chapter is None:
            say("    3. Следующая глава: недоступно (это последняя глава)")
        else:
            say(f"    3. Следующая глава: {next_chapter.part_id} "
                f"(глоб {next_chapter.source_chapter_glob})")
        say("     0. Назад в главное меню")
        if ch.is_chapter_scope:
            say()
            say("  Пункты 1/2 переключат охват на «часть»; пункт 3 сохранит")
            say("  охват «вся глава» уже для соседней главы.")
        say()
        choice = ask_int("  Ваш выбор: ", 0, 3)
        if choice == 1:
            ch = with_scope(next_part, SCOPE_PART)
        elif choice == 2:
            if prev_part is None:
                say("  Это первая часть главы.")
            else:
                ch = with_scope(prev_part, SCOPE_PART)
        elif choice == 3:
            if next_chapter is None:
                say("  Это последняя глава проекта.")
            else:
                ch = with_scope(next_chapter, ch.scope)
        else:
            return ch
        say(f"  Текущий охват: {ch.describe()}")


def main_menu(ch: Chapter) -> str:
    """Главное меню; возвращает команду: prompts/actions/change/nav/quit/scope."""
    say()
    say(f"  Текущий охват: {ch.describe()}")
    if ch.is_chapter_scope:
        say(f"    скриптов: {len(ch.scope_parts)}, "
            f"единиц отчётов: {len(ch.scope_units)}")
        say(f"    каталог SMA: {ch.sma_rel}/")
    else:
        say(f"    файл:  {ch.script_rel}")
        say(f"    отчёт: {ch.report_rel}")
    prog = chapter_progress(ch.chapter)
    say(f"    глава {ch.chapter}: "
        f"{_plural(prog['parts'], 'файл', 'файла', 'файлов')}; "
        f"отчётов {prog['reports']} из {prog['units']}")
    say()
    say("  ГЛАВНОЕ МЕНЮ")
    say("    1. Режимы работы (промпты)")
    say("    2. Действия (без генерации промпта)")
    say("    3. Сменить часть вручную")
    say("    4. Навигация")
    say("    5. Чек-лист фаз (где остановился)")
    scope_label_item = ("6. Охват: переключить на «часть»"
                        if ch.is_chapter_scope
                        else "6. Охват: переключить на «вся глава»")
    say(f"    {scope_label_item}")
    say("    0. Выход")
    say()
    choice = ask_int("  Ваш выбор: ", 0, 6)
    return {1: "prompts", 2: "actions", 3: "change", 4: "nav",
            5: "checklist", 6: "scope", 0: "quit"}[choice]


def interactive_loop() -> int:
    """Интерактивный режим: выбор части -> меню -> работа -> выход."""
    print_banner()
    ch = ask_chapter()
    while True:
        command = main_menu(ch)
        if command == "quit":
            say()
            say("  Выход.")
            return 0
        if command == "prompts":
            prompts_menu(ch)
        elif command == "actions":
            actions_menu(ch)
        elif command == "checklist":
            print_phase_checklist(ch)
        elif command == "change":
            ch = ask_chapter()
        elif command == "nav":
            ch = navigation_menu(ch)
        elif command == "scope":
            new_scope = SCOPE_PART if ch.is_chapter_scope else SCOPE_CHAPTER
            ch = with_scope(ch, new_scope)
            say()
            if ch.is_chapter_scope:
                say(f"  Охват: ВСЯ ГЛАВА {ch.chapter} "
                    f"({_plural(len(ch.scope_parts), 'часть', 'части', 'частей')}).")
                say("  Проверочные режимы теперь гоняются по всей главе разом.")
            else:
                say(f"  Охват: ЧАСТЬ {ch.part_id}.")


# ============================================================================
# SELF-TEST (dry-run: файлы проекта только читаются, ничего не изменяется)
# ============================================================================
def self_test_sma() -> int:
    """Самопроверка оркестратора: структура режимов, изоляция фаз, run_id.

    Ничего не пишет: только генерирует промпты в памяти, читает проект
    (read-only, в т.ч. для evidence чек-листа) и сверяет properties.
    Возвращает 0 - все проверки пройдены, 1 - есть провалы.
    """
    checks: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append((name, bool(ok), detail))

    expected_prompt_ids = [
        "first-launch", "continue", "port-part", "translate-edit", "voice-work",
        "full-audit", "grammar-audit", "style-audit", "humanizer",
        "resolve-decisions", "semantic-audit-a", "semantic-audit-b",
        "pragmatic-c", "analyzer-phase1", "analyzer-phase2", "encoding-check",
    ]
    expected_action_ids = [
        "phase-checklist", "check-project", "chapter-state", "source-stats",
        "image-id-map", "bg-placeholders", "voice-check", "voice-convert",
    ]

    prompt_ids = [p.id for p in PROMPTS]
    action_ids = [a.id for a in ACTIONS]
    check("PROMPTS: состав id соответствует ожидаемому",
          prompt_ids == expected_prompt_ids,
          f"получено: {', '.join(prompt_ids)}")
    check("ACTIONS: состав id соответствует ожидаемому",
          action_ids == expected_action_ids,
          f"получено: {', '.join(action_ids)}")
    check("PROMPTS: id уникальны", len(set(prompt_ids)) == len(prompt_ids))
    check("ACTIONS: id уникальны", len(set(action_ids)) == len(action_ids))
    check("PROMPTS и ACTIONS не пересекаются",
          not (set(prompt_ids) & set(action_ids)))
    check("PROMPTS: у каждого есть генератор",
          all(callable(p.generator) for p in PROMPTS))
    check("ACTIONS: у каждого есть исполняемая функция",
          all(callable(a.execute) for a in ACTIONS))
    check("TL-бакеты уникальны", len(set(TL_BUCKETS)) == len(TL_BUCKETS))
    check("Границы глав осмыслены (выведены из фактических папок)",
          PROJECT_CHAPTER_MIN >= 0
          and PROJECT_CHAPTER_MAX >= PROJECT_CHAPTER_MIN)

    # Чек-лист фаз
    phase_ids = [p.id for p in PROMPTS if p.id in PROMPT_PHASE_MAP]
    check("Чек-лист: PROMPT_PHASE_MAP ссылается только на существующие промпты",
          set(PROMPT_PHASE_MAP) <= set(prompt_ids),
          f"лишние: {', '.join(sorted(set(PROMPT_PHASE_MAP) - set(prompt_ids)))}")
    check("Чек-лист: фазы в карте - числа 1..13",
          all(isinstance(v, int) and 1 <= v <= 13
              for v in PROMPT_PHASE_MAP.values()))
    check("Чек-лист: без фазы остались только continue/resolve-decisions/"
          "encoding-check",
          set(prompt_ids) - set(PROMPT_PHASE_MAP)
          == {"continue", "resolve-decisions", "encoding-check"},
          ", ".join(sorted(set(prompt_ids) - set(PROMPT_PHASE_MAP))))
    check("Чек-лист: карта покрывает большинство промптов",
          len(phase_ids) >= 10, f"{len(phase_ids)} из {len(prompt_ids)}")

    empty_ch = Chapter(chapter="28", part="1")
    ph_items = phase_checklist(empty_ch)
    check("Чек-лист: 13 фаз с номерами 1..13",
          [it.n for it in ph_items] == list(range(1, 14)),
          f"получено: {[it.n for it in ph_items]}")
    check("Чек-лист: у каждой фазы есть название и evidence-строка",
          all(it.title and it.detail for it in ph_items))
    check("Чек-лист: незакрытая часть даёт незакрытые фазы",
          any(not it.done for it in ph_items))
    check("Чек-лист: marks_for_prompts даёт метку только для фазовых промптов",
          set(phase_marks_for_prompts(empty_ch)) == set(PROMPT_PHASE_MAP))
    check("Чек-лист: действие phase-checklist есть в ACTIONS",
          any(a.id == "phase-checklist" and callable(a.execute)
              for a in ACTIONS))

    # --- Охват «вся глава» (проверочные промпты и агрегированный чек-лист)
    # Числа здесь — нейтральные тестовые фикстуры, не параметры игры.
    test_chapter, test_part = "3", "2"
    ch3c = with_scope(Chapter(chapter=test_chapter, part=test_part), SCOPE_CHAPTER)
    check("Охват: with_scope нормализует part в первую существующую часть",
          ch3c.is_chapter_scope
          and ch3c.part in [p.part for p in ch3c.scope_parts],
          f"part={ch3c.part}")
    check("Охват: SMA главового каталога - WORKFLOW/reports/sma/ch<N>/chapter",
          ch3c.sma_rel == f"WORKFLOW/reports/sma/ch3/{CH_SCOPE_SMA_UNIT}"
          and "\\" not in ch3c.sma_rel, ch3c.sma_rel)
    check("Охват: единицы отчётов главы - только единицы частей",
          bool(ch3c.scope_units)
          and CH_SCOPE_SMA_UNIT not in ch3c.scope_units,
          ", ".join(ch3c.scope_units))
    check("Охват: Analyzer читает главовый каталог плюс каталоги частей",
          sma_input_dirs(ch3c)
          == [f"WORKFLOW/reports/sma/ch3/{CH_SCOPE_SMA_UNIT}"]
          + [f"WORKFLOW/reports/sma/ch3/{u}" for u in ch3c.scope_units],
          ", ".join(sma_input_dirs(ch3c)))
    ch3p = Chapter(chapter="3", part="2")
    check("Охват «часть»: список каталогов SMA не меняется",
          sma_input_dirs(ch3p) == [ch3p.sma_rel],
          ", ".join(sma_input_dirs(ch3p)))
    ch_items = phase_checklist(ch3c)
    check("Охват главы: чек-лист даёт 13 фаз с доказательствами",
          [it.n for it in ch_items] == list(range(1, 14))
          and all(it.title and it.detail for it in ch_items),
          f"получено: {[it.n for it in ch_items]}")
    check("Охват главы: честно остаются незакрытые фазы",
          any(not it.done for it in ch_items))
    expected_chapter_prompts = {
        "translate-edit", "full-audit", "grammar-audit", "style-audit",
        "humanizer", "encoding-check", "semantic-audit-a", "semantic-audit-b",
        "pragmatic-c",
        "analyzer-phase1", "analyzer-phase2",
    }
    check("Охват главы: CHAPTER_SCOPE_PROMPTS = 11 проверочных режимов",
          set(CHAPTER_SCOPE_PROMPTS) == expected_chapter_prompts
          and set(CHAPTER_SCOPE_PROMPTS) <= set(prompt_ids),
          ", ".join(sorted(CHAPTER_SCOPE_PROMPTS)))
    check("Охват главы: непроверочные режимы помечены несовместимыми",
          not any(prompt_supports_chapter_scope(p) for p in PROMPTS
                  if p.id in {"first-launch", "continue", "port-part",
                              "voice-work", "resolve-decisions"}))
    check("Цель: цель части и имя файла — файлы, папки глав — нет",
          _target_is_file(f"{test_chapter}_{test_part}")
          and _target_is_file(f"script-ch{test_chapter}_{test_part}.rpy")
          and _target_is_file("sp_sample")
          and not _target_is_file(test_chapter)
          and not _target_is_file("extra"))

    ch_scope_texts = {p.id: generate_prompt(p, ch3c) for p in PROMPTS
                      if p.id in CHAPTER_SCOPE_PROMPTS}
    check("Охват главы: все 11 проверочных промптов генерируются",
          len(ch_scope_texts) == 11
          and all(t for t in ch_scope_texts.values()),
          ", ".join(k for k, v in ch_scope_texts.items() if not v))
    check("Охват главы: каждый промпт называет охват «вся глава»",
          all("вся глава" in t.lower() for t in ch_scope_texts.values()),
          ", ".join(k for k, t in ch_scope_texts.items()
                    if "вся глава" not in t.lower()))
    plain_ids = expected_chapter_prompts - {"semantic-audit-a",
                                             "semantic-audit-b",
                                             "pragmatic-c", "analyzer-phase1",
                                             "analyzer-phase2"}
    check("Охват главы: обычные промпты несут блок ОХВАТ",
          all("ОХВАТ ЭТОГО ЗАДАНИЯ" in ch_scope_texts[k] for k in plain_ids),
          ", ".join(k for k in plain_ids
                    if "ОХВАТ ЭТОГО ЗАДАНИЯ" not in ch_scope_texts[k]))
    sma_ids = {"semantic-audit-b", "pragmatic-c", "analyzer-phase1", "analyzer-phase2"}
    check("Охват главы: SMA-промпты ссылаются на все каталоги главы",
          all(f"WORKFLOW/reports/sma/ch3/{CH_SCOPE_SMA_UNIT}" in ch_scope_texts[k]
              for k in sma_ids),
          ", ".join(k for k in sma_ids
                    if f"WORKFLOW/reports/sma/ch3/{CH_SCOPE_SMA_UNIT}"
                    not in ch_scope_texts[k]))
    check("Охват главы: Analyzer Фазы 2 читает и каталоги частей",
          all(d in ch_scope_texts["analyzer-phase2"]
              for d in sma_input_dirs(ch3c)))
    check("Охват главы: итоги аудита идут в отчёты всех частей",
          all(phrase in ch_scope_texts[k]
              for k in ("grammar-audit", "style-audit", "humanizer")
              for phrase in ("в отчётах всех частей",)))
    check("Охват главы: JSON SMA использует part_key ch3/*",
          all('"part": "ch3/*"' in ch_scope_texts[k]
              for k in ("semantic-audit-a", "semantic-audit-b",
                        "pragmatic-c", "analyzer-phase1",
                        "analyzer-phase2")))
    check("Охват главы: находки обязаны назвать script-файл (поле file)",
          all('"file"' in ch_scope_texts[k]
              for k in ("semantic-audit-a", "semantic-audit-b",
                        "pragmatic-c", "analyzer-phase1",
                        "analyzer-phase2")))
    part_texts = {p.id: generate_prompt(p, ch3p) for p in PROMPTS
                  if p.id in CHAPTER_SCOPE_PROMPTS}
    check("Охват «часть»: JSON SMA даёт part_id части, а не ch<N>/*",
          all('"part": "ch3_2"' in part_texts[k]
              for k in ("semantic-audit-a", "semantic-audit-b",
                        "pragmatic-c", "analyzer-phase1",
                        "analyzer-phase2")),
          ", ".join(k for k in ("semantic-audit-a", "semantic-audit-b",
                                "pragmatic-c", "analyzer-phase1",
                                "analyzer-phase2")
                    if '"part": "ch3_2"' not in part_texts[k]))
    check("Охват «часть»: поле file в JSON не навязывается",
          all('"file"' not in part_texts[k]
              for k in ("semantic-audit-a", "semantic-audit-b",
                        "pragmatic-c", "analyzer-phase1",
                        "analyzer-phase2")))

    ch = Chapter(chapter=test_chapter, part=test_part)
    check("Часть: скрипт по шаблону RENPY_GAME/game/chapters/<N>/script-ch<N>_<M>.rpy",
          ch.script_file_name == f"script-ch{ch.chapter}_{ch.part}.rpy"
          and ch.script_rel == f"RENPY_GAME/game/chapters/{ch.chapter}/"
                               f"{ch.script_file_name}",
          ch.script_rel)
    check("Часть: источник = проектная глава + сдвиг из конвенции профиля",
          ch.source_chapter_number == int(ch.chapter) + SOURCE_CHAPTER_OFFSET,
          ch.source_chapter_glob)
    check("Пути SMA: WORKFLOW/reports/sma/ch<N>/<номер части>/ (прямые слэши)",
          ch.sma_rel == f"WORKFLOW/reports/sma/ch{ch.chapter}/{ch.part}"
          and "\\" not in ch.sma_rel,
          ch.sma_rel)
    check("Отчёт: единица - базовый номер части (суффикс в отчёте <M>)",
          Chapter(chapter=test_chapter, part="5b").report_rel
          == f"WORKFLOW/reports/ch{test_chapter}/5.md")
    check("Отчёт первой части хранится под id главы",
          Chapter(chapter=test_chapter, part="1").report_rel
          == f"WORKFLOW/reports/ch{test_chapter}/1.md")
    check("Отчёт суффиксной части покрыт базовым номером",
          Chapter(chapter=test_chapter, part="4b").report_rel
          == f"WORKFLOW/reports/ch{test_chapter}/4.md")
    check("SMA-каталог части хранится по номеру",
          Chapter(chapter=test_chapter, part="1").sma_rel
          == f"WORKFLOW/reports/sma/ch{test_chapter}/1")

    chp = Chapter(chapter=test_chapter, part=f"{test_part}b")
    check("Часть с буквенным суффиксом: скрипт и part_id",
          chp.script_file_name == f"script-ch{chp.chapter}_{chp.part}.rpy"
          and chp.part_id == f"ch{chp.chapter}_{chp.part}",
          f"{chp.script_rel} {chp.part_id}")
    # Файл без суффикса части — общая конвенция, не признак конкретной главы.
    ch_single = chapter_from_file(Path(test_chapter),
                                  Path(f"script-ch{test_chapter}.rpy"))
    check("Файл без суффикса части: первая часть, имя из файла",
          ch_single.part_id == f"ch{test_chapter}"
          and ch_single.script_file_name == f"script-ch{test_chapter}.rpy")
    extra_part = "sp_sample"                  # нейтральный образец имени файла
    che = Chapter(chapter="extra", part=extra_part)
    check("Дополнительная глава: файл, chapter_id chextra",
          che.script_rel == f"RENPY_GAME/game/chapters/extra/{extra_part}.rpy"
          and che.chapter_id == "chextra" and che.part_id == extra_part,
          f"{che.script_rel} {che.chapter_id} {che.part_id}")
    # Резолвер требует фактических файлов; в пустом шаблоне их может не быть.
    resolver_note = ""
    resolver_target = f"{test_chapter}_{test_part}"
    chapter_folder = Path(ROOT) / "RENPY_GAME" / "game" / "chapters" / test_chapter
    if chapter_folder.is_dir() and any(chapter_folder.glob("*.rpy")):
        try:
            rt = resolve_chapter(resolver_target)
            ok_rt = rt.part_id == f"ch{test_chapter}_{test_part}"
        except targets.TargetError:
            ok_rt = False
    else:
        ok_rt = True
        resolver_note = "нет фактических файлов — проверка пропущена"
    check("Резолвер: цель части -> та же часть", ok_rt, resolver_note)

    run_a = new_audit_run_id(ch)
    pattern = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{4}$")
    check("run_id имеет вид YYYYMMDD-HHMMSS-xxxx",
          bool(pattern.match(run_a)),
          f"{run_a}")

    texts = {p.id: generate_prompt(p, ch) for p in PROMPTS}
    check("Все промпты непусты",
          all(len(text) > 200 for text in texts.values()))
    check("Все промпты содержат идентификатор части",
          all(ch.part_id in text for text in texts.values()))
    check("В промптах нет японских иероглифов (риск cp1251 исключён)",
          all(not any("\u3000" <= c <= "\u9fff" or "\uff00" <= c <= "\uffef"
                      for c in text)
              for text in texts.values()))
    check("В промптах есть ссылка на JA как канон",
          all("JA" in text for text in texts.values()))
    check("В контексте промптов есть правило коммита завершённой порции",
          "Завершённая порция коммитится сразу" in texts["port-part"]
          and "git add" in texts["port-part"])
    check("В контексте промптов есть правило кодировки консоли",
          "cp1251" in texts["port-part"])
    # Оптимизации для узкоконтекстной модели
    check("Узкий контекст: port-part содержит запрет полной разведки",
          "ПРАВИЛО РАБОТЫ" in texts["port-part"]
          and "не более 15 минут" in texts["port-part"])
    check("Узкий контекст: project_context содержит проверку handoff",
          "СНАЧАЛА ПРОВЕРЬ НАЛИЧИЕ HANDOFF" in texts["port-part"])
    check("Узкий контекст: AGENTS.md не перечитывается инструментом",
          "НЕ открывай файл повторно" in texts["port-part"]
          and "Перечитай AGENTS.md" not in texts["port-part"]
          and "Прочитай AGENTS.md целиком" not in texts["port-part"])
    check("Узкий контекст: обязательное чтение сокращено (по шагам)",
          "ОБЯЗАТЕЛЬНОЕ ЧТЕНИЕ (минимальный набор" in texts["port-part"]
          and "не читай целиком" in texts["port-part"])
    check("Узкий контекст: готовые шаги порта с путями nonempty",
          len(port_steps(Chapter(chapter="3", part="2"))) >= 6
          and "ШАГ 1" in port_steps(Chapter(chapter="3", part="2"))[0]
          and "script" in port_steps(Chapter(chapter="3", part="2"))[2])

    phase1 = texts["analyzer-phase1"]
    check("Фаза 1: слепая (blind)", "blind" in phase1.lower())
    check("Фаза 1: не содержит перечней evidence (a_runs/b_runs/c_runs)",
          all(marker not in phase1
              for marker in ("a_runs", "b_runs", "c_runs", "precheck:")))
    check("Фаза 1: финальные статусы только под запретом, не в JSON",
          '"CONFIRMED_ERROR"' not in phase1
          and '"status"' not in phase1
          and "выносить финальные статусы" in phase1)

    phase2 = texts["analyzer-phase2"]
    check("Фаза 2: содержит inputs a_runs/b_runs/c_runs/precheck",
          all(marker in phase2
              for marker in ("a_runs:", "b_runs:", "c_runs:", "precheck:")))
    check("Фаза 2: все четыре статуса кандидата",
          all(marker in phase2 for marker in
              ("CONFIRMED_ERROR", "DISPUTED", "FALSE_POSITIVE", "OPTIONAL")))
    check("Фаза 2: запрет majority vote", "majority" in phase2)
    check("Фаза 2: три режима (A, A + B и A + B + C)",
          all(marker in phase2 for marker in ("A + B", "A + B + C")))
    check("Фаза 2: путь результата в analysis/ этой части",
          phase2.count(f"{ch.sma_rel}/analysis/") >= 1)

    c_text = texts["pragmatic-c"]
    check("Аудит C: своя роль и свой каталог результата",
          "Pragmatic Auditor C" in c_text and f"{ch.sma_rel}/c/" in c_text)
    check("Аудит C: не ссылается на результаты других аудиторов/Analyzer",
          f"{ch.sma_rel}/a/" not in c_text
          and f"{ch.sma_rel}/analysis/" not in c_text)

    a_text = texts["semantic-audit-a"]
    check("Аудит A: своя роль и свой каталог результата",
          "Semantic Auditor A" in a_text and f"{ch.sma_rel}/a/" in a_text)
    check("Аудит A: не ссылается на результаты других аудиторов/Analyzer",
          f"{ch.sma_rel}/c/" not in a_text
          and f"{ch.sma_rel}/analysis/" not in a_text)

    b_text = texts["semantic-audit-b"]
    check("Аудит B: своя роль и свой каталог результата",
          "Semantic Auditor B" in b_text and f"{ch.sma_rel}/b/" in b_text)
    check("Аудит B: не ссылается на результаты других аудиторов/Analyzer",
          f"{ch.sma_rel}/a/" not in b_text
          and f"{ch.sma_rel}/c/" not in b_text
          and f"{ch.sma_rel}/analysis/" not in b_text)

    say()
    say("  SELF-TEST (dry-run, файлы не изменялись)")
    separator()
    failed = 0
    for name, ok, detail in checks:
        status = "OK  " if ok else "FAIL"
        say(f"  [{status}] {name}")
        if not ok and detail:
            say(f"         {detail}")
        if not ok:
            failed += 1
    say()
    say(f"  ИТОГ: {len(checks) - failed}/{len(checks)} проверок пройдено.")
    say()
    return 1 if failed else 0


# ============================================================================
# CLI
# ============================================================================
USAGE = """\
Использование (запускать из корня проекта):

  python WORKFLOW/agent_workflow.py
      Интерактивный режим: выбор части (свободная цель), режимы (промпты),
      действия, навигация, охват (часть / вся глава).

  python WORKFLOW/agent_workflow.py --list
      Печатает id и названия всех PROMPTS и ACTIONS.

  python WORKFLOW/agent_workflow.py --prompt <id> [--chapter ЦЕЛЬ] [--part M]
                                 [--scope part|chapter] [--out ПУТЬ]
      Генерирует промпт и сохраняет его в agent_prompt.md (корень проекта)
      либо в файл из --out (для субагентов: свой файл на каждое задание,
      параллельные генерации не затирают друг друга; см. скилл
      task-orchestrator и TOOLS/task_board.py).
      В консоль выводится ТОЛЬКО путь к файлу, текст промпта не печатается.

  python WORKFLOW/agent_workflow.py --action <id> [--chapter ЦЕЛЬ] [--part M]
                                 [--scope part|chapter] [--apply]
      Выполняет действие (промпт не создаётся). --apply: для замены
      заглушек/конвертации - запись (по умолчанию dry-run); для
      phase-checklist - печать готового порядка шагов порта части.

  python WORKFLOW/agent_workflow.py --self-test-sma
      Самопроверка оркестратора без изменения файлов.

  python WORKFLOW/agent_workflow.py --help
      Эта справка.

ЦЕЛЬ --chapter (как в TOOLS/chapter_pipeline.py; имена глав/частей — из профиля):
  <N>                                  вся глава (папка RENPY_GAME/game/chapters/<N>/)
  <доп.глава>                          глава дополнительных сцен
  <N>_<M>                              часть M главы N (script-ch<N>_<M>.rpy)
  <N>_<M><суффикс>                     часть с буквенным суффиксом
  script-ch<N>_<M>.rpy / script-ch<N>_<M>    имя файла (ищется по всем главам)
  <файл доп.главы>                     файл дополнительной главы
  RENPY_GAME/game/chapters/<N>/script-ch<N>_<M>.rpy   путь от корня проекта
--part M добавляется к --chapter: --chapter <N> --part <M> == --chapter <N>_<M>.
Цель должна называть СУЩЕСТВУЮЩУЮ часть (исключение - пустая папка главы:
берется первая часть к созданию, режим first-launch). Для цели-папки с
несколькими частями берётся первая по списку; в интерактиве показывается
список и выбирается номер.

--scope part|chapter (по умолчанию part):
  part      работа с одной частью (единица работы проекта, AGENTS.md §3)
  chapter   проверка ВСЕЙ главы одним прогоном: промпт перечисляет все
            script-файлы главы, итоговые разделы пишутся в отчёт каждой
            затронутой части, SMA evidence - в WORKFLOW/reports/sma/ch<N>/chapter/
  С --scope chapter сочетаются ТОЛЬКО проверочные промпты (translate-edit,
  full-audit, grammar-audit, style-audit, humanizer, encoding-check,
  pragmatic-c, analyzer-phase1, analyzer-phase2); цель обязана быть папкой
  главы (--part и цели вида <N>_<M> запрещены).

Примеры:
  python WORKFLOW/agent_workflow.py --prompt port-part --chapter <N> --part <M>
  python WORKFLOW/agent_workflow.py --prompt port-part --chapter <N>_<M>
  python WORKFLOW/agent_workflow.py --prompt first-launch --chapter 9
  python WORKFLOW/agent_workflow.py --action chapter-state --chapter 5
  python WORKFLOW/agent_workflow.py --action phase-checklist --chapter 3
  python WORKFLOW/agent_workflow.py --prompt port-part --chapter script-ch<N>_<M>.rpy
  python WORKFLOW/agent_workflow.py --prompt grammar-audit --chapter 3 --scope chapter
  python WORKFLOW/agent_workflow.py --action phase-checklist --chapter 3 --scope chapter
"""


def parse_cli(argv: list[str]) -> dict | int:
    """Разобрать аргументы CLI. Возвращает словарь опций либо 2 - ошибка."""
    options: dict = {
        "prompt": None, "action": None, "chapter": None, "part": None,
        "scope": SCOPE_PART, "out": None,
        "apply": False, "list": False, "self_test": False,
    }
    index = 0
    while index < len(argv):
        arg = argv[index]
        index += 1
        if arg in ("-h", "--help"):
            print_wrapped(USAGE)
            return 1
        if arg == "--list":
            options["list"] = True
            continue
        if arg == "--self-test-sma":
            options["self_test"] = True
            continue
        if arg == "--apply":
            options["apply"] = True
            continue
        if arg == "--scope":
            if index >= len(argv):
                say("  После --scope ожидается значение.")
                return 2
            value = argv[index].strip().lower()
            index += 1
            if value in ("part", "p", "часть"):
                options["scope"] = SCOPE_PART
            elif value in ("chapter", "ch", "глава", "вся", "вся глава", "all"):
                options["scope"] = SCOPE_CHAPTER
            else:
                say("  --scope ожидает part либо chapter, получено: "
                    f"{value}")
                return 2
            continue
        if arg in ("--prompt", "--action", "--chapter", "--part", "--out"):
            if index >= len(argv):
                say(f"  После {arg} ожидается значение.")
                return 2
            value = argv[index]
            index += 1
            if arg == "--out":
                # путь к файлу промпта (относительно корня проекта либо
                # абсолютный; прямые слэши) - для параллельных субагентов,
                # чтобы не затирать общий agent_prompt.md
                if not re.fullmatch(r"[A-Za-z0-9_./\\-]+", value):
                    say("  --out ожидает простой путь к файлу (латиница, "
                        "цифры, _.-): например WORKFLOW/reports/tasks/prompts/S1.md")
                    return 2
            if arg == "--part":
                # часть свободно: цифры, буквенный суффикс (<M>) или имя
                # файла дополнительной главы (sp_<имя>)
                if not re.fullmatch(r"[A-Za-z0-9_]+", value):
                    say(f"  --part ожидает номер части (можно с буквенным "
                        f"суффиксом: <M>) или имя файла доп. главы (sp_<имя>), "
                        f"получено: {value}")
                    return 2
            options[arg[2:]] = value
            continue
        say(f"  Неизвестный аргумент: {arg}")
        print_wrapped(USAGE)
        return 2
    if options["prompt"] and options["action"]:
        say("  --prompt и --action одновременно не задаются.")
        return 2
    return options


def cli_list() -> int:
    """Печать списка режимов и действий (id + название)."""
    say()
    say("PROMPTS (режимы; текст промпта печатается только в файл):")
    for info in PROMPTS:
        say(f"  {info.id:<18} {info.title}")
    say()
    say("ACTIONS (детерминированные действия):")
    for info in ACTIONS:
        say(f"  {info.id:<18} {info.name}")
    say()
    return 0


def _target_is_file(raw: str) -> bool:
    """True, если цель называет конкретную часть/файл, а не папку главы."""
    if raw.endswith(".rpy") or "/" in raw or "\\" in raw:
        return True
    if re.fullmatch(r"\d+_[A-Za-z0-9]+", raw):            # <N>_<M>
        return True
    if re.fullmatch(r"script-ch\d+(_\w+)?(\.rpy)?", raw):  # script-ch<N>_<M>
        return True
    if re.fullmatch(r"sp_\w+", raw):                       # sp_<имя>
        return True
    return False


def cli_resolve_chapter(options: dict) -> Chapter | int:
    """Собрать Chapter из --chapter/--part/--scope (свободная цель).

    Цель --chapter: <N> | <доп.глава> | <N>_<M> | script-ch<N>_<M>.rpy |
    <файл доп.главы> | путь.
    --part (если задан) добавляется к --chapter:
      --chapter <N> --part <M>  ==  --chapter <N>_<M>;
      --chapter <доп.глава> --part <файл>  ==  --chapter <файл>.
    --scope chapter накладывает на разрешённый результат охват «вся глава»:
    цель обязана быть папкой главы (--part и цели вида <N>_<M> запрещены).
    По умолчанию (без --chapter и --part) - первая глава проекта.
    Возвращает Chapter либо код ошибки (2).
    """
    chapter = options.get("chapter")
    part = options.get("part")
    scope = options.get("scope") or SCOPE_PART
    if scope == SCOPE_CHAPTER and part is not None:
        say("  --scope chapter не сочетается с --part: цель должна быть "
            "папкой главы (--chapter <глава>).")
        return 2
    if chapter is None and part is None:
        raw = str(PROJECT_CHAPTER_MIN)   # первая глава из фактических папок
    elif part is not None:
        if chapter is None:
            say("  --part задан без --chapter: укажите --chapter <глава>.")
            return 2
        if str(chapter) == "extra":
            raw = str(part)          # файл внутри дополнительной главы
        else:
            raw = f"{chapter}_{part}"
    else:
        raw = str(chapter)
    if scope == SCOPE_CHAPTER and _target_is_file(raw):
        say(f"  --scope chapter требует цель-папку главы, получено: {raw}")
        say("  Уберите часть из цели (<N>_<M> -> <N>).")
        return 2
    try:
        ch = resolve_chapter(raw)
    except targets.TargetError as exc:
        say(f"  {exc}")
        return 2
    if scope == SCOPE_CHAPTER:
        ch = with_scope(ch, SCOPE_CHAPTER)
    return ch


def cli_prompt(prompt_id: str, ch: Chapter, out: str | None = None) -> int:
    """Сгенерировать промпт и напечатать ТОЛЬКО путь файла.

    out - свой путь файла промпта (по умолчанию agent_prompt.md);
    оркестратор передаёт WORKFLOW/reports/tasks/prompts/<task>_<sub>.md, чтобы
    параллельные субагенты не затирали чужие задания.
    """
    info = next((p for p in PROMPTS if p.id == prompt_id), None)
    if info is None:
        say(f"  Неизвестный id промпта: {prompt_id}")
        say(f"  Доступные: {', '.join(p.id for p in PROMPTS)}")
        return 2
    if ch.is_chapter_scope and not prompt_supports_chapter_scope(info):
        say(f"  Режим {info.id} не поддерживает охват «вся глава»: его "
            f"единица - одна часть.")
        say("  Проверочные режимы: "
            f"{', '.join(sorted(CHAPTER_SCOPE_PROMPTS))}")
        say("  Уберите --scope chapter либо выберите проверочный режим.")
        return 2
    text = generate_prompt(info, ch)
    if not text:
        say("  Генератор не задан - промпт не создан.")
        return 1
    say(save_prompt_to_file(text, out))
    return 0


def cli_action(action_id: str, ch: Chapter, apply: bool = False) -> int:
    """Выполнить действие; --apply передаётся замене заглушек."""
    global CLI_APPLY
    info = next((a for a in ACTIONS if a.id == action_id), None)
    if info is None:
        say(f"  Неизвестный id действия: {action_id}")
        say(f"  Доступные: {', '.join(a.id for a in ACTIONS)}")
        return 2
    CLI_APPLY = bool(apply)
    return info.execute(ch)


def main(argv: list[str] | None = None) -> int:
    """Точка входа: CLI-режим при наличии аргументов, иначе интерактив."""
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        return interactive_loop()
    options = parse_cli(args)
    if isinstance(options, int):
        return options
    if options["self_test"]:
        return self_test_sma()
    if options["list"]:
        return cli_list()
    if options["prompt"]:
        ch = cli_resolve_chapter(options)
        if isinstance(ch, int):
            return ch
        return cli_prompt(str(options["prompt"]), ch, options.get("out"))
    if options["action"]:
        ch = cli_resolve_chapter(options)
        if isinstance(ch, int):
            return ch
        return cli_action(str(options["action"]), ch,
                          bool(options["apply"]))
    print_wrapped(USAGE)
    return 2


if __name__ == "__main__":
    sys.exit(main())


