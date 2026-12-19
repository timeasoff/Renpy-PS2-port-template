label intro:
    # Файл видео поставляется медиа-архивом: пока его нет, клип не запускается.
    if renpy.loadable("video/intro.webm"):
        $ renpy.movie_cutscene("video/intro.webm")
    return

label splashscreen:
    scene black
    pause (0.5)
    # Заставка-дисклеймер в чистом шаблоне отсутствует. Чтобы её показывать,
    # зарегистрируйте image-объявление в definitions.rpy и верните сцену:
    #   scene disclaimer with fade
    #   pause(2)
    scene black with fade
    pause(1)
    call intro from _call_intro
    return


label start:
    # Точка входа берёт первый лейбл из профиля проекта. После порта первой
    # части установите config.first_part_label (например, "ch1") в options.rpy.
    if getattr(config, "first_part_label", None):
        jump expression config.first_part_label
    if config.developer:
        jump ch1
    "Точка входа не настроена: укажите config.first_part_label в options.rpy согласно профилю <PROJECT>."
    return
