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

Базовая тема и её мобильный вариант `phone/` хранятся в Git.
Отсутствующие базовые файлы восстанавливайте из репозитория.

Для телефона и планшета используется вариант `touch` из
`scripts/menus/mobile_screen.rpy`. Исходная графика скопирована из настольной
темы в `gui/phone/`. Мобильные рамки масштабируются при отрисовке через
`Frame` и `Crop`. Для замены сохраняйте размеры исходного холста и положение
краёв рамки. У диалога высота зависит от текста, у списка вариантов есть
прокрутка. В портретном выборе подписи видны без наведения.

Снимки стартового экрана в эмуляторе Ren’Py из `/workspace`:

```sh
python TOOLS/renpy_gui_smoke.py shot --device phone --out .tmp/phone.png
python TOOLS/renpy_gui_smoke.py shot --device tablet --out .tmp/tablet.png
```

## 2. Слой конкретной игры — `project_specific/`

`main_menu.webp`, `game_menu.webp`, `window_icon.png`, `portraits/*.webp` —
графика именно этой новеллы. Для другой игры она заменяется; подробности —
`project_specific/README.md`. Код не должен падать, если портрета нет:
`portrait_choice` показывает имя персонажа или текст выбора.

## Общее

Стили и экраны — в `gui.rpy` и `scripts/system/`, `scripts/dialogue/`.
Из `project_specific/` в Git входит только README.
