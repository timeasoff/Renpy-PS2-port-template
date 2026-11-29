# AGENTS.md

Что делает агент: **порт сценария PS2-версии визуальной новеллы в Ren'Py + перевод на английский и русский +
разработка/поддержка игры** (скрипты, механика, UI). Это единая инструкция для этой работы.

* Источник текста (канон JA), оригиналы ресурсов PS2 (картинки, голоса, BGM): `SOURCE/` — файлы PS2 в том числе расшифрованные.
* Скиллы: `.agents/skills/` — детальные инструкции по шагам; этот файл — общий слой.

---

## 1. Языки и приоритет источников

```text
JA = authoritative source of truth   (канон смысла; SOURCE/converted_resourses/chapters/*.txt)
EN = base language of the remaster   (база сценария; ПИШЕМ МЫ из JA, готового EN нет)
RU = translation                     (перевод; ПИШЕМ МЫ из JA, опираясь на принятую EN-базу)
```

Готового английского перевода в источнике **нет**. EN — не «эталонный чужой перевод», а
наш собственный текст, лежащий прямо в сценарии (`RENPY_GAME/game/chapters/**/script-*.rpy`).

* смысл проверяется по парам **JA → EN** и **JA → RU**;
* **JA > EN** и **JA > RU** при любом конфликте; расхождение EN ↔ RU не решается молча:
  обе формы проходят по JA, но трактуют по-разному → флаг `RECONCILE` в журнал;
  одна из форм по JA неверна → правится эта форма;
* EN допустимо использовать как **уже принятую интерпретацию** при проверке RU, но
  совпадение RU с EN само по себе не доказательство — доказательство JA;
* ни EN, ни RU никогда не являются доказательством исходного смысла (в том числе текст,
  написанный этой же сессией);
* **JA-текст не редактируется**: `SOURCE/` и существующие `new` в
  `RENPY_GAME/game/tl/japanese/` — оригинал/канон; любое расхождение фиксируется флагом в журнал,
  правка JA — только по явному решению пользователя (`AGENTS.md` §5).

### Области авторитета

| Область | Источник истины |
|---|---|
| Смысл реплики, модальность, причины, связи | **JA** (`SOURCE/converted_resourses/chapters/*.txt`; точные аргументы — `SOURCE/converted_resourses/events_full/*.txt`) |
| Канон имён, названий, терминов, заклинаний | **`TRANSLATION/dictionary.md`** |
| Форма обращений к персонажам | **`TRANSLATION/addresses.md`** |
| Механика, именование, цепочки `jump`, сигнатуры API | скилл `renpy-remaster-api` |
| Правила перевода (3 варианта, «-сан», троеточие, кавычки) | **`RENPY_GAME/game/PROMTS.md`** + скилл `tl-en-ru` |
| Русская грамматика, стиль, оформление | скиллы `russian-*`, `russian-prose-rules` |

Словари — не механический `find → replace`: правило раскрывают скиллы
`terminology-dictionary` (каноническая **идентичность** термина) и `forms-of-address`
(форма **уже установленного** обращения; новое обращение из воздуха не создаётся).

---

## 2. Источники: что и где лежит

```text
Novel_Draft/
  SOURCE/                       всё, извлечённое из образа игры (read-only канон)
    original_resources/         исходные .BIN/.HD, исполняемый файл, decompile_soft/
    converted_resourses/        декомпилированные скрипты и конвертированные медиа
      chapters/                 JA-канон реплик + события
      events_full/              все вызовы с сырыми аргументами
      scripts/                  сырые декомпилированные сцены
      voices_wav/               декодированные голоса (в git не коммитятся)
    SOURCE/unused_resourses/  ресурсы, не использованные в игре
  TRANSLATION/                  dictionary.md, addresses.md
  WORKFLOW/                     playbook, EXTRACTION_METHOD, PLAN
    WORKFLOW/references/                 сгенерированные таблицы/справочники
    WORKFLOW/reports/                    отчёты, журнал, статус перевода
    prompts/                    промпты субагентов
  RENPY_GAME/game/              Ren'Py-проект (EN-база + old/new в tl/)
  TOOLS/                        проверки и конвертеры
  .agents/skills/               инструкции скиллов
  .tmp/                         только временные файлы (не коммитятся)
```


**Грамматика `chapters/*.txt` и `events_full/*.txt`** (многострочные реплики, `：`,
`[voice N]`, скобочные события, две сигнатуры `talk()`, CP932-подвохи), **таблица глав** и
**порядок обхода** — скилл **`ps2-source`**. Краткая карта событий PS2 → Ren'Py —
`WORKFLOW/references/ps2_to_renpy.csv` (скилл `renpy-remaster-api`).

**Схема рутов и развилок всей игры — `WORKFLOW/references/routes.md`**: где какие развилки, при
каких условиях и значениях симпатии, выбор маршрута (рут 1–6), экстра-события от шкалы
(§§1–4 — механика и реестр условий, §5 — развилки портированных глав, §§6–7 — инвентарь
по источнику для непортированных, §8 — открытые вопросы). **Агент обязан сверять с ним
развилки портируемой/проверяемой части** (скилл `renpy-remaster-api`); файл производный:
при изменении развилок он обновляется той же порцией.

**Канон-таблица симпатий — `WORKFLOW/references/sympathy_canon.csv`**: все 272 события
`【好感度】`/`like()` канона (главы источника 02–06 = проектные 1–5) с колонками
`scene, char_key, value, branch_kind, menu_owner_scene, choice_text, source_line,
events_full_line` — источник истины «что по коду» для значений `update_sympathy`
(глава 1 в порте от канона расходится — `routes.md` §1.3/§1.5, вопрос открыт).

**Соответствие глав: проектная папка/лейбл `N` = источник `chapter_{N+1}`**
(пролог = `chapter_01` = папка `0`; глава 1 = `chapter_02` = папка `1`; …).

| проект | источник | реплик | состояние |
|---|---|---|---|
| `chapters/0/` | `chapter_01_プロローグ` | 15 | ✅ эталон-пролог (1 часть) |
| `chapters/1/` (10 частей) | `chapter_02_ゼロのルイズ` | 1244 | ✅ **главный эталон** |
| `chapters/2/` | `chapter_03` | 1382 | 🔨 часть 1 портирована (`script-ch2_1.rpy`) |
| `chapters/3/` … `chapters/8/` | `chapter_04` … `chapter_09` | 1078, 1072, 1470, 431, 336, 378 | ⬜ папки есть, пусто |
| `chapters/9/` … `chapters/28/` | `chapter_10` … `chapter_29` | 10 022 суммарно | ⬜ папки созданы |
| `chapters/extra/` | `chapter_90`, `chapter_91` (тундэре/дэре, сцены 1533–1860) | 2189 | ⚠️ частично (`sp_l1.rpy`) |

