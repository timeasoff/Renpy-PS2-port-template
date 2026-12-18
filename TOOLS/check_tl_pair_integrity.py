#!/usr/bin/env python3
"""check_tl_pair_integrity.py -- структурная целостность tl-пар + автофикс дублей old.

Проверяет (по умолчанию -- только отчёт, файлы не меняются):
  * дубли old ГЛОБАЛЬНО на язык (совпадения ловятся и в разных файлах tl);
  * каждая new имеет прежнюю old; число \\n совпадает; тег {#...} сохранён;
  * наборы тегов JA/RU одинаковы.

Автофикс дублей (механика по образцу tl_parser --reverse --sources):
  --fix    показать план исправления (dry-run), ничего не записывать;
  --apply  выполнить план: проставить {#verN} в old обоих tl и подставить
           тегированные строки во все игровые скрипты (chapters и др.),
           затем перепроверить результат.

Правила фикса:
  * группируются и правятся ТОЛЬКО записи old: дубли new не требуют фикса
    (в Ren'Py new может повторяться) и не тегятся;
  * участники группы (одинаковая строка old, глобально на язык) получают
    {#ver1},{#ver2},... в порядке natural-сортировки файлов tl и позиций;
    номера обходят уже занятые {#verN} теги семейства (в tl и в скриптах);
  * тег добавляется без пробела и только в old (new не меняется);
  * в скриптах (вне tl/) i-е вхождение строки получает i-й номер группы;
    порядок в tl считается соответствующим порядку в скриптах -- если числа
    вхождений расходятся, это находка, лишние вхождения не трогаются;
  * тела с чужими тегами (не {#verN}) не автофиксятся -- отчёт USER DECISION;
  * запись сохраняет BOM/CRLF файлов; любая ошибка проверки плана означает,
    что не записан ни один файл.

Ограничения: old в одинарных кавычках и многострочные (triple-quoted) не
разбираются (в проверенных проектах их нет); строки в комментариях скриптов
считаются вхождениями; --fix/--apply не сочетаются с --chapter.

   python TOOLS/check_tl_pair_integrity.py [--root ПУТЬ] [--chapter КЛЮЧ] [--fix | --apply]
"""
import argparse
import ast
import collections
import hashlib
import pathlib
import re
import sys

Q = chr(34)
RE_TL = re.compile(r"^\s*(old|new)\s+" + Q + r"((?:[^" + Q + r"\\]|\\.)*)" + Q + r"\s*$")
TAG = re.compile(r"\{#[^}]+\}")
VER_TAG = re.compile(r"\{#ver(\d+)\}")
SOURCE_LITERAL_RE = re.compile(
    r'"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\''
)
MAX_DETAIL = 20
LANGS = ("japanese", "russian")


def natkey(s):
    """Natural sort: snr2 < snr10."""
    return [(1, int(p), "") if p.isdigit() else (0, 0, p) for p in re.split(r"(\d+)", s.lower())]


def decode_literal(lit):
    try:
        v = ast.literal_eval(lit)
    except (SyntaxError, ValueError):
        return None
    return v if isinstance(v, str) else None


def read_norm(path):
    """-> (text with \\n endings, had_bom, had_crlf)."""
    raw = path.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    return text, bom, crlf


def write_norm(path, text, bom, crlf):
    if crlf:
        text = text.replace("\n", "\r\n")
    out = text.encode("utf-8")
    if bom:
        out = b"\xef\xbb\xbf" + out
    path.write_bytes(out)


def body_id(body):
    """Короткий идентификатор строки без вывода её текста."""
    return "len=%d sha1=%s" % (len(body), hashlib.sha1(body.encode("utf-8")).hexdigest()[:8])


def lineno_at(text, offset):
    return text[:offset].count("\n") + 1


class Rec:
    __slots__ = ("lang", "path", "lineno", "kw", "body", "line", "span")

    def __init__(self, lang, path, lineno, kw, body, line, span):
        self.lang = lang
        self.path = path
        self.lineno = lineno
        self.kw = kw
        self.body = body
        self.line = line
        self.span = span


