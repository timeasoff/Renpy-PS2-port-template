label intro:
    $ renpy.movie_cutscene("video/intro.webm")
    return

label splashscreen:
    scene black
    pause (0.5)
    scene disclaimer with fade
    pause(2)
    scene black with fade
    pause(1)
    call intro from _call_intro
    return       


label start:
    # Заглушка точки входа. Первый реальный лейбл определяется профилем проекта
    # и картой «глава ↔ источник»; не создавайте «ch0» по умолчанию.
    jump project_entry

label project_entry:
    # Stage 6 replaces the jump above with the first real part label.
    # Unreachable placeholder text is intentionally not added: an empty
    # label runner avoids inventing a scene that is not in the source.
    return