**Эталоны, на которые ориентируемся (полный список):** `chapters/0/` (структура пролога,
титульные карточки `overlay_screen("…")` / `overlay_screen(None, …)` → `scene black`, голоса
`ch0_*`, `_call_overlay_screen_1..3`) и `chapters/1/` — **главный эталон**: цепочка `jump`,
имена лейблов/локаций, `voice`/`*_fx`/`show_sprites`/`update_sympathy`/`menu`+`*_choice`,
бакеты `tl`, нумерация `ch1_*` / `ch1.<M>_*`. Текущая граница работы —
`chapters/2/script-ch2_1.rpy` (сверяется с эталоном, но сам эталоном не является); главы
`3`…`28` пусты, ориентиров в них нет.

`chapter_00` (система/меню движка) **не портируется**: там меню главного меню и
`zero_route`-переходы, которые в ремастере заменяет `chapters/attention.rpy` + `remark`.

---

## 3. Единица работы

**Единица итерации — часть главы: файл `RENPY_GAME/game/chapters/<N>/script-ch<N>_<M>.rpy`.**

* глава режется на части `script-ch<N>_1.rpy`, `script-ch<N>_2.rpy`, … по алгоритму ниже;
  глава 1 уже разрезана (10 частей) и **не перерезается**;
* каждая часть правится **тройкой файлов** синхронно:

```text
RENPY_GAME/game/chapters/<N>/script-ch<N>_<M>.rpy   ← EN-текст, voice, *_fx, menu, jump (база)
RENPY_GAME/game/tl/japanese/<bucket>.rpy            ← translate japanese strings: old "EN" / new "JA"
RENPY_GAME/game/tl/russian/<bucket>.rpy             ← translate russian strings:  old "EN" / new "RU"
```

* именование: лейблы `ch<N>` (часть 1), `ch<N>_2`, `ch<N>_3`, …; локации внутри части —
  `<loc>_ch<N>_<M>`; конец части — `jump ch<N>_<M+1>`; конец главы — `jump attention`;
  голоса — `ch<N>_<spk>_<NNN>.ogg` (часть 1) / `ch<N>.<M>_<spk>_<NNN>.ogg` (части 2+),
  нумерация по говорящему с `001`;
* `call overlay_screen(...) from _call_overlay_screen_K` — **`K` уникален во всём
  проекте** (сейчас заняты 1…6, следующий свободный — 7).

Завершённой считается часть, по которой закрыты все пункты `project-checks` и написан
отчёт `WORKFLOW/reports/ch<N>/<part>.md`.

### Резка главы на части (детерминированный алгоритм)

Ориентир — глава 1: 10 частей / 1244 реплики / 1154 голосовых ≈ **115 голосовых на часть**.

1. Прочитать **всю** главу `SOURCE/converted_resourses/chapters/chapter_NN_*.txt` целиком — это границы
   главы. Строка `extra scenes: …` границей главы не является: такие сцены живут **в той же
   части**, где встретились, своим лейблом внутри неё (пример — `date_*_1` в
   `script-ch1_10.rpy`).
2. Накапливать счётчик `[voice N]`; целевой размер части — **115 ± 25** (90…140).
3. Резать только на **сильной границе**, в порядке приоритета:
   * `→ next scene N` (безусловный переход) — сильнейшая граница;
   * смена локации: `[BG stage image=…]` после завершённого блока реплик;
   * конец ветки `【移動】` / `【選択肢】` / `【デート】` (не середина ветки).
4. Окно: резать при накопленных **≥ 90** голосовых; приоритет — первая сильная граница
   после **115**; если к **140** сильной границы нет — резать по ближайшей слабой
   (смена фона); раньше 90 не резать.
5. Уже разрезанные главы не перерезаются.

---

## 4. Порядок работы над частью

1. Прочитать главу в `SOURCE/converted_resourses/chapters/` целиком, затем `SOURCE/converted_resourses/events_full/` той же
   главы (точные `set/next/selectItem/dateItem`).
2. Определить структуру: локации, `→ next`, ветки, уводящие в `extra scenes:`.
3. Разрезать на части алгоритмом §3, назначить лейблы, связать `jump`.
4. Портировать по порядку: `*_fx` → `voice` → реплика (EN) → `menu`/`*_choice` → `jump`,
   параллельно дописывая `old/new` в оба `tl/`.
5. Портировать голоса по скиллу `voice-workflow`: `[voice N]` → id → строка
   `voice "…"` → строка `voice_name,voice_id` в `WORKFLOW/references/voice_id_map.csv`.
   Дорожки уже лежат в `SOURCE/converted_resourses/voices_wav/`; путь `.STV → wav` — только если id нет в
   `SOURCE/converted_resourses/voices_wav`.
   **Финальный этап части** (реплики готовы, пары имя↔id проставлены): подключить
   `.ogg` конвертером — `python TOOLS/media/audio_converter.py convert --apply`
   (отчёт `WORKFLOW/reports/voice_convert.md`; сверка без записи — подкоманда `check`,
   `WORKFLOW/reports/voice_check.md`). Только после этого шаг 7: `check_project.py` иначе
   даст E3 «voice без ogg».
6. Перевод: EN-база — в сценарий, JA/RU — в `tl` (скилл `tl-en-ru`, правила `RENPY_GAME/game/PROMTS.md`).
7. Прогнать `python TOOLS/check_project.py` и закрыть чек-лист `project-checks`.
8. Написать отчёт `WORKFLOW/reports/ch<N>/<part>.md`; решения/сомнения — в `WORKFLOW/reports/log.md`.

**Задача свободной формы** («проверка главы 3 целиком», «проверка чанков 3_2 и 3_5»,
«продолжи перевод главы 4», комбинированные запросы) выполняется через скилл
`task-orchestrator`: ведущий агент декомпозирует задачу на подзадачи и ведёт их на
доске `WORKFLOW/reports/task_board.json` (`python TOOLS/task_board.py status` — первый шаг
любой сессии), субагентов запускает промптами `agent_workflow.py --out`. Готовность
подзадачи определяется по диску (result-маркер субагента), а не по словам;
обрыв связи со субагентом восстанавливается командой `check` (продолжение той же
сессии по `sessionID`). Порядок работы над частью ниже остаётся рабочим процессом
каждого субагента.