def scan_tl(base, chapter):
    """-> (per_lang, tags_by_lang, texts, stats, detail).

    texts: path -> (normalized text, bom, crlf) -- для последующей правки.
    Дубли считаются ГЛОБАЛЬНО на язык (seen не сбрасывается между файлами).
    """
    per_lang = {}
    tags_by_lang = {}
    texts = {}
    stats = collections.Counter()
    detail = []
    for lang in LANGS:
        tags = set()
        recs = []
        seen = collections.Counter()
        d = base / lang
        if d.is_dir():
            files = [
                p for p in d.glob("*.rpy")
                if p.name != "common.rpy" and (not chapter or chapter in p.name)
            ]
            for p in sorted(files, key=lambda x: natkey(x.name)):
                text, bom, crlf = read_norm(p)
                texts[p] = (text, bom, crlf)
                last = None  # old, ожидающая свою new (в пределах файла)
                for i, ln in enumerate(text.split("\n"), 1):
                    m = RE_TL.match(ln)
                    if not m:
                        continue
                    kw, body = m.group(1), m.group(2)
                    recs.append(Rec(lang, p, i, kw, body, ln, (m.start(2), m.end(2))))
                    t = TAG.findall(body)
                    if t:
                        tags.add(t[0])
                    if kw == "old":
                        if body in seen:
                            stats["duplicate_old_" + lang] += 1
                            if len(detail) < MAX_DETAIL:
                                detail.append("DUP_OLD %s %s:%d" % (lang, p.name, i))
                        seen[body] += 1
                        last = body
                        continue
                    if last is None:
                        stats["orphan_new_" + lang] += 1
                        if len(detail) < MAX_DETAIL:
                            detail.append("ORPHAN_NEW %s %s:%d" % (lang, p.name, i))
                        continue
                    if last.count("\\n") != body.count("\\n"):
                        stats["nl_diff_" + lang] += 1
                        if len(detail) < MAX_DETAIL:
                            detail.append("NL_DIFF %s %s:%d" % (lang, p.name, i))
                    if TAG.findall(last) != t:
                        stats["tag_diff_" + lang] += 1
                        if len(detail) < MAX_DETAIL:
                            detail.append("TAG_DIFF %s %s:%d" % (lang, p.name, i))
                    last = None
        per_lang[lang] = recs
        tags_by_lang[lang] = tags
    return per_lang, tags_by_lang, texts, stats, detail


def scan_scripts(game_dir):
    """-> (index: value -> [(rel, start, end)], texts: rel -> (text, bom, crlf)).

    Индекс строится заново при каждом прогоне, позиции всегда соответствуют
    текущим файлам на диске. Обходятся все *.rpy вне каталогов tl/.
    """
    index = {}
    texts = {}
    for path in sorted(game_dir.rglob("*.rpy"), key=lambda p: natkey(p.relative_to(game_dir).as_posix())):
        rel = path.relative_to(game_dir)
        if "tl" in rel.parts:
            continue
        text, bom, crlf = read_norm(path)
        texts[rel.as_posix()] = (text, bom, crlf)
        for m in SOURCE_LITERAL_RE.finditer(text):
            value = decode_literal(m.group(0))
            if value is None:
                continue
            index.setdefault(value, []).append((rel.as_posix(), m.start(), m.end()))
    return index, texts


