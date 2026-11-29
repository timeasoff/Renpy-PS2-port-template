# Извлечение канона ZnT2 — методология

**Игра:** ゼロの使い魔 夢魔が紡ぐ夜風の幻想曲, PS2 **SLPS-25830** (проектная папка `ZnT2`).
**Эталон `ZnT1` к этой игре НЕ применяется** — здесь другой движок, другой формат
скриптов и другая нумерация; числа и правила первой игры в этом документе не используются.

**Вход:** `SOURCE/sceneid/SCENE_ID.BIN_00000000.BIN` … `...00000774.BIN` — 775 записей.
**Выход:** `SOURCE/scripts/` (775 файлов), `SOURCE/chapters/` (43 файла),
`SOURCE/events_full/` (43 файла), `all_dialogues.txt`, `chapter_map.txt`,
`chapter_stats.json`, `README.txt`, `_diagnostics/`.
**Инструменты:** `TOOLS/znt2/disasm_scene.py`, `TOOLS/znt2/build_ps2_source.py`,
`TOOLS/znt2/verify_extraction.py` (+ `riqs_recover.py` и журнал гипотез `h01_* … h23_*`).
**Отчёты:** `WORKFLOW/reports/extraction/verify.md`, `re_header.md`, `vm_symbols.md`, `disasm_stats.json`.

---

## 0. Итог одной строкой

Из 775 записей `SCENE_ID.BIN` восстановлены все 775 скомпилированных Squirrel-closure
(деинтерливинг + RIQS-парсер), разобраны на **345 841 событие**, из них **54 565 реплик с
голосом** сгруппированы в **42 именованные главы + системную**; валидация — `ALL CHECKS PASSED (12/12)`.

---

## 1. Что represents запись `SCENE_ID.BIN_*`

Каждая запись — **скомпилированный байткод Squirrel 2.1.x**, а не CP932-исходник:
`talk(`/`set(` = 0 совпадений, CP932-строк в «сыром» виде нет. 773 записи начинаются с
`FA 00 …`, 2 — с `FA FA RIQS`. Деинтерливинг по правилу ZnT1 напрямую не давал текста.

Причина `FA 00`: поток RIQS начинается с `FA FA 52 49 51 53 01 00 00 00` (`FA FA "RIQS" u32(1)`).
Если разрезать его на `k` contiguous-кусков и читать round-robin по столбцам, первые байты
становятся `FA 00 00 74` (k=8) или `FA 00 43 xx` (k=16). Шифрования и сжатия сверх этого нет.

Единый протокол восстановления — **фактор деинтерлинга `k`**:

| k | записей | первый байт | действие |
|---|---|---|---|
| 8 | 631 | `FA 00 00 74` | деинтерливить по 8 кускам |
| 16 | 142 | `FA 00 43 xx` | деинтерливить по 16 кускам |
| 1 | 2 | `FA FA RIQS` | уже RIQS, не трогать |

Деинтерливинг (совпадает с `BinExtractor.Decrypt` и правилом ZnT1 «остаток в последний кусок»):

```python
def deinterleave(d, k):
    n = len(d); nsteps = n // k; loop = nsteps * k
    out = bytearray()
    for i in range(nsteps):
        for j in range(i, loop, nsteps):
            out.append(d[j])
    out.extend(d[loop:])
    return bytes(out)
```

Правило: если запись уже начинается с `FA FA RIQS` → k=1; иначе k=8, затем k=16;
принимать только результат, начинающийся с `FA FA RIQS`. 775/775 восстановлены, 0 ошибок.

---

## 2. Формат RIQS (Squirrel 2.1.x), подтверждён на всех 775 записях

* Разделитель секций `TRAP` = `PART` (reverse), хвост `LIAT` = `TAIL`.
* Прототип функции: `TRAP`, строка-имя исходника, строка-имя функции, `TRAP`,
  7 × u32 (`nliterals, nparameters, noutervalues, nlocalvarinfos, nlineinfos,
  ninstructions, nfunctions`), `TRAP`, литералы, `TRAP …`, `TRAP`, инструкции, `TRAP`.
* Объект-строка: тег `10 00 00 08` (u32 LE `0x08000010`), u32 длина, CP932-байты.
  `、` = `81 5C` — декодируется **парами байт**, `0x5C` не экранирование.
* Инструкция — 8 байт: `u32 operand (LE) | u8 opcode | u8 arg1 | u8 arg2 | u8 line`.
  - `LOAD (0x01)` — operand = индекс строкового литерала (ключ поля);
  - `DLOAD (0x04)` — operand = индекс литерала-ключа, `line` (arg3) = индекс литерала-значения;
  - `LOADINT (0x02)` — operand = целое immediate (идентификатор голоса);
  - `CLOSE (0x3C)` — завершение пары «ключ = значение».

  Имена opcode сверены с `CjangCjengh/ZeroTsukaiData/NutParser/NutParser.cs`
  (дизассемблер RIQS для той же серии игр) и описанием формата Squirrel 2.1.2 в
  `srpopty.github.io/2023/06/12/…`. Каждое поле подтверждено на 2–3 файлах
  (`WORKFLOW/reports/extraction/h03_sys35_hex.txt`, `h15_literal_table.txt`, `h17_lit342.txt`, `h21_voice_ctx.txt`).

