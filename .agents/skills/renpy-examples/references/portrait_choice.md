# Пример: `portrait_choice` (ZnT1 `script-ch1_10.rpy`)

> Крупный выбор `【デート】girl → scene N`. Иллюстрация конвенции:
> список героинь и лейблы дат — из профиля `<PROJECT>`.

```renpy
    # 【デート】 → portrait_choice: рядом портреты, снизу подпись
    $ portrait_choice([
        {"char": "louise",  "text": "Go on a date with Louise",  "target": "date_louise_1"},
        {"char": "siesta",  "text": "Go on a date with Siesta",  "target": "date_siesta_1"},
        {"char": "tabitha", "text": "Go on a date with Tabitha", "target": "date_tabitha_1"},
    ])

    # После выбора уходим в чёрный и в следующую главу
    $ fade_fx("black")
    stop music fadeout 1.0
    jump ch2
    return

label date_louise_1:
    $ fade_fx("louise_room", new_music="t5")
    $ show_sprites(("s 1"))
    ...
    return
```

Правила для агента:
- портрет берётся из `char_data[key]["portrait_choice"]`; если поле пусто —
  показывается нейтральная заглушка, а не отсутствующий файл;
- `target` — существующий лейбл, заканчивающийся `return`;
- этот вызов — `renpy.call`, а не `jump`: после даты выполнение вернётся сюда.