def build_plan(per_lang, script_index, script_texts):
    """-> (groups, skipped).

    Группа = одна и та же строка old, встречающаяся >=2 раз в каком-либо языке.
    Участвуют ТОЛЬКО записи old: дубли new не требуют фикса (в Ren'Py new
    может повторяться) и по определению не тегруются.
    numbers[i] -- тег для i-го участника группы (нумерация обходит занятые теги
    семейства {#verN} в tl обоих языков и в скриптах).
    skipped -- тела с чужими (не {#verN}) тегами: автофикс запрещён.
    """
    # Дубли и их порядок появления (детерминированный, только old).
    counts = {lang: collections.Counter(r.body for r in per_lang[lang] if r.kw == "old")
              for lang in LANGS}
    order = []
    seen_bodies = set()
    for lang in LANGS:
        for r in per_lang[lang]:
            if r.kw != "old":
                continue
            if counts[lang][r.body] >= 2 and r.body not in seen_bodies:
                seen_bodies.add(r.body)
                order.append(r.body)

    # Занятые номера {#verN} семейства (base -> set) в tl и в скриптах.
    fam_tl = {}
    for recs in per_lang.values():
        for r in recs:
            mv = VER_TAG.search(r.body)
            if mv:
                fam_tl.setdefault(TAG.sub("", r.body), set()).add(int(mv.group(1)))
    fam_script = {}
    for value in script_index:
        mv = VER_TAG.search(value)
        if mv:
            fam_script.setdefault(TAG.sub("", value), set()).add(int(mv.group(1)))

    groups = []
    skipped = []
    for body in order:
        tags_in_body = TAG.findall(body)
        keep_span = None
        if tags_in_body:
            bad = [t for t in tags_in_body if not VER_TAG.fullmatch(t)]
            if bad or len(tags_in_body) != 1:
                skipped.append(body)
                continue
            mv = VER_TAG.search(body)
            keep_span = (mv.start(), mv.end())

        members = {lang: [r for r in per_lang[lang]
                         if r.kw == "old" and r.body == body] for lang in LANGS}
        count = max(len(v) for v in members.values())
        base = TAG.sub("", body)
        used = set(fam_tl.get(base, ())) | set(fam_script.get(base, ()))

        numbers = []
        if keep_span is not None:
            numbers.append(int(VER_TAG.search(body).group(1)))
        n = 1
        while len(numbers) < count:
            if n not in used:
                numbers.append(n)
            n += 1

        occs = script_index.get(body, [])
        script_lines = []
        for rel, start, _end in occs:
            text = script_texts[rel][0]
            script_lines.append("%s:%d" % (rel, lineno_at(text, start)))
        groups.append({
            "idx": len(groups) + 1,
            "body": body,
            "members": members,
            "numbers": numbers,
            "keep_span": keep_span,
            "script_occs": occs,
            "script_lines": script_lines,
        })
    return groups, skipped


def value_for(group, i):
    """Новое значение old для i-го участника группы (или None, если номеров нет)."""
    body = group["body"]
    nums = group["numbers"]
    if i >= len(nums):
        return None
    if group["keep_span"] is not None:
        if i == 0:
            return body  # первый участник сохраняет свой существующий тег
        a, b = group["keep_span"]
        return body[:a] + "{#ver%d}" % nums[i] + body[b:]
    return body + "{#ver%d}" % nums[i]


def describe_groups(groups):
    """-> (lines, n_mismatch). Строки отчёта/консоли по группам (без текста реплик)."""
    lines = []
    n_mismatch = 0
    for g in groups:
        counts = " ".join("%s=%d" % (lang, len(g["members"].get(lang, []))) for lang in LANGS)
        nums = ",".join("{#ver%d}" % n for n in g["numbers"])
        head = "DUP #%d %s tl(%s) scripts=%d -> %s" % (
            g["idx"], body_id(g["body"]), counts, len(g["script_occs"]), nums)
        if len(g["script_occs"]) != max(len(v) for v in g["members"].values()):
            n_mismatch += 1
            head += " [count mismatch: tl=%d scripts=%d]" % (
                max(len(v) for v in g["members"].values()), len(g["script_occs"]))
            if len(g["script_lines"]) <= 8:
                head += " at " + ", ".join(g["script_lines"])
        lines.append(head)
        for lang in LANGS:
            members = g["members"].get(lang, [])
            if not members:
                continue
            parts = ["%s:%d->%s" % (r.path.name, r.lineno, value_for(g, i)) for i, r in enumerate(members)]
            lines.append("  %s: %s" % (lang, "; ".join(parts)))
    return lines, n_mismatch


class FixError(Exception):
    pass


