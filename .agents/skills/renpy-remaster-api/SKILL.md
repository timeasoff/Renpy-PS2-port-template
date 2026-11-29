---
name: renpy-remaster-api
description: Соответствие PS2 → Ren'Py для ремастера: машиночитаемая таблица соответствий PS2 → Ren'Py, сигнатуры *_fx/show_sprites/update_sympathy/overlay_screen/portrait_choice/sprite_choice, именование лейблов и частей, уникальность from _call_overlay_screen_K, а также список того, что НЕ переносится. Схема развилок/условий/симпатии проекта — справочник проекта (сверять при порте). Применять при портировании событий в .rpy, написании и проверке игрового кода части.
---

# renpy-remaster-api — соответствие PS2 → Ren'Py

Скилл отвечает на вопрос «какой оператор Ren'Py соответствует этому событию PS2
и как его подписать». Эталоны — уже портированные и утверждённые части проекта,
принятые за эталон; точный список — в профиле проекта
(`reports/project_profile.md`) и плане. **Архитектурно они не переписываются**
(`AGENTS.md` §1, `project-constraints`).

## 1. Машиночитаемая таблица соответствий PS2 → Ren'Py

Расположение таблицы — по `AGENTS.md` проекта; роль: «таблица соответствий
PS2 → Ren'Py». Колонки:

```text
id,источник_chapters,источник_events_full,renpy,статус,примечание
20,"-> next scene N","next(<scene id>,true)","jump <label>","OK","сильнейшая граница резки на части"
24,"[COFFEE]","coffee()","$ pause(1.0)","OK","сигнатуру не изобретать (решение: AGENTS.md §5)"
```

Все поддерживаемые типы событий — в этой таблице; конкретное число строк не
является константой скилла. **`статус`** — `OK` (переносится), `TOUCH` (точечно,
см. скилл `assets`), `DEFERRED` (не реализовано → пропуск с пометкой), `SKIP`
(не переносится), `CHECK` (сверить покрытие фичи перед главой). Читай таблицу
целиком перед портированием новой части; она — первичный справочник, скилл даёт
только разъяснения и сигнатуры.

