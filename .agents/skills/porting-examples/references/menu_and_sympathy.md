# Примеры: `menu:` + `update_sympathy` (ZnT1 `script-ch1_1.rpy`)

> `【選択肢】` — это короткая реплика + отдельный `menu:`, а не склеенный текст.
> `【好感度】` — дельта, не абсолют. Числа — из канон-таблицы симпатий.

```renpy
    # Короткая реплика перед выбором (JA: SELADD/CH)
    th "Hmm, how does she look today…"

    # 【選択肢】 → menu; результат запоминаем в отдельной переменной
    $ choice_result = None
    menu:
        "I thoughts it's good!":
            $ choice_result = "good"
        "I don't care.":
            $ choice_result = "neutral"
        "It's terrible!":
            $ choice_result = "bad"

    if choice_result == "good":
        voice "ch1_s_009"
        s "…"
        $ dissolve_fx("l_s_forest", type="cg")
        voice "ch1_l_010"
        l "…"
        $ update_sympathy(10)      # дельта, не абсолют; char_key — из профиля
        $ tndl(30)                 # отдельная шкала tundere, не та же симпатия
    elif choice_result == "neutral":
        ## симпатия не меняется — это тоже решение источника, не пропуск
        ...
```

Правила для агента:
- текст пункта меню — переводимая строка, бакет `choices` в обоих `tl/`;
- симпатию меняют **на ветке**, а не на самом пункте меню;
- если в JA ветка не меняет симпатию — не «добавляйте для равномерности»;
- складка `choice_result` не является репликой и не идёт в `old/new`.
