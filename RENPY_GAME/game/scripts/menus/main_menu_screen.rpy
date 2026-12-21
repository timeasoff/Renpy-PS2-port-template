
## Main Menu screen ############################################################
##
## Used to display the main menu when Ren'Py starts.
##
## https://www.renpy.org/doc/html/screen_special.html#main-menu

screen main_menu():
    tag menu

    add gui.main_menu_background:
        xalign 0.5
        yalign 0.5
        fit "cover"

    frame:
        style "main_menu_frame"

    if renpy.variant("touch"):
        add touch_menu_border_strip pos (490, 0) xysize (42, 1080)
    else:
        add menu_border_strip pos (448, 0) xysize (42, 1080)

    use navigation

    if config.developer and not renpy.session.get("gui_warning_dismissed"):
        if not (_main_menu_art and _game_menu_art and config.window_icon):
            $ touch_warning = renpy.variant("touch")
            frame:
                align (0.80 if touch_warning else 0.72, 0.5)
                xsize (1180 if touch_warning else 1050)
                padding (2, 2)
                background Solid("#df8a36")
                frame:
                    xfill True
                    background Solid("#fffdf9")
                    padding (48, 40)
                    vbox:
                        spacing 16
                        text "РЕЖИМ РАЗРАБОТЧИКА" size (31 if touch_warning else 23) color "#9b5012"
                        text "Не хватает графики интерфейса" size (51 if touch_warning else 42) color "#24375a"
                        text "Добавьте файлы в папку проекта" size (37 if touch_warning else 28) color "#36465a"
                        text "RENPY_GAME/game/gui/project_specific/" size (40 if touch_warning else 32) color "#245d8f"
                        if not _main_menu_art:
                            text "main_menu.webp — фон главного меню" size (37 if touch_warning else 28) color "#24375a"
                        if not _game_menu_art:
                            text "game_menu.webp — фон игрового меню" size (37 if touch_warning else 28) color "#24375a"
                        if not config.window_icon:
                            text "window_icon.png — иконка окна" size (37 if touch_warning else 28) color "#24375a"
                        text "Можно играть без этих файлов. Добавив их, перезапустите игру." size (35 if touch_warning else 26) color "#465469"
                        textbutton "Скрыть до перезапуска":
                            action SetDict(renpy.session, "gui_warning_dismissed", True)
                            background Solid("#285a84")
                            hover_background Solid("#3874a3")
                            padding ((36, 24) if touch_warning else (24, 12))
                            text_color "#ffffff"
                            text_size (35 if touch_warning else 26)

style main_menu_frame is empty
style main_menu_vbox is vbox
style main_menu_text is gui_text
style main_menu_title is main_menu_text
style main_menu_version is main_menu_text

style main_menu_frame:
    xsize 280
    yfill True

    background Transform(Crop((0, 0, 416, 1080), "gui/overlay/main_menu.png"), xysize=(468, 1080))

style main_menu_vbox:
    xalign 1.0
    xoffset -30
    xmaximum 1200
    yalign 1.0
    yoffset -30

style main_menu_text:
    properties gui.text_properties("main_menu", accent=True)

style main_menu_title:
    properties gui.text_properties("title")

style main_menu_version:
    properties gui.text_properties("version")