Ключевые строки (id → Ren'Py):

| id | источник (JA-источник) | Ren'Py |
|---|---|---|
| 1 | `голос：текст  [voice N]` | строка `voice "<spk>"` + реплика `<spk> "…"` |
| 2 | реплика в `（…）` / говорящий `null` | строка мыслей (`th "текст"`) |
| 3 | `[BG stage image=+K, level=<level>]` | `$ fade_fx("<bg>")` / `$ dissolve_fx("<bg>")` |
| 4 | `[EVENT_CG event image=+K, level=<level>]` | `$ fade_fx("<cg>", type="cg")` (и `dissolve_fx`, `flash_fx`) |
| 6 | `[SPRITE layN image=+K, level=<level>, dir=<code>]` | `$ show_sprites((…))` |
| 10 | `[BGM bgm play=+K]` | `new_music="t{K-1}"` внутри `*_fx` **или** `play music t{K-1}` |
| 15 | `[TITLE title("…")]` | `call overlay_screen("<bg>", "Chapter …") from _call_overlay_screen_K` |
| 16 | `【選択肢】label → scene N` | `menu:` (мелкий) или `$ sprite_choice([...])` (крупный) |
| 17 | `【デート】girl → scene N` | `$ portrait_choice([...])` → `label date_<girl>_1:` |
| 19 | `【移動】place → scene N` | `menu:` или `$ sprite_choice([...])` → `label <loc>_ch<N>_<M>:` |
| 20 | `→ next scene N` | `jump <label>` |
| 21 | `【好感度】girl ±N` | `$ update_sympathy(N, char_key="<key>")` |
| 22 | `[WAIT waitTime(ms)]` | `pause(ms/1000)` |
| 23 | `[MOVIE movie(N)]` | **не реализовано** → пропустить, пометка в отчёте части |
| 24 | `[COFFEE]` | `$ pause(1.0)` |

## 2. Сигнатуры (по коду модулей механики, проверено чтением)

```python
# модуль эффектов (*_fx)
scene_fx(effect="fade", new_bg=None, duration=None, hide=None, window_hide=None,
         sprites=None, mode="normal", side=None, center_front=None, sound=None,
         hud=None, stop_music=False, music_fadeout=1.0, new_music=None,
         music_fadein=1.0, strength=None, bg_position="fullscreen", type="bg")
fade_fx   (bg=None, duration=1.0, window_hide=True, **kwargs)
dissolve_fx(bg=None, duration=0.5, window_hide=True, **kwargs)
flash_fx  (bg=None, duration=2.0, window_hide=True, **kwargs)
hit_fx    (bg=None, duration=0.35, **kwargs)
blow_fx   (bg=None, duration=0.7, **kwargs)
shake_fx  (bg=None, duration=0.7, **kwargs)

# модуль спрайтов (show_sprites)
show_sprites(chars, mode="normal", anim_in=<default "slide">, anim_out=<default = anim_in>,
             side=None, center_front=None, hide_window=False, raise_z=True,
             anim=None, emote=<default>)

# модуль симпатии (update_sympathy)
update_sympathy(value, char_key="<key>", min_val=<min>, max_val=<max>,
                up_sound="<sfx_up>", down_sound="<sfx_down>")
# конкретные границы диапазона — из модуля симпатии/профиля проекта
# (reports/project_profile.md); шаблон не фиксирует числовые константы

# экран заголовков (overlay_screen — label, не def)
label overlay_screen(scene_name=None, title_text="", show_subtitle=False,
                     text_mode='beige', delay=2.0, isUseBlur=True, sound_path=None)

# модули выборов (вызываются как $ …)
portrait_choice(choices, music=CHOICE_DEFAULT_MUSIC, background=PORTRAIT_CHOICE_BG,
                bg_position=PORTRAIT_CHOICE_BG_POS)
sprite_choice (choices, music=CHOICE_DEFAULT_MUSIC, background=SPRITE_CHOICE_BG,
               bg_position=SPRITE_CHOICE_BG_POS)
```

`value` в `update_sympathy` — **дельта** (не абсолют): `$ update_sympathy(N,
char_key="<key>")` прибавляет `N` к текущему, зажато в `min_val…max_val`.

`portrait_choice`/`sprite_choice` делают `renpy.call(target)` (а **не** `jump`):
выбранный `label` обязан заканчиваться `return`, тогда выполнение вернётся на строку
после `$ …_choice(...)` (см. комментарии в модуле выборов).

### Рабочие примеры из эталонного порта (ZnT1: `script-ch0.rpy`, `script-ch1_1.rpy`)

Ниже — реальные фрагменты готовой игры. **Имена фонов, спрайтов, голоса и
номера K — иллюстрация конвенции, а не список для вашей новеллы**: свои
значения берите из профиля `<PROJECT>` и справочника `image id → имя`.
Зато порядок операторов, args и обязательность вызовов — образец для подражания.

**Пролог (`ch0`): титульная карточка → эффект → спрайты → голос → реплика → CG**

```renpy
label ch0:
    $ tndl(None)
    stop music fadeout 2.0
    call overlay_screen("town_square_night", "Tristania") from _call_overlay_screen
    play sound sfx_0063                      # [SE se0 play=+63] → точечный перенос
    $ blow_fx(new_music="t23", music_fadein=2)
    pause(0.5)

    $ show_sprites(("soldier 1 angry"), mode="tall", anim="dissolve")
    voice "ch0_soldier_001"
    commander "Where did the explosion happen?"

    $ show_sprites(("soldier 1 angry", "soldier 1 angry"), mode="tall")
    voice "ch0_soldier_002"
    soldier "Sir—on the street facing the main avenue, multiple explosions …"

    call overlay_screen(None, "…", text_mode="white", delay=5.5,
                        sound_path="ch0_l_001") from _call_overlay_screen_1
    $ fade_fx("town_square_night", sprites=("soldier 1", "soldier 1"), mode="tall")

    call overlay_screen(None, "The Pentagon that governs the five powers",
                        text_mode="white", delay=3.5,
                        sound_path="ch0_l_002") from _call_overlay_screen_2
    $ fade_fx("terrorist", type="cg")        # первый CG после спрайтов — fade, не dissolve
    $ flash_fx("terrorist2", type="cg")
    jump ch1
```

**Глава 1 (`ch1_1`): смена фона → CG → голос → выбор → симпатия**

```renpy
    call overlay_screen("overlay", "Chapter One: \"Louise of Zero\"",
                        isUseBlur=False, text_mode="black") from _call_overlay_screen_4
    $ dissolve_fx("forest", new_music="t18")
    call overlay_screen("forest", "The Road (Highway)") from _call_overlay_screen_5
    $ dissolve_fx("l_s_forest", type="cg")
    voice "ch1_s_001"
    s "…"

    menu:                                   # 【選択肢】 → мелкий выбор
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
        $ update_sympathy(10)               # 【好感度】→ дельта, не абсолют
        $ tndl(30)                          # отдельная шкала tundere
```

**Крупные выборы (`ch1_3`, `ch1_10`): `sprite_choice` / `portrait_choice`**

```renpy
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
    ...
    return                                  # обязательно для renpy.call(target)

    $ portrait_choice([
        {"char": "louise",  "text": "Go on a date with Louise",  "target": "date_louise_1"},
        {"char": "siesta",  "text": "Go on a date with Siesta",  "target": "date_siesta_1"},
    ])
    $ fade_fx("black")
    stop music fadeout 1.0
    jump ch2
```

Вывод для порта: если в вашей части нет ни одного `*_fx`, `show_sprites`, голосовых
строк и выборов — это **недостаток порта**, а не «особенность игры». Проверяйте
наличие этих операторов по образцу выше, а не только зелёный `check_project`.

Примеры по каждому оператору — в скилле `porting-examples`:
`references/` (пояснения к `*_fx`, `overlay_screen`, `sprites_and_voice`,
`menu_and_sympathy`, `sympathy_and_tundere`, `labels_and_jumps`, `sprite_choice`,
`portrait_choice`) и `full_port/`
(целые `script-ch0.rpy` и `script-ch1_1..10.rpy` эталонного порта).

### CG и спрайты — первый CG через `fade_fx`

Если перед появлением CG на экране есть спрайты, **первый CG показывается через
`fade_fx`**, а не `dissolve_fx`: `fade` — покрывающий переход (`hide`/`hud` по
умолчанию `True`), поэтому спрайты исчезают сами. У `dissolve` `hide=False` —
спрайты останутся поверх картинки. Дальнейшие CG этой же серии можно показывать
`dissolve_fx` (спрайтов на экране уже нет). В источнике такие первые CG — fade,
не crossfade. Образцы — в эталонных частях.

### `overlay_screen` — только карточки, не «покадровый переход»

По образцу ZnT1 `script-ch0.rpy` и `script-ch1_1.rpy` `overlay_screen` вызывают
тогда, когда нужно показать **название локации/главы или титр**, а не просто
сменить фон:

```renpy
# карточка локации (`[TITLE title(…)]`)
call overlay_screen("town_square_night", "Tristania") from _call_overlay_screen
# карточка главы
call overlay_screen("overlay", "Chapter One: \"Louise of Zero\"",
                    isUseBlur=False, text_mode="black") from _call_overlay_screen_4
# текстовый титр поверх текущей сцены (фона нет)
call overlay_screen(None, "The Pentagon that governs the five powers",
                    text_mode="white", delay=3.5,
                    sound_path="ch0_l_002") from _call_overlay_screen_2
```

Смена фона/CG — это **`fade_fx` / `dissolve_fx` / `flash_fx`**, а не
`overlay_screen`. Антипаттерн: вызывать `overlay_screen` на каждый
`[BG stage image=…]` — в порте получается «слайд-шоу» вместо игры. Проверяйте
отношение: на часть должно быть столько карточек, сколько реально титров в
источнике; остальные смены сцены идут через `*_fx`.

### `from _call_overlay_screen_K` — уникальность

* Каждый `call overlay_screen(...)` в `.rpy` получает **собственный** суффикс `K`;
  дубликат падает при компиляции (проверяется как **E2** в автопроверке проекта).
* Текущий занятый максимум и следующий свободный `K` всегда смотри в отчёте
  автопроверки (`overlay K: max=… next_free=…`), не в памяти.
* Старые вызовы с текстовыми суффиксами (не цифрой) — не плоди; используй
  строго `_call_overlay_screen_<число>`.

### Условия и выборы — образцы

```renpy
# мелкий выбор (【選択肢】)
$ choice_result = None
menu:
    "<вариант A>":
        $ choice_result = "a"
    "<вариант B>":
        $ choice_result = "b"
    "<вариант C>":
        $ choice_result = "c"
if choice_result == "a":
    ...
elif choice_result == "b":
    ## симпатия не меняется
    ...
else:
    "ERR"

# крупный выбор локации (【移動】)
$ sprite_choice([
    {"char": "<key>", "text": "<вариант A>", "target": "<loc>_ch<N>_<M>"},
    {"char": "<key>", "text": "<вариант B>", "target": "<loc>_ch<N>_<M>"},
    {"text": "<вариант C>", "target": "<loc>_ch<N>_<M>"},
])
jump ch<N>_<M+1>
```

`target` — имя `label`, оно должно существовать (проверяется **E7**).

## 3. Именование (принятый стандарт, не изобретать)

```text
файлы      script-ch<N>[_<M>].rpy
лейблы     ch<N> — часть 1; ch<N>_2, ch<N>_3, … — остальные
локации    <loc>_ch<N>_<M>
даты       date_<girl>_1
голоса     ch<N>_<spk>_<NNN>        (часть 1)
           ch<N>.<M>_<spk>_<NNN>    (части 2+)
связка     последний оператор части — jump ch<N>_<M+1>
           нижняя часть последней части главы — переход к следующему режиму/сцене
           по соглашению проекта
```

`call overlay_screen(...) from _call_overlay_screen_K` — `K` уникален **во всём проекте**.

## 4. Что НЕ переносится и чем заменяется

| вызов PS2 | решение |
|---|---|
| `waitAction`, `waitSEStop`, `waitLoad`, `sync`, `create`, `setZoom`, `setRotate`, `setAffineOrigin`, `swapLayers`, `screenShow`, `msgon/msgoff`, `beginSkip/endSkip` | не переносятся; одна строка в отчёте части (чтобы не пересматриваться на каждой главе) |
| `movie(N)` (`[MOVIE movie(N)]`) | **не реализовано** → пропустить, пометка `MOVIE not ported` в отчёте части, если видеофайл не добавлен |
| `coffee()` (`[COFFEE]`) | `$ pause(1.0)`; сигнатуру не изобретать |
| `item(...)` | система инвентаря: сверить покрытие перед главой (статус `CHECK`) |
| `battle*`, `battleInit`, `battleEnemy` | система боя: сверить покрытие перед главой (статус `CHECK`) |
| `[LAYER white …]` | вспышка → `flash_fx`; остальные слои → `flash_fx`/переход по образцу эталона; точечные `x=/y=/setPos/setOpacity/setLevel` не копируются |
| `[TRANS trans("<тип>", N)]` | встроен в `*_fx(duration=N/1000)`; другие переходы уточнять по источнику |
| `[SE seN play=+K]` | `play sound <имя>` — точечно, см. скилл `assets` |
| `[VIBRATE vibrate(N)]` | `$ shake_fx(...)` |

`waitTime(ms)` → `pause(ms/1000)` переносится (соответствующая строка таблицы).

## 5. `dir`, `level`, `x/y` — информативны, но не копируются

* `dir=<code>` — код входа спрайта в PS2; направление слайдов в ремастере считает
  сам `show_sprites` (`anim=`, `side=`). Образцы: `anim="dissolve"` / `anim="slide"`.
* `level`: числовые значения слоёв (фон/CG/спрайты/`white`) **уточняются из
  источника и профиля проекта (`reports/project_profile.md`)**; шаблон не
  фиксирует конкретные числа. Порядок слоёв в Ren'Py задаёт `show_sprites` сам.
* Точечные `[SPRITE layN x=<x>, y=<y>]` → `show_sprites(..., side="left"/"right")`;
  сдвиг обычно опускается.

## 6. Словари

**Симпатия** `like(<героиня>, N)` → `update_sympathy(N, char_key="<key>")`; `char_key`
только из набора персонажей проекта (см. канон симпатий); диапазон — из модуля
симпатии/профиля проекта (`reports/project_profile.md`), шаблон не фиксирует
конкретные значения.

**Говорящие → код символа** — только по таблице говорящих проекта (`characters`):
коды не перечисляются в этом скилле, новые коды заводятся по правилу скилла
`voice-workflow`. Говорящего без кода завести **до** первой реплики им.

## 7. Порядок действий при портировании события

1. Найти событие в JA-источнике, уточнить аргументы в `events_full`.
2. Свериться со строкой таблицы соответствий PS2 → Ren'Py (статус → можно/точечно/нельзя).
3. **Сверить развилку со схемой развилок проекта**: есть ли у этой сцены меню/условие,
   какое именно условие, какие суммы симпатии на ветках и какой целевой лейбл —
   по разделу портированных сцен или по инвентарю источника. Расхождение порта со
   справочником → запись в журнал решений; правки самого справочника — той же
   порцией (он производный, канон — JA).
4. Взять сигнатуру из §2 этого скилла, имя ассета — из справочника `image id → имя`
   (генератор справочника id обновляет справочник), BGM — только `t{K-1}`.
   Если у id ещё нет заполненного `filename` — пиши **заглушку самим id**:
   `$ fade_fx("id(K)")`, `$ dissolve_fx("id(K)", type="cg")`. Имя «на глазок»
   запрещено; замена после заполнения справочника — утилита подстановки имён
   (ловят E10/W6).
5. Написать оператор в порядке: `*_fx` → `voice` → реплика → `menu`/`*_choice` → `jump`.
6. Прогнать автопроверку проекта (E1/E2/E7/E10 ловят ошибки кода).
