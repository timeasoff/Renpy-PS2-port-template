# Шаблон порта PS2-визуальной новеллы в Ren'Py

Универсальный шаблон: JA-источник → EN-база сценария + перевод RU.
Игровая конкретика не зашита в инструкции — она собирается в обезличенный
профиль `<PROJECT>` и хранится в данных конкретной игры.

## Языки

- **JA** — канон смысла (`SOURCE/`, редактированию не подлежит);
- **EN** — база ремастера, пишется в `RENPY_GAME/game/chapters/**/*.rpy`;
- **RU** — перевод в `game/tl/russian/` парами `old/new`.

Канон имён и терминов — `TRANSLATION/dictionary.md`, обращений —
`TRANSLATION/addresses.md`, правила перевода — `TRANSLATION/PROMTS.md`.

## Структура

```text
SOURCE/                  read-only канон и извлечённые ресурсы
  original_resources/    образ, архивы, декомпилированные бинарники
  decoded_resources/     декодированные текст/PNG/WAV (не обработанные)
  unused_resources/      извлечённое, но не используемое в игре
RENPY_GAME/game/         игра: EN-сценарий, tl/, GUI, механика
WORKFLOW/                план, метод, оркестратор, профиль и отчёты
TOOLS/                   утилиты (см. TOOLS/README.md)
TRANSLATION/             словари и правила перевода
.agents/skills/          инструкции скиллов
.devcontainer/           окружение с Ren'Py SDK
```

Подробнее о стадиях извлечения — `SOURCE/README.md`.

## Быстрый старт

1. Положить извлечённые данные в `SOURCE/` (метод — `WORKFLOW/EXTRACTION_METHOD.md`).
2. Создать/обновить `WORKFLOW/reports/project_profile.md` под кодом `<PROJECT>`.
3. Построить справочники в `WORKFLOW/references/`.
4. Портировать по частям по `AGENTS.md` и скиллам `.agents/skills/`.
5. Прогнать `python TOOLS/check_project.py`, compile через Ren'Py SDK, написать отчёт.

Если GUI-файлов нет: `python TOOLS/manual/generate_gui_placeholders.py` создаст
нейтральные заглушки.

## Важно

- Бинарные медиа (`.ogg`, `.webp`, `.png`, видео) в git не коммитятся.
- Правила работы, чек-листы и жизненный цикл сигнала — `AGENTS.md`.
- Окружение собирается из `.devcontainer/Dockerfile`; `renpy` — headless-обёртка.
- Завершённая порция коммитится сразу после проверок и отчёта; при отказе
  `git add -A` использовать точечный `git add <файлы порции>`. `git clean`
  и удаления — только по явному подтверждению.
