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

Пустые значения `portrait_choice` допустимы: экран выбора покажет
нейтральную однотонную заглушку вместо портрета.

Бинарные файлы в git не коммитятся; нейтральные заготовки создаёт
`TOOLS/manual/generate_gui_placeholders.py`.
