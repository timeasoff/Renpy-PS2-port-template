# `game/gui/` — интерфейс игры

Папка делится на два слоя. Разделение по **роли**, а не по формату файла.

## 1. Базовый слой (уровень движка/темы)

Файлы прямо в `game/gui/` и подпапках `bar/`, `button/`, `scrollbar/`,
`slider/`, `overlay/`: `border.png`, `frame.png`, `textbox.png`,
`namebox.png`, `notify.png`, `skip.png`, `vl.png`.

Они нужны работающим экранам и эффектам, в том числе:
- `border.png` — `scripts/features/sf_effect.rpy` (`image border`);
- `frame.png`, `textbox.png`, `namebox.png`, `bar/*`, `button/*`,
  `scrollbar/*`, `slider/*`, `overlay/*` — `gui.rpy`, `0_init_screens.rpy`,
  `say_screen.rpy`, `confirm_screen.rpy`, `skip_screen.rpy`.

Это нейтральная тема: её можно заменить целиком, но файлы должны
существовать. Подпапка `phone/` — тот же набор для мобильного варианта
экранов. Если файлов нет, запустите
`python TOOLS/manual/generate_gui_placeholders.py` — он создаст светлую тему и
заглушки нужных размеров (включая `phone/` и иконки симпатии) и **не
перезапишет** уже имеющиеся файлы (`--force` — перезапись).

## 2. Слой конкретной игры — `project_specific/`

`main_menu.webp`, `game_menu.webp`, `window_icon.png`, `portraits/*.webp` —
графика именно этой новеллы. Для другой игры она заменяется; подробности —
`project_specific/README.md`. Код не должен падать, если портрета нет:
`portrait_choice` показывает нейтральный `Solid` вместо файла.

## Общее

Стили и экраны — в `gui.rpy` и `scripts/system/`, `scripts/dialogue/`.
Бинарные изображения (`.png`, `.webp`) в git не коммитятся; коммитятся только
`.rpy` и README-каркасы папок. JA-канон в этой папке не редактируется.
