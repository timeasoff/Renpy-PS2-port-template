# Шаблон порта PS2-визуальной новеллы в Ren'Py

> **Первый запуск.** Откройте проект `RENPY_GAME` в Ren’Py и запустите игру.
> Docker и предварительная подготовка не требуются. Пока в
> `RENPY_GAME/game/gui/project_specific/` отсутствуют `main_menu.webp`,
> `game_menu.webp` или `window_icon.png`, Ren’Py использует светлую заливку
> для недостающих фонов и стандартную иконку при отсутствии своей.
> Список недостающих файлов ищите по `GUI WARNING` в `RENPY_GAME/log.txt`.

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

Для работы в Docker откройте корень проекта через **Dev Containers: Reopen in Container**
в VS Code. При первом создании [окружения](.devcontainer/README.md) автоматически
выполняется `python TOOLS/template_ready.py`. Этой же командой из `/workspace`
можно повторно проверить зависимости и базовые ресурсы интерфейса,
скомпилировать игру и снять экран запуска. Снимок сохраняется в
`.tmp/renpy_gui/screenshot.png`.

## Важно

- В Git хранится базовый GUI, включая `phone/`. Графика `gui/project_specific/`,
  звуки, видео и остальные медиа конкретной игры в коммит не входят.
- Правила работы, чек-листы и жизненный цикл сигнала — `AGENTS.md`.
- Окружение собирается из `.devcontainer/Dockerfile`; `renpy` — headless-обёртка.
- Завершённая порция коммитится сразу после проверок и отчёта; при отказе
  `git add -A` использовать точечный `git add <файлы порции>`. `git clean`
  и удаления — только по явному подтверждению.
