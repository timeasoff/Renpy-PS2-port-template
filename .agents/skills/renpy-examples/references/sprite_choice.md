# Пример: `sprite_choice` (ZnT1 `script-ch1_3.rpy`)

> Крупный выбор `【移動】place → scene N`. Иллюстрация конвенции:
> `char`, `text`, `target` — из профиля и списка локаций вашей игры.

```renpy
    $ fade_fx("hallway_night")
    $ show_sprites(("s 3 sad"))
    th "Maybe I should go somewhere before going to bed?"

    # 【移動】 → sprite_choice: список вариантов слева, спрайт справа
    $ sprite_choice([
        {"char": "siesta",      "text": "Siesta's Room", "target": "si_room_ch1_3"},
        {"char": "louise",      "text": "Louise's Room", "target": "l_room_ch1_3"},
        {"char": "montmorency", "text": "Hallway",       "target": "hallway_ch1_3"},
    ])

    jump ch1_4
    return

label si_room_ch1_3:
    $ fade_fx("hallway_night", new_music="t6", sprites=("s 1"))
    play sound knock_door
    pause(1)
    voice "ch1.3_si_001"
    si "Yes?"
    ...
    return      # ОБЯЗАТЕЛЬНО: sprite_choice делает renpy.call(target)
```

Правила для агента:
- `target` — имя реально существующего лейбла, проверяется E7;
- после `$ sprite_choice(...)` управление возвращается на следующую строку,
  поэтому целевой лейбл должен заканчиваться `return`;
- после выбора — переход в чёрный и `jump` к следующей части.
