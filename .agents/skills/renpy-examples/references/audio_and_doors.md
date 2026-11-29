# Примеры: музыка, звуки и двери (ZnT1 `ch0`, `ch1_1`, `ch1_3`, `ch1_10`)

> Иллюстрация конвенции. Имена звуков и номер BGM возьмите из справочника
> и профиля; копируйте **то, когда и в каком порядке вызывается звук**.

## Музыка — часть смены сцены

```renpy
    # [BGM bgm play=+18] → new_music внутри *_fx, отдельного play music НЕ бывает
    $ dissolve_fx("forest", new_music="t18")
    call overlay_screen("forest", "The Road (Highway)") from _call_overlay_screen_5
```

```renpy
    $ blow_fx(new_music="t23", music_fadein=2)   # музыка во взрыве
    stop music fadeout 1.0                       # уход в тишину перед переходом
```

`new_music` — аргумент `*_fx`: музыка меняется **вместе** с фоном/эффектом.

## Звук поверх реплики и спрайтов

```renpy
    # [SE] → play sound <alias>, алиас объявлен в definitions
    play sound take_sword
    $ show_sprites(("mage", "s 7 angry"))
    voice "ch1_s_035"
    s "Louise! I'm counting on you!"

    # Фонетический звук «чтение страницы» идёт перед репликой/мысью
    play sound read
    t "..."
    th "Hmm. To be this unresponsive... I have to applaud her."

    # Удар: hit_fx, при необходимости type="cg" или sprites=
    $ hit_fx(type="cg")
    voice "ch1_s_041"
    s "Ooow! My head hurts like hell, like it's about to burst!"
    $ hit_fx(sprites=("l 1 angry", "s 3 angry"))
    $ hit_fx(sound=None)     # звук уже сыгран этим вызовом/другим событием
```

В `definitions.rpy` у каждого такого имени есть алиас:
`define audio.take_sword = "audio/sfx/take_sword.ogg"`,
`define audio.read = "audio/sfx/read.ogg"`.
Имя «на глазок» не выдумывают: оно берётся из источника и фиксируется в справочнике SE.

## Дверной переход — отдельный хелпер, не `fade_fx`

```renpy
    voice "ch1.3_si_002"
    si "Ah, Saito-san? Please, come in."

    # [SPRITE] + смена локации + звук двери в одном хелпере
    call open_door("right", "si_room_night") from _call_open_door_1
    $ show_sprites(("s 1", "si 1"), anim="slide_right")
    voice "ch1.3_si_003"
    si "What's the matter, Saito? Did you happen to forget something?"

    call open_door("left", stop_music=True) from _call_open_door_2
```

`open_door(quit_side, new_bg=None, stop_music=False)` — `label` из
`scripts/features/helpers.rpy`. Он сам играет `open_door`/`close_door`,
делает slide и меняет фон. Как и у `overlay_screen`, суффикс
`from _call_open_door_K` должен быть **уникальным**.

## Чек-лист для агента

- [ ] `[BGM play=+K]` → `new_music` внутри `*_fx`, а не отдельный `play music`.
- [ ] `[SE seN play=+K]` → `play sound <имя>`; алиас есть в `definitions`.
- [ ] Звук стоит в той же точке, что и событие источника (до/после реплики).
- [ ] Удар → `hit_fx`, а не подмена фона; у двери → `call open_door(...)`, а не `fade_fx`.
- [ ] `K` у `open_door` уникален во всём проекте.
