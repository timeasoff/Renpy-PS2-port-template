# Примеры готового порта: ZnT1,chapter 0 и chapter 1

> Фрагменты взяты из эталонной игры **только как иллюстрация конвенции**.
> Имена фонов, спрайтов, голоса, титры и номера `_call_overlay_screen_K`
> **не являются каноном для вашей новеллы**. Берите свои значения из
> `WORKFLOW/reports/project_profile.md`, `WORKFLOW/references/image_id_map.csv`
> и `events_full`. Копировать можно **порядок и состав операторов**.

## 1. Пролог (`script-ch0.rpy`) — карточка, звук, эффект, спрайты, голос, CG

Источник: `[TITLE]`, `[SE se0 play=+63]`, `[BGM play=+23]`, `[SPRITE]`,
`голос：текст [voice N]`, `[EVENT_CG]`, `→ next scene`.

```renpy
label ch0:
    $ tndl(None)
    stop music fadeout 2.0
    call overlay_screen("town_square_night", "Tristania") from _call_overlay_screen
    # [SE se0 play=+63] → точечный перенос звука
    play sound sfx_0063
    $ blow_fx(new_music="t23", music_fadein=2)
    pause(0.5)

    # [SPRITE lay5 image=+K] → спрайт, Mode tall, мягкое появление
    $ show_sprites(("soldier 1 angry"), mode="tall", anim="dissolve")
    voice "ch0_soldier_001"
    commander "Where did the explosion happen?"

    $ show_sprites(("soldier 1 angry", "soldier 1 angry"), mode="tall")
    voice "ch0_soldier_002"
    soldier "Sir—on the street facing the main avenue, multiple explosions …"

    # Титр поверх сцены: фон НЕ меняется
    call overlay_screen(None, "The Pentagon that governs the five powers",
                        text_mode="white", delay=3.5,
                        sound_path="ch0_l_002") from _call_overlay_screen_2
    $ fade_fx("terrorist", type="cg")   # первый CG при спрайтах на экране — fade
    $ flash_fx("terrorist2", type="cg")
    jump ch1
```

Что обязательно заметить:
- `voice` стоит **непосредственно перед репликой**;
- смена фона/CG — `fade_fx`/`flash_fx`, а не `overlay_screen`;
- `overlay_screen` вызывается только для карточек/титров, `K` уникален.

## 2. Глава 1 (`script-ch1_1.rpy`) — смена фона, CG-серия, выбор, симпатия

Источник: `[TITLE]`, `[BG stage]`, `[EVENT_CG]`, `【選択肢】`, `【好感度】`.

```renpy
    call overlay_screen("overlay", "Chapter One: \"Louise of Zero\"",
                        isUseBlur=False, text_mode="black") from _call_overlay_screen_4
    $ dissolve_fx("forest", new_music="t18")
    call overlay_screen("forest", "The Road (Highway)") from _call_overlay_screen_5
    $ dissolve_fx("l_s_forest", type="cg")
    voice "ch1_s_001"
    s "…"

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
        $ update_sympathy(10)     # дельта, не абсолют
        $ tndl(30)                # отдельная шкала tundere
    elif choice_result == "neutral":
        ## симпатия не меняется
        ...
```

## 3. Крупный выбор `sprite_choice` (`script-ch1_3.rpy`)

Источник: `【移動】place → scene N`.

```renpy
    $ fade_fx("hallway_night")
    $ show_sprites(("s 3 sad"))
    th "Maybe I should go somewhere before going to bed?"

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
    return      # ОБЯЗАТЕЛЬНО: choice делает renpy.call(target)
```

## 4. Крупный выбор `portrait_choice` (`script-ch1_10.rpy`)

Источник: `【デート】girl → scene N`.

```renpy
    $ portrait_choice([
        {"char": "louise",  "text": "Go on a date with Louise",  "target": "date_louise_1"},
        {"char": "siesta",  "text": "Go on a date with Siesta",  "target": "date_siesta_1"},
        {"char": "tabitha", "text": "Go on a date with Tabitha", "target": "date_tabitha_1"},
    ])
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

## Чек-лист по образцу

- [ ] Каждый `[voice N]` → ровно одна строка `voice "…"` перед репликой.
- [ ] Каждый `[BG]`/`[EVENT_CG]` → `*_fx`; первый CG после спрайтов — `fade_fx`.
- [ ] `[SPRITE]` → `show_sprites(...)`; нет «голых» сцен без спрайтов, если они есть в JA.
- [ ] `【選択肢】` → `menu:` + отдельный результат; `【移動】/【デート】` → `*_choice`.
- [ ] `【好感度】` → `update_sympathy(N, char_key=…)`.
- [ ] `[TITLE]` → `overlay_screen(...)` с уникальным `K`; не на каждый фон.
- [ ] Целевые лейблы `*_choice` заканчиваются `return`.
