# `game/gui/project_specific/` — GUI конкретной игры

Сюда кладётся графика, которая **не подходит для другой новеллы**
и заменяется при порте:

- `main_menu.webp`, `game_menu.webp` — фоны меню конкретной игры
  (`gui.rpy`: `gui.main_menu_background` / `gui.game_menu_background`);
- `window_icon.png` — иконка окна (`options.rpy`: `config.window_icon`);
- `portraits/*.webp` — портреты для экранов выбора (`portrait_choice`).
  Имена файлов должны совпадать со значениями `portrait_choice` в
  `char_data` (`characters.rpy`);
- `sympathy/*.webp` — иконки и стрелки шкалы симпатии (`sympathy.rpy`).
  Путь задан в `image gui_sympathy_*` и в `sympathy_characters`;

Если путь пустой или файл отсутствует, карточка показывает имя персонажа
или текст выбора. При отсутствии графики симпатии используются прозрачные элементы.

В Git входит только этот README. При создании Dev Container скрипт
`TOOLS/manual/generate_gui_placeholders.py` добавляет только отсутствующие
`main_menu.webp`, `game_menu.webp` и `window_icon.png`. Замените их своими
файлами под теми же именами. Повторный запуск сохранит ваши изображения.