**Очередность порции для git:** `script-ch<N>_<M>.rpy` + `tl/japanese/*` + `tl/russian/*` +
`WORKFLOW/reports/*` — один коммит = одна порция (см. «Git» ниже).

---

## 5. Правила работы

* **Первичная проверка среды — подготовительный этап, а не отдельная фаза.** Получив
  задание «перевести/портировать главу N», агент в ТОМ ЖЕ запуске проходит
  `ANALYSIS → CLASSIFICATION → PROVISIONAL RESOLUTION → EXECUTION` и начинает первую
  часть. Спрашивать «начинать ли?», возвращать только план или завершаться после
  подготовки — запрещено.
* **Единица записи — файлы проекта** (`*.rpy`, `tl/*`, `WORKFLOW/reports/*`): пиши их инструментом
  записи и проверяй прочтением. Промежуточных `output/`, `translates/`, `merged/` здесь
  **нет** — не создавай их по привычке.
* **Канал передачи текста.** Кириллицу/японский **не** передавай в аргументах командной
  строки и через конвейеры shell — канал искажает символы. Порядок: напиши текст в UTF-8
  файл инструментом записи → команде передавай только **путь**. После записи прочитай
  файл: не должно быть подмены букв и `?` вместо символов.
* **Кодировка.** PowerShell здесь cp1251: **не печатай** японский/русский в консоль.
  `python -c "…"` с кавычками/переносами ломается — создавай `.py`-файл и запускай
  (готовые утилиты — `TOOLS/`).
* **Японский текст не правится НИКОГДА (запрет, решение пользователя 2026-10-16).**
  JA — канон и оригинал: ни `SOURCE/`, ни существующие строки `new` в
  `RENPY_GAME/game/tl/japanese/*.rpy` не редактируются «в исправление», ни агентом, ни скриптом,
  ни автофиксом. Расхождение JA-tl с каноном источника (флаг `MISMATCH_JA` из
  `TOOLS/ch3_align.py` и подобные) — сигнал в `WORKFLOW/reports/log.md` (`RECONCILE`/`???`),
  **не** основание править японскую строку; правка JA допускается только по явному
  решению пользователя. EN и RU правятся по JA свободно.
* **Все отклонения от источника фиксируются** в `WORKFLOW/reports/log.md` (удаления, сокращения,
  расхождения JA ↔ EN ↔ RU, сомнения). **Молча ничего не удаляется.**
* **Места, требующие решения человека,** — пометка `???` в отчёте части + запись в журнал.
* **Незарегистрированные сущности называются вслух.** Встретился персонаж без `define`
  в `RENPY_GAME/game/characters.rpy`, фон/CG без строки в `WORKFLOW/references/image_id_map.csv`, BGM/SE
  без файла или без правила именования (`t{K-1}`, заглушка `id(K)`) — это значит
  **«файла нет / не зарегистрировано»**: отдельный раздел в отчёте части (и запись
  в `WORKFLOW/reports/log.md`, если решение отложено). Говорящего можно зарегистрировать
  (`voice-workflow` §4.3), но в отчёте он всё равно обязан быть указан; фон/звук —
  не подгонять «на глазок», а отметить и зафиксировать PROVISIONAL/???.
* **Термины — только по `TRANSLATION/dictionary.md`, обращения — по `TRANSLATION/addresses.md`.** Словарная запись —
  каноническое лексическое соответствие, а не механическая замена (скилл
  `terminology-dictionary`).
* **Не выдумывай JA-доказательство.** Утверждение «в JA сказано X» требует реального X в
  доступном JA-контексте. Нет точной опоры → «JA прямо этого не подтверждает», пометка
  `???`, запись в журнал.
* **Модальность неприкосновенна.** Вопрос, сомнение, предположение, возможность,
  необходимость, категоричность, степень эмоции не усиливаются и не ослабляются ради
  «естественности».
* **Предпочтение редактора ≠ доказательство ошибки.** Грамматически корректная формулировка,
  сохраняющая смысл по JA и соблюдающая обязательные правила оформления, остаётся.
  Leave-Unchanged Accuracy важнее количества правок; **ноль правок — допустимый итог**.
* **Обратный перевод — диагностический инструмент**, не арбитр над JA: ловит смену
  субъекта/числа/роли и смысловой сдвиг, но по нему нельзя «исправлять» корректный текст.
* **Существующее не переписывается без нужды.** Работа — добавлением: новые главы/строки,
  новые вызовы, новые записи справочников. Архитектурные правки работающего кода — только
  если без них нельзя продолжить, и с записью в журнал.

### Жизненный цикл любого сигнала (обязателен)

Любой сигнал (сканер, скилл, подозрение, ручная находка) проходит:

```text
DETECT → INVESTIGATE → COMPARE → CLASSIFY → DECIDE → EDIT → RECHECK → RECORD
```

**Ни один scanner, pattern, regex или heuristic не разрешает правку сам по себе** —
обнаружение означает только «здесь требуется проверка», а не «это ошибка».

**Classification** (характеристика места): `ERROR` / `WARNING` / `CANDIDATE` / `PASS`.
**Disposition** (судьба кандидата): `FIXED` / `FALSE POSITIVE` / `PRESERVED — FUNCTIONAL`
/ `PRESERVED — JA` / `PRESERVED — CHARACTER VOICE` / `ACCEPTABLE ADAPTATION` /
`USER DECISION` / `???`.
Кандидат, дошедший до решения, обязан получить **оба** значения; формат
«находка → исправлено» без classification/investigation/disposition запрещён. Объединение
нескольких кандидатов — только с явным перечислением всех объединённых. Отчёты различают
detection ≠ classification ≠ investigation ≠ disposition (скилл `russian-style-audit`,
«Отчёты: обнаружение ≠ решение»).

### Неопределённость: UNCERTAINTY ≠ STOP

Неоднозначность сначала классифицируется по масштабу, а не останавливает работу.

* 🟢 **Локальная** (один термин, фраза, название) — не блокирует: исследуй
  JA → `TRANSLATION/dictionary.md`/`TRANSLATION/addresses.md` → контекст → этимологию, выбери обоснованную форму,
  пометь `PROVISIONAL`, запиши в журнал, **продолжи**.
