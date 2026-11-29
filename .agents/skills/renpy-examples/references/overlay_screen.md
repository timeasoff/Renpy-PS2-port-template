# Примеры: `overlay_screen` (из ZnT1 `script-ch0.rpy` / `script-ch1_1.rpy`)

> Это **карточка титра**, а не смена фона. Иллюстрация конвенции; свои
> заголовки и `K` — из профиля и отчёта автопроверки.

```renpy
    # Карточка локации: [TITLE title(…)] → фон + подпись
    call overlay_screen("town_square_night", "Tristania") from _call_overlay_screen

    # Карточка главы: отдельный фон-оверлей, прямоугольный текст
    call overlay_screen("overlay", "Chapter One: \"Louise of Zero\"",
                        isUseBlur=False, text_mode="black") from _call_overlay_screen_4

    # Текстовый титр ПОВЕРХ текущей сцены: первого аргумента нет,
    # звук титра — voice_name из манифеста
    call overlay_screen(None, "The Pentagon that governs the five powers",
                        text_mode="white", delay=3.5,
                        sound_path="ch0_l_002") from _call_overlay_screen_2
```

Правила для агента:
- `overlay_screen` вызывают только для карточек/титров; смену фона делает `*_fx`;
- `K` в `from _call_overlay_screen_K` уникален во всём проекте, текущий максимум
  смотри в отчёте автопроверки;
- антипаттерн: вызывать `overlay_screen` на каждый `[BG stage image=…]` —
  получается слайд-шоу вместо игры;
- если в источнике титров нет, карточки быть не должно.
