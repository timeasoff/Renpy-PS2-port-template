# Примеры: `show_sprites` + `voice` + реплика (ZnT1 `script-ch0.rpy`)

> Порядок строк обязателен: эффект → спрайты → `voice` → реплика → выбор → `jump`.
> Имена спрайтов и голоса — из `image_id_map.csv` и манифеста голосов.

```renpy
    # [SPRITE lay5 image=+K] → спрайт появляется мягко, в режиме tall
    $ show_sprites(("soldier 1 angry"), mode="tall", anim="dissolve")

    # [voice N] → строка voice НЕПОСРЕДСТВЕННО перед репликой
    voice "ch0_soldier_001"
    commander "Where did the explosion happen?"

    # Два слота спрайтов; order задаёт foreground/background
    $ show_sprites(("soldier 1 angry", "soldier 1 angry"), mode="tall")

    voice "ch0_soldier_002"
    soldier "Sir—on the street facing the main avenue, multiple explosions …"

    # Смена выражения без полной замены сцены; raise_z=False сохраняет порядок слоёв
    $ show_sprites(("soldier 1 sad", "soldier 1 angry"), mode="tall", raise_z=False)
    voice "ch0_soldier_006"
    soldier "Sir, he's on top of that mansion."
```

## Режимы показа спрайтов (ZnT1 `ch1_1`, `ch1_8`, `ch1_10`)

`mode="big"` — **не «просто один спрайт»**, а режим *представления персонажа*
или особого крупного плана. В PS2 для таких моментов иногда используются
отдельные увеличенные спрайты персонажа; обычный одиночный спрайт так не
показывают. Пример из готовой части:

```renpy
    $ show_sprites("s 1", mode="big")
    th "My name is Hiraga Saito. I was supposed to be just an ordinary high school student..."
    $ show_sprites("l 1", mode="big")
    th "But now, I'm with this willful master — Louise Françoise Le Blanc de La Vallière..."
```

Убрать **все** спрайты через `None` (анимация ухода задаётся аргументом):

```renpy
    $ show_sprites(None, anim_in="slide_right")
    $ show_sprites(None, anim_out="slide_left")
```

Три спрайта одновременно; `center_front=True` не даёт боковым перекрыть
центрального:

```renpy
    $ show_sprites((louise, "d 1 happy", "s 1 angry"), center_front=True)
```

Спрайт можно показать **вместе со сменой фона** — `sprites=` внутри `*_fx`:

```renpy
    $ fade_fx("yard_night", sprites=("ha 1 sad"))
```

## Тег спрайта, когда соответствие с файлом не доказано

Токены из `SET`-события сами описывают изображение; если `filename` в справочнике
пуст, используйте их как PROVISIONAL-тег, а не выдуманный латинский код:

```renpy
    # SET <tag>(出="true", <флаг1>="true", <флаг2>="true", tagname="<tag>", 中="true")
    # Служебные 出 / 中 и сам tagname в тег НЕ попадают
    $ show_sprites("<tag> <флаг1> <флаг2>")
```

Такой тег — `ACCEPTABLE ADAPTATION` / `PROVISIONAL`; после заполнения справочника
его заменяют каноническим именем утилитой подстановки.

Правила для агента:
- каждый `[voice N]` → ровно одна строка `voice "…"`; число совпадает с репликами;
- `voice` ставится перед репликой, а не перед эффектом и не после неё;
- `show_sprites` вызван — значит спрайт должен быть виден в нужной сцене;
- тег спрайта (`"<спк> 1 angry"`) должен быть зарегистрирован в справочнике id;
- `mode="big"` — только для сцены представления персонажа / особого крупного
  плана (в PS2 могут быть отдельные увеличенные спрайты), не для любого одного
  спрайта; `None` — убрать всех, `center_front=True` — центральный поверх
  боковых, `sprites=` в `*_fx` — показ спрайта вместе с фоном.
