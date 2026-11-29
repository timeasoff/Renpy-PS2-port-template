# Пример: симпатия и шкала тундэре (ZnT1 `ch1_1`, `ch1_3`, `ch1_10`)

> Иллюстрация конвенции. Числа, пороги, список персонажей и маршруты —
> из профиля `<PROJECT>` и канон-таблицы симпатий. Шкала `tndl` в эталоне
> называлась `zero_tundele`; в шаблоне использованы нейтральные имена.

```renpy
    # 【好感度】 girl ±N → дельта, не абсолют
    $ update_sympathy(10)                # default char_key
    $ update_sympathy(20, char_key="siesta")

    # Отдельная шкала тундэре (не та же симпатия!)
    $ tndl(30)
    $ tndl(-30)

# Ветка выбора: симпатию меняем на ветке, а не на пункте меню
    if choice_result == "good":
        ...
        $ update_sympathy(10)
        $ tndl(30)
    elif choice_result == "neutral":
        ## симпатия не меняется — это решение источника
        ...

# Гейты extra-сцен в конце главы (ZnT1 ch1_10)
    if tundele < 40:                     # порог из профиля
        $ tndl_shown = tndl_call_extra(True, tun_event)
        if tndl_shown:
            $ fade_fx("black")
            stop music fadeout 1.0
            jump ch2
    if tundele >= 211:                   # порог из профиля
        $ tndl_shown = tndl_call_extra(False, dele_event)
        if tndl_shown:
            ...
```

Правила для агента:
- `update_sympathy(N, char_key=…)` прибавляет `N` к текущему значению;
  абсолют присваивают только через `set_sympathy`;
- `tndl` — **отдельная** шкала, её знак может не совпадать со знаком `like()`;
- если в JA ветка не меняет симпатию — не добавляйте «для симметрии»;
- пороги, ключи, порядок маршрутов и таблицы extra-сцен лежат в
  `sympathy_config.rpy`, заполняемом из профиля;
- вызов `tndl_call_extra` показывает сцену и возвращает `True/False`;
  при `False` продолжаем обычную линию (порт не останавливается).
