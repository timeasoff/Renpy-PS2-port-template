# `TOOLS/` — инструменты порта

Здесь живут только **утилиты**. Правила их применения описаны в `AGENTS.md`
(точки входа) и в скиллах `.agents/skills/`; этот файл отвечает на вопрос
«что где лежит и что считать частью шаблона».

Принцип: папка определяется ролью инструмента, а не форматом файла.

## Состав

```text
TOOLS/
  *.py                       ядро: проверки, генераторы, оркестрация
  media/                     универсальные медиа-утилиты (все PS2-новеллы)
  manual/                    ручные утилиты для человека, НЕ agent workflow
  project_specific/          утилиты под конкретную игру, НЕ часть шаблона
```

### Ядро (`TOOLS/*.py`)

| Группа | Файлы | Зачем |
|---|---|---|
| Статические проверки | `check_project`, `check_assets`, `check_placeholders`, `check_renpy_syntax`, `check_typography`, `check_voice_transcriptions`, `fix_en_ellipsis`, `check_thought_format`, `check_duplicate_translations`, `fix_wrapper_quotes` | коды E/W/I, переводимые строки, id(K), синтаксис, типографика, голосовые пары; замена `...` → `…` в EN, проверка формата мыслей, дубли old/new, кавычки-обрамления и сломанные знаки |
| Сверка смысла | `omission_precheck` | детерминированный pre-check пропусков JA → EN → RU (evidence, не вердикт) |
| Справочники id | `build_image_id_map`, `replace_bg_placeholders`, `rename_sprite_tags` | собрать `image id → имя` из источника, подставить имена вместо `id(K)`, переименовать теги спрайтов по явной карте (`sprite_tag_map.csv`, dry-run по умолчанию) |
| Оркестрация | `targets`, `task_board`, `chapter_pipeline` | резолв целей, доска задач, фазы чек-листа |
| Run'ы SDK | `renpy_gui_smoke`, `renpy_noop_editor` | compile/lint/screenshot через headless Ren'Py, подавление редактора traceback |
| Общий вывод | `output_util` | безопасный вывод в cp1251-консоль, лимит печати |

### `TOOLS/media/` — универсальные медиа-утилиты

`audio_converter` (голоса WAV → OGG + check/scan), `stv_decode` (PS2 STV/VAG
через ffmpeg), `wav_to_ogg` (сырые SFX), `png_to_webp` (lossless PNG → WebP).

Сюда попадает только то, что применимо к любой PS2-новелле. Параметры,
подобранные под одну игру, вынесены в `project_specific/`.

### `TOOLS/manual/`

Ручной инструмент для человека: `tl_parser` (сборка/восстановление блоков
`translate` в JSON). Оркестратор и скиллы его не вызывают. Подробности —
`manual/README.md`. Выходные каталоги `manual/json/` и `manual/reversed/`
игнорируются git.

### `TOOLS/project_specific/`

Скрипты с параметрами под конкретную игру (размеры спрайтов, ID/частоты SE,
пороги битых голосов, вставка SE в уже портированные главы). **Не часть
шаблона**, не вызываются workflow. Подробности и список —
`project_specific/README.md`.

## Общие правила

- Запуск из корня проекта: `python TOOLS/<script>.py ...`. Большинство утилит
  сами находят корень через `Path(__file__)` и не зависят от cwd.
- `--dry-run` / отсутствие `--apply` по умолчанию ничего не меняет; запись
  только при явном флаге. Перед `--apply` читай отчёт утилиты.
- Отчёты пишутся в `WORKFLOW/reports/`, справочники — в
  `WORKFLOW/references/`; бинарные медиа в git не коммитятся.
- Файл в `project_specific/` перед использованием другой игры нужно
  адаптировать: параметры берутся из профиля `<PROJECT>` и фактического
  `SOURCE/`, а не из чисел в коде.
- Новую утилиту, нужную агенту, добавляй в ядро и описывай в `AGENTS.md` +
  соответствующем скилле; ручную — в `manual/`; игровую — в
  `project_specific/`.