* 🟡 **Средняя** (влияет на несколько последующих мест) — не блокирует при traceability:
  временное решение + `PROVISIONAL` + перечень мест использования + продолжение.
* 🔴 **Блокирующая** — только если без решения невозможно корректно продолжить перевод,
  есть риск массового распространения неверного решения или вопрос меняет утверждённый
  канон. Блокируй **минимально возможный участок**, а не всю главу.
* **PROVISIONAL ≠ CANONICAL**: неподтверждённая форма не записывается в `TRANSLATION/dictionary.md`
  как канон (только с явной пометкой `PROVISIONAL`); путь —
  `PROVISIONAL → USER CONFIRMED → CANONICAL` либо `PROVISIONAL → REJECTED → заменить все
  места использования`. Каждый новый PROVISIONAL-термин указывается в отчёте части.
* **PROVISIONAL ≠ WAIT**: подтверждения не ждут. Отложенные пользователем вопросы —
  статус `OPEN`/`DEFERRED` в `WORKFLOW/reports/log.md`, не считаются решёнными и разбираются
  отдельным проходом после главы.

### Git: коммит готовой работы — немедленно; `git clean` и удаления — запрещены

**Единое правило приоритетом над всеми локальными инструкциями.** Ни один скилл, скрипт,
подагент или механизм не могут его отменить. История: агент выполнил `git clean -fdx`
и уничтожил незакоммиченные главы и медиа (2026-10-13) — этот раздел появился как реакция.

* **Завершённая часть коммитится сразу**, как только прошли проверки
  (`check_project.py`, канон-сверки) и написан отчёт части. Отдельное разрешение
  пользователя на такой коммит **не требуется**: сообщение и состав коммита
  сообщаются пользователю в ответе. «Грязный» WIP-коммит всегда лучше потери работы.
  Завершённая работа, лежащая только на диске, = работа, которой не существует.
* **`git clean` — ЗАПРЕЩЁН в любой форме** (`-fdx`, `-fd`, `-f`, без флагов).
  Заблокирован технически: deny-правило в `opencode.jsonc` (permissions) —
  OpenCode не выполнит `git clean` ни для какого агента; одобрением
  пользователя его отменить нельзя. Git alias для этого **не работает**
  (git не даёт alias перекрыть встроенную команду) — не полагаться.
* **Медиа вынесены за пределы рабочего дерева**: `RENPY_GAME/game/audio`, `RENPY_GAME/game/images`,
  `RENPY_GAME/game/gui`, `RENPY_GAME/game/video`, `wav_files` — junction'ы на `D:\gameMake\ZnT-1\ZnT1_MEDIA\`.
  Реальные файлы вне репозитория, поэтому даже выполненное `git clean`
  физически не может их достать (сломается только junction — восстанавливается
  `TOOLS/protect_media.ps1`). Папку `ZnT1_MEDIA` не удалять и не перемещать.
* **Любое удаление файлов** (рекурсивные `Remove-Item`, `rm -rf`, `del /s`,
  перемещение в корзину скриптами) — только по явному подтверждению пользователя
  и с предварительной проверкой, что удаляемое закоммичено или восстановимо.
* **Часть 2/3 главы 3, погибшие от `git clean`** — см. `WORKFLOW/reports/log.md` 2026-10-13:
  `script-ch3_2.rpy`, `script-ch3_3.rpy` не коммитились и невосстановимы; голоса
  восстанавливаются из STV-архива (см. «Восстановление аудио» ниже).
* `git status`, `git diff`, `git log`, `git show`, сравнение ревизий — разрешены.

### Git vs медиа (`RENPY_GAME/game/INSTRUCTION.md`)