---

## 3. От байткода к событиям

Скрипт сцены — функция, возвращающая **массив словарей**; каждый словарь содержит `tagname`.
`ScenePlayer.run()` (`system_00000027.txt`) берёт `lines[cur++]` и диспетчеризует
`handlers[elm.tagname]`. Реестр обработчиков — `getHandlers()` там же; полный список в
`WORKFLOW/reports/extraction/vm_symbols.md`.

В отличие от ZnT1, **нет вызовов `talk(name, disp, text, voice)`**. Одна реплика =
два события:

```
{tagname="dispname", name=..., disp=..., voice=<N>}
{tagname="ch", text="...", r="..."}
```

Мысли — текст `ch` в `（ ）`; многострочные мысли разбиты на несколько `ch` подряд.
Голос берётся из ближайшего поля `voice` (28 947 событий с полем `voice` — см. контрольные числа).
Правило группировки: поля накапливаются, событие закрывается полем `tagname`.

---

## 4. Выходные файлы

```
SOURCE/converted_resourses/scripts/SCENE_NNNN.txt           775 файлов, read-only канон
SOURCE/converted_resourses/chapters/chapter_NN_<имя>.txt    43 файла: 42 по title() + системная
SOURCE/converted_resourses/events_full/chapter_NN_<имя>.txt все события с сырыми аргументами
SOURCE/converted_resourses/all_dialogues.txt                все реплики с [voice N]
SOURCE/converted_resourses/chapter_map.txt                  глава → диапазон сцен
SOURCE/converted_resourses/chapter_stats.json               счётчики
SOURCE/converted_resourses/README.txt                       описание форматов
SOURCE/converted_resourses/_diagnostics/chapter_grouping.txt
```

Главы определены по **первому `title()` в каждой сцене**: 748 title-событий, 42 уникальных
заголовка (диапазоны сцен пересекаются — ветки/события), плюс сцены без заголовка →
`chapter_00_システム`. Это `PROVISIONAL`-группировка: точный граф переходов — Stage 3.

---

## 5. Контрольные числа

| Величина | Значение |
|---|---|
| записей `SCENE_ID.BIN` | 775 |
| k=8 / k=16 / k=1 | 631 / 142 / 2 |
| RIQS-потоков с `FA FA RIQS` | 775 |
| событий всего | 345 841 |
| реплик с текстом в `scripts/` | 56 432 |
| реплик в `all_dialogues.txt` (= `chapters/`) | 54 565 |
| событий с полем `voice` | 28 947 |
| `[voice N]` диапазон | 0…28852 (= 28 853 слота VOICE_ID.HD) |
| уникальных `title()` | 42 |
| файлов `chapters/` = `events_full/` | 43 |
| символов U+FFFD | 0 |
| `verify_extraction.py` | `ALL CHECKS PASSED (12/12)` |

Расхождение 56 432 ↔ 54 565 — не потеря текста: 56 432 считает все `ch`-события с `text`,
а 54 565 — строки с явным `[voice N]` в читаемом потоке (1 867 событий без привязки голоса
остались в `events_full/`). Обе цифры воспроизводимы.

---

## 6. Воспроизведение (три команды)

```powershell
cd D:\gameMake\ZnT-1\ZnT2
python TOOLS\znt2\disasm_scene.py        # 775 scripts, disasm_stats.json, errors=0
python TOOLS\znt2\build_ps2_source.py    # chapters/, events_full/, all_dialogues.txt, …
python TOOLS\znt2\verify_extraction.py   # WORKFLOW/reports/extraction/verify.md -> 12/12
```

Опционально: `python TOOLS\znt2\riqs_recover.py` пишет сырые RIQS-потоки в
`WORKFLOW/reports/extraction/riqs_recovered/` для ручной проверки. Журнал опробованных гипотез —
`WORKFLOW/reports/extraction/re_header.md` (H01…H23, READY/REJECTED + причина).

---

## 7. Подводные камни

1. PowerShell здесь cp1251: японский в консоль печатать нельзя (ookup `????` — не повреждение файла).
   Читать UTF-8 инструментом `read`; `python -c "..."` не использовать — только `.py`-файлы.
2. `0x5C` внутри CP932 (`、` = `81 5C`) — не escape; декодировать парами байт.
3. `SOURCE/` и строки `new` в `tl/japanese/` — канон, не редактируются никогда.
4. Внешние исходники использовались только как спецификация формата; текст игры 1
   **не подставлялся** в канон ZnT2.


---

## Куда класть распакованные ресурсы

Любые ресурсы, извлечённые из образа игры — аудио (`STV`, `WAV`, `BGM`,
`SE`, голоса), картинки (`PNG`, `TM2`), оригинальные архивы (`.BIN`, `.HD`),
исполняемый файл и утилиты распаковки — складываются **только в
`SOURCE/`**. Это канон: файлы не редактируются, не переносятся в
`RENPY_GAME/game/`, не попадают в папки переводов и не остаются в корне проекта.
Производные файлы (`*.ogg`, `*.webp`) создаются из них в `RENPY_GAME/game/`
и в git не коммитятся.
