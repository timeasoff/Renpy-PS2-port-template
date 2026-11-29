# Примеры: все `*_fx` (из ZnT1 `script-ch0.rpy` / `script-ch1_1.rpy`)

> Иллюстрация конвенции. Имена фонов/CG и номера BGM возьмите из профиля
> `<PROJECT>` и `image_id_map.csv`; копируйте **порядок и аргументы**.

| Источник | Оператор | Зачем |
|---|---|---|
| `[BG stage image=+K]` | `fade_fx` / `dissolve_fx` | смена фона |
| `[EVENT_CG event image=+K]` | `fade_fx(..., type="cg")` (первый) / `dissolve_fx(..., type="cg")` | CG-серия |
| `[BGM bgm play=+K]` | `new_music="t{K-1}"` внутри `*_fx` | музыка меняется вместе со сценой |
| `[LAYER white …]` | `flash_fx` | вспышка |
| `[VIBRATE vibrate(N)]` | `shake_fx(...)` | тряска |

```renpy
    # Мы уходим в чёрный и проявляем новый фон с музыкой: dissolve для фона
    $ dissolve_fx("forest", new_music="t18")

    # CG после фона: dissolve, type="cg" обязателен
    $ dissolve_fx("l_s_forest", type="cg")
    $ dissolve_fx("l_s_forest_l_speak", type="cg")   # та же серия, смена позы/реплики

    # Если на экране ещё есть спрайты, ПЕРВЫЙ CG — fade (покрывающий),
    # иначе спрайты останутся поверх картинки
    $ fade_fx("terrorist", type="cg")
    $ flash_fx("terrorist2", type="cg")              # вспышка, не смена фона

    # Фон с уже показанными спрайтами: передаём sprites=
    $ fade_fx("town_square_night", sprites=("soldier 1", "soldier 1"), mode="tall")

    # Взрыв/удар/тряска — отдельные эффекты, НЕ подмена фона
    $ blow_fx(new_music="t23", music_fadein=2)
    $ hit_fx()
    $ shake_fx(strength=5)

    # Возврат к чистому фону
    $ fade_fx("black")
    stop music fadeout 1.0
```

Правила для агента:
- `new_music` — музыка вместе со сменой сцены; отдельный `play music t{K-1}`
  допустим, когда музыку меняют без `*_fx` (начало части, гейт, выбор);
- `type="cg"` отличает CG от фона — без него изображение уйдёт в слой фона;
- если вызов `*_fx` отсутствует в части, где в JA есть `[BG]`/`[EVENT_CG]` — это пропуск.
