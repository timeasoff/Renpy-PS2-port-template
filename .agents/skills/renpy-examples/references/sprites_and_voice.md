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

Правила для агента:
- каждый `[voice N]` → ровно одна строка `voice "…"`; число совпадает с репликами;
- `voice` ставится перед репликой, а не перед эффектом и не после неё;
- `show_sprites` вызван — значит спрайт должен быть виден в нужной сцене;
- тег спрайта (`"<спк> 1 angry"`) должен быть зарегистрирован в справочнике id.