def apply_fix(groups, script_index, script_texts, tl_texts, game_dir):
    """Применить план: правки в памяти -> проверка -> запись файлов.

    Бросает FixError до записи любого файла, если план невалиден.
    -> dict с числами применённых правок.
    """
    # Правки tl: path -> [(lineno, new_line)]
    tl_edits = collections.OrderedDict()
    for g in groups:
        for lang, members in g["members"].items():
            for i, r in enumerate(members):
                new_body = value_for(g, i)
                if new_body is None or new_body == r.body:
                    continue
                text = tl_texts[r.path][0]
                line = text.split("\n")[r.lineno - 1]
                a, b = r.span
                if g["keep_span"] is not None and i > 0:
                    # замена существующего тега {#verN} внутри тела
                    mv = VER_TAG.search(r.body)
                    ca, cb = a + mv.start(), a + mv.end()
                    new_line = line[:ca] + "{#ver%d}" % g["numbers"][i] + line[cb:]
                else:
                    # сырой аппенд тега перед закрывающей кавычкой
                    new_line = line[:b] + "{#ver%d}" % g["numbers"][i] + line[b:]
                m2 = RE_TL.match(new_line)
                if not m2 or m2.group(2) != new_body:
                    raise FixError("не удалось собрать строку tl %s:%d" % (r.path.name, r.lineno))
                tl_edits.setdefault(r.path, []).append((r.lineno, new_line))

    # Правки скриптов: rel -> [(start, end, new_raw)]
    script_edits = collections.OrderedDict()
    edited_per_group = {}
    for g in groups:
        body = g["body"]
        occs = script_index.get(body, [])
        n_edited = 0
        for j, (rel, start, end) in enumerate(occs):
            new_body = value_for(g, j)
            if new_body is None or new_body == body:
                continue
            text = script_texts[rel][0]
            raw = text[start:end]
            old_val = decode_literal(raw)
            if old_val is None:
                raise FixError("литерал не декодируется: %s" % rel)
            if g["keep_span"] is not None:
                mv = VER_TAG.search(raw)
                if mv is None:
                    raise FixError("в литерале %s не найден тег для замены" % rel)
                new_raw = raw[:mv.start()] + "{#ver%d}" % g["numbers"][j] + raw[mv.end():]
            else:
                d = 3 if (raw.startswith('"""') or raw.startswith("'''")) else 1
                ins = len(raw) - d
                new_raw = raw[:ins] + "{#ver%d}" % g["numbers"][j] + raw[ins:]
            if decode_literal(new_raw) != new_body:
                raise FixError(
                    "правка литерала %s не даёт ожидаемого значения (экранирование?)" % rel)
            script_edits.setdefault(rel, []).append((start, end, new_raw))
            n_edited += 1
        edited_per_group[g["idx"]] = n_edited

    # Запись только после полной проверки плана.
    for rel, edits in script_edits.items():
        text, bom, crlf = script_texts[rel]
        for start, end, new_raw in sorted(edits, key=lambda x: x[0], reverse=True):
            text = text[:start] + new_raw + text[end:]
        write_norm(game_dir / rel, text, bom, crlf)
    for path, edits in tl_edits.items():
        text, bom, crlf = tl_texts[path]
        lines = text.split("\n")
        for lineno, new_line in edits:
            lines[lineno - 1] = new_line
        write_norm(path, "\n".join(lines), bom, crlf)

    return {
        "tl_lines": sum(len(v) for v in tl_edits.values()),
        "script_spans": sum(len(v) for v in script_edits.values()),
        "files": len(tl_edits) + len(script_edits),
        "edited_per_group": edited_per_group,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", help="корень проекта")
    ap.add_argument("--chapter", help="фильтр по имени файла (только для проверки)")
    ap.add_argument("--fix", action="store_true", help="показать план исправления дублей (dry-run)")
    ap.add_argument("--apply", action="store_true", help="исправить дубли: tl + игровые скрипты, затем перепроверка")
    a = ap.parse_args()

    if a.fix and a.apply:
        print("Ошибка: --fix и --apply одновременно не сочетаются.", file=sys.stderr)
        return 2
    if (a.fix or a.apply) and a.chapter:
        print("Ошибка: --fix/--apply исправляют весь tl; --chapter не сочетается.", file=sys.stderr)
        return 2

    root = pathlib.Path(a.root).resolve() if a.root else pathlib.Path(__file__).parent.parent
    base = root / "RENPY_GAME" / "game" / "tl"
    game_dir = root / "RENPY_GAME" / "game"

    try:
        per_lang, tags_by_lang, texts, stats, detail = scan_tl(base, a.chapter)
    except UnicodeDecodeError as exc:
        print("Ошибка: файл не является корректным UTF-8: %s" % exc, file=sys.stderr)
        return 1

    ja, ru = tags_by_lang.get("japanese", set()), tags_by_lang.get("russian", set())
    stats["tag_only_ja"] = len(ja - ru)
    stats["tag_only_ru"] = len(ru - ja)

    groups = []
    skipped = []
    plan_lines = []
    applied = None
    verify_detail = []

    if a.fix or a.apply:
        script_index, script_texts = ({}, {})
        if game_dir.is_dir():
            script_index, script_texts = scan_scripts(game_dir)
        groups, skipped = build_plan(per_lang, script_index, script_texts)
        plan_lines, n_mismatch = describe_groups(groups)
        if a.apply and groups:
            try:
                applied = apply_fix(groups, script_index, script_texts, texts, game_dir)
            except FixError as exc:
                print("Ошибка: %s. Файлы НЕ изменены." % exc, file=sys.stderr)
                return 1
            # Перепроверка: свежий скан tl + сверка правок в скриптах.
            per_lang2, _, texts2, stats2, detail2 = scan_tl(base, a.chapter)
            sindex2, stexts2 = scan_scripts(game_dir) if game_dir.is_dir() else ({}, {})
            for g in groups:
                old_n = len(g["script_occs"])
                edited = applied["edited_per_group"].get(g["idx"], 0)
                expected = max(0, old_n - edited)
                remaining = len(sindex2.get(g["body"], []))
                if remaining != expected:
                    stats2["dup_script_verify"] += 1
                    verify_detail.append("VERIFY #%d %s: ожидалось %d, осталось %d" % (g["idx"], body_id(g["body"]), expected, remaining))
            stats = stats2
            detail = detail2
        stats["dup_count_mismatch"] += n_mismatch

    total = sum(stats.values())
    for k in sorted(stats):
        print("check_tl_pair_integrity %s: %d" % (k, stats[k]))
    if plan_lines:
        print("\nПлан исправления дублей:")
        for ln in plan_lines:
            print(ln)
    for body in skipped:
        print("SKIP dup %s: тег не {#verN} -- требуется ручное решение" % body_id(body))
    if applied is not None:
        print("\nПрименено: tl-строк=%d, замен в скриптах=%d, файлов=%d" % (
            applied["tl_lines"], applied["script_spans"], applied["files"]))
    for ln in verify_detail:
        print(ln)
    if not (a.fix or a.apply) and any(v for k, v in stats.items() if k.startswith("duplicate_old_")):
        print("\nНайдены дубли old. Запустите с --fix (план) или --apply (исправить).")

    rep = root / "WORKFLOW" / "reports" / "check_tl_pair_integrity.md"
    rep.parent.mkdir(parents=True, exist_ok=True)
    status = "none"
    if groups:
        status = "applied" if applied is not None else "dry-run (%d групп)" % len(groups)
    elif skipped:
        status = "skipped (%d тел с чужими тегами)" % len(skipped)
    rep_lines = ["# TL pair integrity", "", "total=%d" % total, ""]
    rep_lines += detail
    if plan_lines or skipped or applied is not None:
        rep_lines += ["", "## Дубли old (автофикс)", "", "status: %s" % status, ""]
        rep_lines += plan_lines
        for body in skipped:
            rep_lines.append("SKIP %s: тег не {#verN} -- USER DECISION" % body_id(body))
        if verify_detail:
            rep_lines += ["", "## Проверка после применения", ""] + verify_detail
    rep.write_text("\n".join(rep_lines) + "\n", encoding="utf-8")

    print("RESULT: %s" % ("FINDINGS" if total else "OK"))
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())