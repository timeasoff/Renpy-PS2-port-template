---
name: project-checks
description: Автопроверки проекта: все проверки (`check_project`: E1…E10, W1…W6, I1 — формулировки по коду скрипта), исключения read-only (`tl/*/common.rpy`), как запускать и как читать отчёт автопроверки, плюс ручной чек-лист приёмки части и первичный чек-лист запуска. Применять после каждой записи файлов части, перед отчётом части и перед финальным завершением главы.
---

# project-checks — автопроверки и чек-листы приёмки

## 1. Запуск

```text
check_project                    # полный прогон + отчёт
check_project --chapter <N>      # проверить только главу <N> (I1)
check_project --no-report        # без записи отчёта
```

* Консоль выводит **только ASCII** (в cp1251-консоли) — детали и тексты строк
  всегда в отчёте автопроверки (UTF-8, перезаписывается при каждом запуске).
* Код возврата: `0` при `RESULT: OK`, `1` при `RESULT: ERRORS`.
* В консоль печатается сводка:
  `labels=N overlayK=N strings=N voices=N` / `errors=N warnings=N info=N` /
  `report: <отчёт автопроверки>` / `RESULT: OK|ERRORS`.

Опции нет фильтра по кодам: чтобы локализовать проблему, открой отчёт и найди
строку `E4 …`/`W1 …` — в ней есть файл и номер строки.

## 2. Отчёт автопроверки

Три секции: `## ERROR (n)`, `## WARNING (n)`, `## INFO (n)`; каждый пункт — строка
вида `E7 jump '<лейбл>' at <EN-скрипт части>:<строка> has no label`.

Полезные INFO-строки:

```text
speakers defined: N                      # сколько define … = Character( найдено
overlay K: max=N used=N next_free=N      # следующий свободный K для overlay_screen
voices: refs=N ogg=N missing=N            # либо … ogg check SKIPPED (audio not installed)
I1 ch<N>: strings=… source_talk=…         # прогресс против статистики источника
labels=… rpy=… strings(strict=…) tl_old=japanese:N,russian:M
```

⚠️ `ogg check SKIPPED` — проверка голосов **не выполнялась** (нет каталога голосов),
это не «пройдено».

**Область строгих проверок (ERROR):** только EN-скрипты частей; остальной
проект — предупреждения (W5); каталог дополнительных режимов (имя — по профилю
проекта, `reports/project_profile.md`) исключён целиком (у него свои файлы на
каждый язык); исключены также каталоги сохранений и кэша.

**Исключение read-only:** `tl/japanese/common.rpy` и `tl/russian/common.rpy`
взяты из документации Ren'Py — файлы помечены атрибутом `+R`, **не редактируются и не
проверяются**: их ключи участвуют в покрытии E4/E5, но E6/E8/W1 для них не выдаются
(см. `TL_READONLY_SUFFIXES` в коде).

## 3. Проверки (по коду автопроверки `check_project`)

### ERROR

| код | формулировка по коду скрипта | как чинить |
|---|---|---|
| **E1** | duplicate label names across scripts (`*.rpy`) | переименовать дубликат (в сообщении: имя и `файл:строка` для каждого вхождения) |
| **E2** | duplicate `from _call_overlay_screen_K` suffixes | дать вызову новый свободный `K` (см. INFO `next_free=`) |
| **E3** | `voice "..."` referencing a missing `.ogg` (skipped if audio not installed) | положить `.ogg` с точно таким именем либо исправить строку `voice` |
| **E4** | translatable string in a part without an entry in `tl/japanese` | добавить `old/new` в нужный бакет `tl/japanese/<bucket>.rpy` |
| **E5** | translatable string in a part without an entry in `tl/russian` | то же в `tl/russian/<bucket>.rpy` |
| **E6** | empty `new ""` in `tl` | заполнить перевод (пустой `new` запрещён) |
| **E7** | `jump` / `call` to a label that does not exist | создать лейбл или поправить цель; `call screen` не считается |
| **E8** | tl file declares a different language than its folder | в `tl/japanese/` должен быть `translate japanese strings:`, в `tl/russian/` — `translate russian strings:` |
| **E9** | invalid / duplicate rows in the image-id reference (битый `image_id`, дубль строки, нет файла при используемых заглушках) | генератор справочника id пересоберёт файл, сохранив заполненные `filename`/`notes`; дубли строк — убрать руками |
| **E10** | placeholder `id(K)` in a script that is not in the image-id reference | id выдуман/опечатан → сверить с `[BG … image=+K]` в JA-источнике и добавить строку генератором |

Как скрипт находит строки (важно для диагностики): кандидатами считаются
`<ident> "текст"` (диалог, если `ident` объявлен через `define … = Character(`),
`"текст":` в `menu:`, голая строка `"текст"` (нарратив), `"text": "…"` (пункт
`*_choice`), второй аргумент `call overlay_screen(…, "текст"…)`, `_("текст")`.
Кавычки внутри строк считаются по `\"`, поэтому **многострочная реплика без
экранирования даёт W3**.

### WARNING