* В git: скрипты `.rpy`, `tl`, `WORKFLOW/references/`, `WORKFLOW/reports/`, `TOOLS/`, `SOURCE/`,
  `TRANSLATION/dictionary.md`, `TRANSLATION/addresses.md.
* **Не коммитятся**: `audio`, `gui`, `images`, `video` («динамические» папки) и все
  `*.ogg/*.png/*.webp/*.wav/*.webm` — `.gitignore` это уже покрывает; новые голоса живут
  в `RENPY_GAME/game/audio/voices/` локально и в облачном архиве.
* Полное обновление игры = `git pull` + скачать архив медиа из облака и положить в `RENPY_GAME/game/`
  (старые папки предварительно удалить).

---

## 6. Решения по инфраструктуре (зафиксированы)

| Вопрос | Решение |
|---|---|
| **Бакеты `tl/`** | остаются **плоскими** (`dialogs`, `thoughs`, `choises`, `common`, `overlays`, `characters`, `options`, `screens`) — как в главах 0/1. Разбивать по главам не нужно. Если бакет разрастётся неудобно, допустимо разбить на файлы **внутри того же** `tl/<язык>/` (`dialogs_ch3.rpy`) при условии: одинаковый `old` не встречается дважды (иначе перевод молча не применяется). |
| **`.bak`, `.rpyc.bak`, `dot_checker.py` в `tl/`** | остатки прошлого; `.bak`/`.rpyc` уже в `.gitignore`. Удалять — только по согласованию с пользователем; агенты их не создают и не используют. |
| **`movie(N)`** | в ремастере не реализован (есть только `renpy.movie_cutscene("video/intro.webm")` в `script.rpy`). Вызов пропускается с пометкой `MOVIE not ported` в отчёте части, если видеофайл не добавлен. |
| **`coffee()`** | не реализована → `$ pause(1.0)`; сигнатуру не изобретать. |
| **`item`, `battle*`** | **системы инвентаря и боя ещё не реализованы** (заглушки). Вызовы `item(...)` / `battle*` **не переносятся**; по каждому вызову в отчёте части — строка «не портирован, система не реализована» + собранная информация (предмет, количество, контекст) для возможной будущей реализации. Решение пользователя от 06.10.2026. |
| **«Нереализуемые» вызовы** (`waitAction`, `waitSEStop`, `waitLoad`, `sync`, `create`, `setZoom`, `setRotate`, `setAffineOrigin`, `swapLayers`, `screenShow`, `msgon/msgoff`, `beginSkip/endSkip`) | **не переносятся**; одна строка в отчёте части, чтобы не пересматриваться на каждой главе. |
| **`extra scenes:` / `chapter_90`, `chapter_91` (тундэре/дэре)** | живут в `RENPY_GAME/game/chapters/extra/` (`sp_l1.rpy`, новые `sp_*.rpy`), вызываются из основной линии там, где ссылаются; таблица `dlEventId/tnEventId → label` ведётся в `WORKFLOW/references/` по мере появления. |
| **`[LAYER lay0 …]`, `[LAYER white …]`** | слой-оверлей: `white` → `flash_fx`; остальные → `flash_fx`/переход по образцу эталона; точечные `x=/y=/setPos/setOpacity/setLevel` не копируются буквально. |
| **`title`-карточки отдельно от текста** (сцены 429, 769) | карточка → `call overlay_screen(...)` с новым уникальным `K`; основной текст — следующей сценой. |
| **Справочник `image id → имя`** | `WORKFLOW/references/image_id_map.csv` — **генерируется из источника**: `python TOOLS/build_image_id_map.py` (все id фонов/CG: `image_id,kind,filename,source,notes,uses,chapters`). Колонки `filename` и `notes` заполняет **человек**; пока `filename` пуст, в скриптах используется заглушка `id(K)` (`$ fade_fx("id(1145)")`). После заполнения — `python TOOLS/replace_bg_placeholders.py --apply` подставит имена во всех `.rpy`. Контроль — `TOOLS/check_project.py` (E9 битые/дубли строк, E10 неизвестная заглушка, W6 заглушка с уже заполненным именем). Скилл `assets`. |
| **`RENPY_GAME/game/tl/japanese/common.rpy`, `RENPY_GAME/game/tl/russian/common.rpy`** | взяты из документации Ren'Py: **read-only** (атрибут `+R`), не редактировать; из проверок исключены (`TOOLS/check_project.py`, раздел Exceptions) — их ключи участвуют в покрытии E4/E5, но не порождают E6/E8/W1. |
| **Таблица говорящих** | ведётся в `RENPY_GAME/game/characters.rpy` (`define` + `char_data`); полный PS2-список и правило добавления — скилл `voice-workflow`, раздел «Говорящие». |
| **Сцены-заглушки** | сцена 1239 отсутствует в архиве; 12 файлов содержат NUL (стабы без `talk()`) — потери текста нет, портируются как пустые проходы. |
| **Среда выполнения (devcontainer)** | `.devcontainer/Dockerfile`: `python:3.14-slim-bookworm` + `git`, `ffmpeg` (+`ffprobe`) — голоса/SE (`audio_converter.py`, `ffmpeg -c:a libvorbis -q:a 5`), `webp` — `cwebp` для PNG→WebP, `ripgrep`, `pip install soundfile`. Слой-приёмка `RUN git --version && ffmpeg -version && cwebp -version && rg --version && python -c "import soundfile"`: сборка падает, если инструмент не встал. **Новый внешний бинарник/пакет в `TOOLS/` → сразу в этот Dockerfile**, иначе ломается в контейнере. В контейнере есть **Ren'Py SDK** (`/opt/renpy`, команда `renpy` — headless-обёртка: `xvfb-run` + `SDL_AUDIODRIVER=dummy` + `RENPY_SIMPLE_EXCEPTIONS=1` + stdin `</dev/null`): **обязателен для тестирования игры**. Компиляция скрипта — `renpy /workspace/game compile` (команда `compile`: перекомпилирует и **завершается**, rc=0/1; флаг `--compile` — не то же самое: он лишь форсирует перекомпиляцию перед обычным запуском, игра уходит в меню и ждёт ввод). Lint — `renpy /workspace/game --lint --error-code`. GUI-запуск и скриншот — `python TOOLS/renpy_gui_smoke.py shot` (Xvfb + `ffmpeg x11grab` → PNG); в игре — клавиша `screenshot` (`alt+s` по умолчанию, шаблон `screenshot%04d.png`). `RENPY_SIMPLE_EXCEPTIONS=1` — ошибка скрипта даёт быстрый выход rc=1 со списком `File "…", line N` вместо интерактивного экрана, который под Xvfb ждёт ввод вечно; для интерактивного экрана — `/opt/renpy/renpy.sh` напрямую. Проверка части не считается закрытой без прогона компиляции SDK; синтаксические ошибки, которые не ловит `check_project.py`, SDK показывает напрямую. В контейнере нет и не нужно: PowerShell (`agent_workflow.py` — clipboard-фолбэк host-only), docker CLI. |

---

## 7. Скиллы (`.agents/skills/`)

| Скилл | Назначение |
|---|---|
| `ps2-source` | парсер `SOURCE/converted_resourses/{chapters,events_full}/*.txt`, CP932-подвохи, две сигнатуры `talk()`, таблица глав, порядок обхода, резка на части, `extra scenes:` |
| `renpy-remaster-api` | таблица PS2 → Ren'Py (`WORKFLOW/references/ps2_to_renpy.csv`), сигнатуры `*_fx` / `show_sprites` / `update_sympathy` / `overlay_screen` / `*_choice`, уникальность `from _call_overlay_screen_K`, что **не** переносится |
| `renpy-qa` | runtime / functional QA: автоматическое прохождение веток (встроенные Ren'Py testcases SDK 8.5+), route coverage matrix, проверка UI/сохранений/языков/ресурсов, визуальные baseline. Отчёты — `WORKFLOW/reports/qa/YYYY-MM-DD_<scope>.md`. Дополняет, а не заменяет `project-checks` (статика), compile/lint и smoke-скриншот |
| `voice-workflow` | `[voice N]` → id → строка `voice` → манифест `WORKFLOW/references/voice_id_map.csv` → финальный `audio_converter.py` (`.ogg`), `SOURCE/converted_resourses/voices_wav/`, `WORKFLOW/references/transcriptions_ja_ru.csv` (не требуется для AI-порта), таблица говорящих, правило «идти по id, а не по тексту» |
| `tl-en-ru` | EN-база в сценарии + `old/new` в `tl/{japanese,russian}`, бакеты, дословный `old`, правила `RENPY_GAME/game/PROMTS.md` |
| `assets` | BGM `t{K-1}`, политика SE, `WORKFLOW/references/image_id_map.csv` (генератор `TOOLS/build_image_id_map.py`, заглушки `id(K)` и `TOOLS/replace_bg_placeholders.py`), где лежат оригиналы PNG/STV, `SOURCE/unused_resourses/` (PNG→webp, WAV→ogg, переименование) |
| `project-checks` | автопроверки: `TOOLS/check_project.py` + ручные пункты приёмки части |
| `project-constraints` | ограничения: JA — канон, главы 0/1 — эталон, git vs медиа, кодировка, «не переписывать без нужды» |
| `pragmatic-audit` | независимый прагматический аудитор C: речевой акт, подтекст, сила реплики, японские частицы |
| `semantic-audit-a` | независимый смысловой аудитор A: лексическая точность, оттенки, эмоции, мимика, модальность |
| `semantic-audit-b` | независимый смысловой аудитор B: субъект/объект, связи, идиомы, метафоры, контекст |
| `semantic-analyzer` | Analyzer: Фаза 1 (blind) → Фаза 2 (evidence review), classification/disposition |
| `self-review` | самопроверка на галлюцинации и пропуски перед записью |
| `save-progress` | как сохранять работу: запись файлов, самопроверка, журнал, git |
| `novel-editor` | роль и рабочий процесс художественной редактуры/перевода |
| `russian-prose-rules` | правила русской прозы: прямая речь, мысли, курсив, тире, кавычки, числа |
| `russian-humanizer` | канцелярит, translationese, AI-штампы → живой текст (внешний скилл, `WORKFLOW/references/` внутри) |
| `russian-grammar-control` | морфология, согласование, управление, актанты, залог |
| `russian-style-audit` | тавтология, повторы, семантическая избыточность, кальки, номинализации |
| `terminology-dictionary` | работа с `TRANSLATION/dictionary.md` |
| `forms-of-address` | работа с `TRANSLATION/addresses.md` |
| `task-orchestrator` | ведущий агент при задаче свободной формы: декомпозиция на подзадачи, доска `WORKFLOW/reports/task_board.json` (`TOOLS/task_board.py`: new/sub-add/next/start/check/done/verify/close/sync/contract), запуск субагентов промптами `agent_workflow.py --out`, result-маркеры субагентов, восстановление после компактизации и после обрыва связи со субагентом (продолжение той же сессии) |

**Активные аудиторы (A + B + C):** `semantic-audit-a`, `semantic-audit-b`,
`pragmatic-audit` (C) — три независимых аудитора, каждый ищет свой класс смысловых
ошибок. Их evidence (JSON-массивы находок) кладётся в
`WORKFLOW/reports/sma/ch<N>/<part>/{a,b,c}/<run_id>.md` и обрабатывается
`semantic-analyzer` (Фаза 2: сверка с JA независимо для каждого candidate, без
majority vote). Запуск — через `python WORKFLOW/agent_workflow.py` (prompts:
`semantic-audit-a`, `semantic-audit-b`, `pragmatic-c`, затем `analyzer-phase1`,
`analyzer-phase2`).

**Точки входа (инструменты, `TOOLS/`):**

```text
python TOOLS/check_project.py             # E1…E10, W1…W6, I1 → WORKFLOW/reports/check_project.md
python TOOLS/renpy_gui_smoke.py precheck   # статический скан RENPY_GAME/game/tl на дефекты парсинга (evidence)
python TOOLS/renpy_gui_smoke.py compile    # `renpy game compile`: перекомпиляция + выход, список ошибок
python TOOLS/renpy_gui_smoke.py shot       # Xvfb + запуск игры + скриншот (ffmpeg x11grab) → .tmp/renpy_gui/
python TOOLS/media/audio_converter.py     # голоса SOURCE/converted_resourses/voices_wav → RENPY_GAME/game/audio/voices: check / convert / scan
python TOOLS/build_image_id_map.py        # пересборка справочника id картинок
python TOOLS/replace_bg_placeholders.py   # замена заглушек id(K) (по умолчанию dry-run)
python WORKFLOW/agent_workflow.py            # меню промптов/действий для агент-сессии (--list)
                                         # (--prompt <id> --chapter ЦЕЛЬ --out <файл> — промпт субагента)

# Доска задач оркестратора (скилл task-orchestrator; состояние - в git):
python TOOLS/task_board.py status        # ПЕРВЫЙ ШАГ сессии: что уже в работе
python TOOLS/task_board.py check <task>  # диагностика обрыва: READY / PARTIAL / ORPHANED / PENDING

# Pipeline проверки порта части/главы (оркестратор + механические проверки,
# регламент и цифры — WORKFLOW/reports/pipeline_implementation.md; цели — TOOLS/targets.py):
python TOOLS/chapter_pipeline.py --chapter 2        # фазы с галочками, кэш, MD5-детект изменений
                                                    # (--status / --reset / --phase; слои агента — ручные)
                                                    # Цель: 2 | extra | 2_4b | 2_5* | script-ch2_5b.rpy | sp_l1
python TOOLS/check_renpy_syntax.py --chapter 2      # синтаксис Ren'Py (без --chapter — весь проект)
python TOOLS/check_typography.py --chapter 2 --lang ru  # типографика: «…» не «...», «ёлочки» в RU,
                                                    # скобки-мысли; langs ru|en|ja; скоуп RU по главе
python TOOLS/check_placeholders.py --chapter 2      # id(K)-заглушки, TODO, пустые new "", filename
python TOOLS/check_assets.py --chapter 2            # .ogg/.png/звуки на месте + статистика по главе
python TOOLS/omission_precheck.py --chapter 2_4b    # детерминированный pre-check пропусков JA→EN→RU
                                                    # → WORKFLOW/reports/sma/ch<N>/<unit>/precheck/<run_id>.md
python TOOLS/output_util.py                         # общий безопасный вывод (cp1251), лимит печати
```

**Что какой пункт закрывает** (полнота инструкции по шагам порта):

| Пункт | Где закрыт |
|---|---|
| Парсер источника, порядок обхода, резка главы | `ps2-source` + §2–§3 |
| Таблица PS2 → Ren'Py машиночитаемо | `renpy-remaster-api` + `WORKFLOW/references/ps2_to_renpy.csv` |
| Голоса | `voice-workflow` |
| Переводы (EN-база, `old/new`, бакеты, `PROMTS.md`) | `tl-en-ru` |
| Ren'Py API ремастера | `renpy-remaster-api` |
| Ассеты (BGM, SE, справочник id, оригиналы) | `assets` |
| Проверка качества | `project-checks` + `TOOLS/check_project.py` |
| Ограничения | `project-constraints` + §1, §5, §6 |

### Порядок слоёв при работе над частью

```text
ps2-source            → разбор источника, границы и структура части
renpy-remaster-api    → соответствие событий, сигнатуры, именование
voice-workflow        → голоса: id → ogg → строка voice
tl-en-ru              → EN в сценарий + old/new в оба tl (параллельно порту)
assets                → BGM/SE/картинки по справочникам
self-review           → самопроверка ПЕРЕД каждой записью
save-progress         → запись + журнал
semantic-audit-a      → аудит A (лексика, оттенки, эмоции), evidence → WORKFLOW/reports/sma/ch<N>/<part>/a/
pragmatic-audit       → прагматика реплики (C), evidence → WORKFLOW/reports/sma/ch<N>/<part>/c/
project-checks        → автопроверки + чек-лист приёмки → отчёт WORKFLOW/reports/ch<N>/<part>.md
renpy-qa              → runtime/functional QA (тестcase-прогоны веток, UI, языков,
                         сохранений) — по запросу на проверку/тестирование игры,
                         отчёт → WORKFLOW/reports/qa/YYYY-MM-DD_<scope>.md
semantic-analyzer     → Фаза 1 (blind) → Фаза 2 (evidence review),
                         решения → WORKFLOW/reports/sma/ch<N>/<part>/analysis/
russian-humanizer     → машинность / translationese / AI-штампы (RU)
russian-prose-rules   → оформление русской прозы
russian-grammar-control → грамматика/падежи/актанты/залог
russian-style-audit   → тавтология/повторы/кальки/избыточность
```

Слои независимы: каждый ищет свой класс ошибок и не подменяет соседний. Механические
находки (сканеры, pre-check) — **evidence**, а не вердикт: решение принимает
соответствующий скилл в полном цикле жизненного цикла сигнала.

---

## 8. Отчёты

```text
WORKFLOW/reports/log.md                  # общий журнал решений (дополняется, не переписывается)
WORKFLOW/reports/ch<N>/<part>.md         # отчёт по части script-ch<N>_<M>.rpy
WORKFLOW/reports/check_project.md        # последний прогон TOOLS/check_project.py
WORKFLOW/reports/qa/                     # отчёты runtime-QA (скилл renpy-qa): YYYY-MM-DD_<scope>.md
WORKFLOW/reports/translation_plan.md     # ЕДИНАЯ сводка статуса перевода всех глав (обязательно обновлять)
WORKFLOW/reports/voice_check.md          # последний audio_converter.py check (голоса)
WORKFLOW/reports/voice_convert.md        # последняя конвертация голосов (финальный этап части)
WORKFLOW/reports/sma/ch<N>/<part>/
    a/  b/  c/                  # evidence независимых аудиторов (<run_id>.md)
    precheck/                   # детерминированная сверка покрытия (evidence, не голос)
    analysis/                   # решения Analyzer (+ phase1)
```

Шаблон отчёта части: источники и границы → соответствие сцен → неперенесённые вызовы
(MOVIE/COFFEE/…) → голоса (манифест, `audio_converter.py`, **нет аудио / нет пары
имя↔id**) → **незарегистрированные сущности** (персонаж без `define`, фон/CG без
строки в `image_id_map.csv`, BGM/SE без файла — отдельным разделом, даже если
говорящий зарегистрирован на этом же шаге) → перевод (EN/RU) → аудиты (по каждому
кандидату: classification + disposition) → PROVISIONAL/??? → чек-лист
`project-checks`.
Отчёты — UTF-8, входят в git. Итоговая сводка по главе — последним разделом отчёта её
последней части.

### `WORKFLOW/reports/translation_plan.md` — обязательный статус перевода

**Единая сводка-чекбокс** статуса перевода всех глав (для человека и для агентов).
Агент **обязан** обновлять её по ходу работы, а не переписывать в конце. Правила:

* Формат сохраняется таким, как заведён: чекбоксы по главам и частям
  (`script-ch<N>_<M>.rpy`, `- [x]`/`- [ ]`), статус части `✅`/`⚠️`/`❌` + ключевые
  маркеры кратко (`EN переведён` / `голоса в voice_id_map` / `old/new в tl` /
  `аудиты пройдены` / `отчёт написан`).
* Обновлять **минимум** после каждого завершённого шага части (порт EN → голоса →
  `tl/{japanese,russian}` → аудиты → отчёт) — переключать галочку/маркер, не дожидаясь
  конца главы. Полностью переведённая глава = `✅` целиком.
* **Не раздувать**: оставаться в текущем формате, дописывать только статус/маркеры/пометку
  проблемы. Детали — в `WORKFLOW/reports/ch<N>/<part>.md` и `WORKFLOW/reports/log.md`, сюда не дублировать.
* Частичные/сломанные части (STUB, JA-без-EN, дыры в `jump`, недостающие метки)
  помечать `⚠️` + короткая пометка проблемы — не скрывать.

---

## 9. Чек-лист приёмки части

- [ ] Каждая реплика из `SOURCE/converted_resourses/chapters/chapter_NN_*.txt` есть в `.rpy` **в том же
      порядке** (счётчик строк совпадает с `talk` для главы — `TOOLS/check_project.py`, I1).
- [ ] Каждый `[BG stage …]` / `[EVENT_CG …]` / блок `[SPRITE …]` порождает `*_fx`/`show_sprites`;
      имя фона/CG — либо заполненная строка `WORKFLOW/references/image_id_map.csv`, либо заглушка
      `id(K)` (проверки E10/W6), иначе фон «на глазок» — ошибка.
- [ ] Каждый `[BGM play=+K]` → `t{K-1}`; ни один `t*` не взят «на глазок».
- [ ] Каждый `→ next scene` / `【…】` → конкретный `jump`/`menu`/`*_choice`; дыр нет.
- [ ] Каждый `【好感度】X N` → `update_sympathy(N, char_key="…")` — значение по канону
      `WORKFLOW/references/sympathy_canon.csv` (строка `scene` + `char_key`; для глав 1 — см.
      расхождение `routes.md` §1.3, вопрос правки открыт).
- [ ] Развилки, условия и суммы симпатии части сверены с **`WORKFLOW/references/routes.md`**
      (§5 — портированные главы, §6/§7 — инвентарь источника для сцен этой части);
      расхождение → запись в `WORKFLOW/reports/log.md`, сам справочник при изменении развилок
      обновлён той же порцией.
- [ ] `voice "…"` → существующий `.ogg`; использованные строки CSV удалены/помечены;
      для каждой новой реплики есть пара `voice_name,voice_id` в
      `WORKFLOW/references/voice_id_map.csv` (реплики без пары — в отчёте части).
- [ ] Финальный этап голосов: `python TOOLS/media/audio_converter.py convert --apply`
      выполнен, подкоманда `check` → `RESULT: OK`; свежие `WORKFLOW/reports/voice_convert.md`
      и `WORKFLOW/reports/voice_check.md`.
- [ ] Незарегистрированные сущности (персонаж без `define`, фон/CG без строки в
      `image_id_map.csv`, BGM/SE без файла) перечислены в отчёте части отдельным
      разделом — даже если говорящий зарегистрирован на этом же шаге.
- [ ] У каждой новой EN-строки есть `old/new` **и** в `tl/japanese`, **и** в `tl/russian`
      (в правильном бакете), `old` дословно совпадает со строкой сценария.
- [ ] JA-`new` дословно из источника, переносы строк склеены, мысли в `（ ）`.
- [ ] Все `K` в `from _call_overlay_screen_K` уникальны; все `label` уникальны.
- [ ] Нижняя часть последней части главы — `jump attention`.
- [ ] `python TOOLS/check_project.py` → `RESULT: OK`.
- [ ] Проект компилируется/запускается; в японском и русском режимах текст не «улетает» в EN.
- [ ] Отчёт `WORKFLOW/reports/ch<N>/<part>.md` написан; PROVISIONAL/??? — в `WORKFLOW/reports/log.md`.

---

## 10. Первичный чек-лист запуска

- [ ] Этот файл и скиллы по §7 прочитаны.
- [ ] `TRANSLATION/dictionary.md`, `TRANSLATION/addresses.md` перечитаны перед главой.
- [ ] Источник главы прочитан целиком (`SOURCE/converted_resourses/chapters/`), точные аргументы —
      `SOURCE/converted_resourses/events_full/`.
- [ ] Часть определена алгоритмом §3; имена файлов/лейблов детерминированы.
- [ ] Справочники под рукой: `WORKFLOW/references/ps2_to_renpy.csv`, `WORKFLOW/references/image_id_map.csv`,
      `WORKFLOW/references/routes.md` (развилки/условия/симпатия главы).
- [ ] `python TOOLS/check_project.py` прогнан до начала работы (базовое состояние).
- [ ] Журнал `WORKFLOW/reports/log.md` открыт для записи PROVISIONAL/???.

### Работа с PowerShell, UTF-8 и Unicode

- При чтении файлов с кириллицей не полагаться на вывод терминала: проблема отображения не означает повреждение файла.
- Для чтения UTF-8 в PowerShell использовать `[IO.File]::ReadAllText($filePath, [Text.Encoding]::UTF8)`, в Python — `open(path, encoding='utf-8')`.
- При проблемах с отображением проверять фактическое содержимое через Unicode-коды или `text.encode('unicode_escape').decode('ascii')` (Python). Для поиска использовать `IndexOf` и `Substring` вместо визуального анализа консольного вывода.
- Не использовать `errors='replace'` и `errors='ignore'`. При необходимости проверять UTF-8 строгим декодированием.
- При обнаружении `�` (U+FFFD) или признаков mojibake не перезаписывать файл до выяснения причины. Отсутствие U+FFFD само по себе не гарантирует целостность текста.
- При реальном повреждении сверяться с Git и восстанавливать текст только из достоверного источника. Не исправлять нечитаемую кириллицу догадками.
- После изменений проверять корректность UTF-8, отсутствие новых повреждений и непредусмотренных изменений в других участках файла.

## 11. Распакованные ресурсы и временные файлы (уроки портирования)

### 11.1 Всё, что распаковано из исходника, — в `SOURCE/`

При декомпиляции/распаковке игры **любые новые ресурсы** (аудио, картинки,
голоса, BGM, SE, оригинальные архивы, инструменты распаковки) кладутся
**только в `SOURCE/`**, а не в корень проекта, не в `RENPY_GAME/game/` и не в папки
переводов. Типовая структура:

```
SOURCE/
  original_resources/  исходные .BIN/.HD, исполняемый файл, decompile_soft/
  converted_resourses/ декомпилированные chapters/, events_full/, scripts/
                       и сконвертированные изображения
  converted_resourses/voices_wav/  декодированные голоса
  SOURCE/unused_resourses/    неиспользованные в игре ресурсы
```

Правила: `SOURCE/` — read-only канон; редактирование JA запрещено;
производные файлы (`*.webp`, `*.ogg`) создаются в `RENPY_GAME/game/` из `SOURCE/` и
в git не коммитятся; каталог может быть многогигабайтным — держать локально
и не удалять.

### 11.2 Временные файлы — только в `.tmp/`

Все scratch-скрипты, логи, probe-выгрузки и промежуточные CSV создаются
**только в корневой папке `.tmp/`**. Запрещено раскидывать `_tmp_*`, `zz_*`,
`s4NN_*` по корню, `WORKFLOW/reports/`, `TOOLS/`. Результаты, нужные как доказательство,
сразу пишутся в `WORKFLOW/reports/` как обычные отчёты. `.tmp/` не коммитится;
удаление временных файлов — только по явному разрешению пользователя.

### 11.3 EN — дефолтный язык базовых скриптов

В `RENPY_GAME/game/chapters/**/*.rpy` все исполняемые строки, включая заголовки
`overlay_screen(...)`, должны быть **на английском**. Японский канон
хранится только в `new` файлов `RENPY_GAME/game/tl/japanese/`. При смене EN-строки
синхронизируется `old` в обоих `tl/`, но JA `new` не трогается.

### 11.4 Пункты меню не являются репликой

Тексты `SELADD`/`【選択肢】` — это пункты меню, а не произносимая реплика.
Не склеивайте их в предыдущую реплику: в `events_full` перед `SELECT` стоит
только одна строка `CH`, а варианты идут отдельными `SELADD`. Порт должен
иметь короткую реплику + отдельный `menu:`.

### 11.5 Проверки содержательной полноты

Помимо статических проверок обязательны аудиты: покрытие всех `SCENE` из
источника, соответствие выбора и симпатии канону, мост `[voice N]` ↔
`voice_name`, расстановка BGM/SE. Зелёный `check_project.py` не доказывает,
что сцена или реплика не потеряна. Реально найденные пропуски — ERROR,
а не `USER DECISION`; `USER DECISION` допустим только там, где нет
доказательства из исходника.

### 11.6 Ограничение связки ресурсов

Если соответствие «символическое имя PS2-ресурса → номер записи архива»
не доказано исходником, оставляйте `id(K)`/`PROVISIONAL` и запись в журнал.
Не выводите номер из числового суффикса и не подбирайте имя «на глазок».
