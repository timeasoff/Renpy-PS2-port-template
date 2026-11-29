# План порта PS2-визуальной новеллы

1. Извлечение исходников в `SOURCE/` (см. `EXTRACTION_METHOD.md`).
2. Построение справочников в `WORKFLOW/references/` из источника.
3. Каркас игры в `RENPY_GAME/game/` (не переписывать без нужды).
4. Резка глав на части по канону, генерация EN + JA/RU-пар.
5. Голоса и медиа: id → `.ogg`, картинки → `.webp`.
6. Проверки: `check_project.py`, compile, QA: сцены, ветки, голоса, звук.
7. Отчёты в `WORKFLOW/reports/`, статус в `translation_plan.md`.