| код | формулировка по коду скрипта | что делать |
|---|---|---|
| **W1** | `old` keys in tl with no matching script string (stale / mismatched `old`) | обычно опечатка в `old` или строка сценария уже изменена → сверить дословно |
| **W2** | `.ogg` files referenced by nobody | брак: удалить/переименовать либо добавить строку `voice` |
| **W3** | unbalanced quote on a script line (possible multi-line dialogue) | реплика должна быть в одной строке (переносы JA склеиваются в `tl`) |
| **W4** | unknown speaker identifier in a part (character has no `define`) | завести `define <code> = Character(…)` (скилл `voice-workflow` §4.3) |
| **W5** | translatable string OUTSIDE parts without tl entry (UI/screens) | добавить `old/new`, если строка действительно должна переводиться |
| **W6** | placeholder `id(K)` whose id IS mapped (replacement is pending) | имя уже заполнено в справочнике → утилита подстановки имён (`--apply`) |

### INFO

| код | формулировка по коду скрипта |
|---|---|
| **I1** | chapter string counts vs talk counts in the source statistics (`chapter_stats`) |

Логика I1: для части берётся число переводимых строк, а источник — `talk`
соответствующей главы JA-источника (соответствие «проектная глава ↔ глава
источника» фиксируется профилем проекта (`reports/project_profile.md`), номер не
выводится молча из числового суффикса).

* `strings > talk` → **WARNING** `I1 ch<N>: X script strings > Y source talk`
  (строк больше, чем реплик в каноне — почти всегда лишнее);
* `strings == talk` → INFO без пометки;
* `strings < talk` → INFO `(gap expected)` — норма в процессе работы;
* глава не начата (`strings = 0`) → INFO `not started (source talk=…)`.

Дополнительно печатается строка без кода — сводка по справочнику картинок:

```text
image map: ids=N named=N open=N | placeholders=N in N file(s)
```

`named` — сколько id уже сопоставлено (колонка `filename`), `open` — сколько ждёт
заполнения человеком, `placeholders` — сколько заглушек `id(K)` сейчас в `.rpy`.

## 4. Ручной чек-лист приёмки части

Закрытым считается part, по которому выполнены **все** пункты и написан отчёт
части.

- [ ] Каждая реплика JA-источника есть в EN-скрипте части **в том же порядке**
      (I1: счётчик строк совпадает с `talk` для главы).
- [ ] Каждый `[BG stage …]` / `[EVENT_CG …]` / блок `[SPRITE …]` порождает
      `*_fx`/`show_sprites`.
- [ ] Каждый `[BGM play=+K]` → `t{K-1}`; ни один `t*` не взят «на глазок».
- [ ] Каждый `→ next scene` / `【…】` → конкретный `jump`/`menu`/`*_choice`; дыр в графе нет.
- [ ] Каждый `【好感度】X N` → `update_sympathy(N, char_key="<key>")`.
- [ ] `voice "…"` → существующий `.ogg` в каталоге голосов; использованные строки
      таблицы транскрипций удалены/помечены; лишних ссылок нет (E3/W2).
- [ ] Для каждой новой реплики есть пара `voice_name,voice_id` в манифесте голосов;
      финальный прогон голосов выполнен **до** автопроверки проекта:
      конвертер аудио (`convert --apply`), затем подкоманда `check` → `RESULT: OK`
      (отчёты конвертации и проверки голосов).
- [ ] Незарегистрированные сущности вынесены в отчёт части отдельным разделом:
      персонаж без `define` (зарегистрированного на этом же шаге — всё равно
      указать), фон/CG без строки в справочнике id, BGM/SE без файла или без
      имени (`t{K-1}`, `id(K)`).
- [ ] У каждой новой EN-строки есть `old/new` **и** в `tl/japanese`, **и** в
      `tl/russian` (в правильном бакете), `old` дословно совпадает со строкой сценария.
- [ ] JA-`new` дословно из источника, переносы строк склеены, мысли в `（ ）`.
- [ ] Все `K` в `from _call_overlay_screen_K` уникальны; все `label` уникальны.
- [ ] Нижняя часть последней части главы — переход к следующему режиму/сцене по
      соглашению проекта.
- [ ] Автопроверка проекта (`check_project`) → `RESULT: OK`.
- [ ] Проект компилируется/запускается; в японском и русском режимах текст не
      «улетает» в EN.
- [ ] Отчёт части написан; PROVISIONAL/??? — в журнале решений.

## 5. Первичный чек-лист запуска (перед началом работы над главой)

- [ ] `AGENTS.md` и скиллы по `AGENTS.md` §7 прочитаны.
- [ ] `dictionary.md`, `addresses.md` перечитаны перед главой.
- [ ] Источник главы прочитан целиком (JA-источник), точные аргументы —
      в расшифрованных событиях (`events_full`).
- [ ] Часть определена алгоритмом резки (скилл `ps2-source`); имена файлов/лейблов
      детерминированы.
- [ ] Справочники под рукой: таблица соответствий PS2 → Ren'Py, справочник
      `image id → имя`.
- [ ] Автопроверка проекта (`check_project`) прогнана до начала работы (базовое
      состояние зафиксировано в отчёте автопроверки).
- [ ] Журнал решений открыт для записи PROVISIONAL/???.

## 6. Рекомендуемый ритм

```text
запись части  →  конвертер аудио check/convert --apply (финальный этап голосов)
              →  автопроверка проекта  →  разбор ERROR/WARNING
              →  отчёт части   →  запись решений в журнал решений
перед финалом главы → прогон ещё раз → RESULT: OK + I1-счётчик сходится с talk
```

Ошибки сканера — только **evidence**: каждая находка проходит полный жизненный цикл
сигнала (`DETECT → … → RECORD`) с classification/disposition — см. `project-constraints`.
