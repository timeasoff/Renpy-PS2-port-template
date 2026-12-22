# Phone and tablet layouts. All dimensions use the game's 1920 × 1080 canvas.
# Keep the desktop artwork's edges intact when expanding touch targets.
define touch_menu_border_strip = menu_border_strip

style touch_button is button:
    background menu_button_idle
    hover_background menu_button_hover
    selected_background menu_button_selected
    selected_hover_background menu_button_selected_hover
    padding (20, 6)
    ysize 110

style touch_button_text is button_text:
    size 40
    color "#382818"
    selected_color "#ffffff"
    hover_color "#ffffff"
    selected_hover_color "#ffffff"
    insensitive_color "#695949"
    align (0.5, 0.5)
    text_align 0.5

style touch_option is touch_button:
    xfill True

style touch_option_text is touch_button_text:
    xalign 0.0

style touch_navigation_button is touch_button:
    xysize (406, 96)
    padding (26, 6)
    background nav_button_idle
    hover_background nav_button_hover
    selected_background nav_button_selected
    selected_hover_background nav_button_selected_hover

style touch_navigation_button_text is touch_button_text:
    size 41
    color "#493321"
    selected_color "#ffffff"
    hover_color "#493321"
    selected_hover_color "#ffffff"
    align (0.5, 0.5)
    text_align 0.5

# Кнопка «Вернуться» в touch-игровом меню — тот же плоский стиль, что у бокового меню.
style touch_return_button is touch_button:
    background nav_button_idle
    hover_background nav_button_hover
    selected_background nav_button_selected
    selected_hover_background nav_button_selected_hover

style touch_return_button_text is touch_button_text:
    color "#493321"
    hover_color "#493321"
    selected_color "#ffffff"
    selected_hover_color "#ffffff"

# Плоский стиль кнопок экрана настроек (touch) — та же палитра, что у бокового меню.
style touch_pref_option is touch_option:
    background nav_button_idle
    hover_background nav_button_hover
    selected_background nav_button_selected
    selected_hover_background nav_button_selected_hover

style touch_pref_option_text is touch_option_text:
    color "#493321"
    hover_color "#493321"
    selected_idle_color "#ffffff"
    selected_hover_color "#ffffff"

style main_menu_frame:
    variant "touch"
    xsize 510
    background menu_paper

screen game_menu(title, scroll=None, yinitial=0.0, spacing=0):
    variant "touch"
    add (gui.main_menu_background if main_menu else gui.game_menu_background):
        align (0.5, 0.5)
        fit "cover"
    add menu_paper
    add touch_menu_border_strip pos (490, 0) xysize (42, 1080)
    use navigation
    textbutton _("Return"):
        action Return()
        style "touch_return_button"
        pos (46, 946)
        xsize 406
    text title size 56 color "#523727" pos (560, 36)
    fixed:
        pos (560, 158)
        xysize (1300, 874)
        if scroll:
            viewport:
                yinitial yinitial
                draggable True
                mousewheel True
                pagekeys True
                scrollbars "vertical"
                side_yfill True
                vbox:
                    xsize 1250
                    spacing spacing
                    transclude
        else:
            transclude
    if main_menu:
        key "game_menu" action ShowMenu("main_menu")

style vscrollbar:
    variant "touch"
    xsize 18
    base_bar Solid("#e8d5be")
    thumb Solid("#b08359")
    unscrollable "hide"

style touch_heading is gui_text:
    size 41
    color "#523727"

style touch_track is bar:
    xsize 690
    ysize 64
    base_bar None
    left_bar Solid("#b08359")
    right_bar Solid("#e8d5be")
    thumb Solid("#806a3d", xysize=(34, 64))
    hover_thumb Solid("#624d2f", xysize=(34, 64))
    thumb_offset 17

screen touch_control(caption, preference, sample=None):
    vbox:
        hbox:
            spacing 18
            text caption style "touch_heading" yalign 0.5
            if sample:
                textbutton _("Test") action Play(preference.split()[0], sample) style "touch_button" ysize 70
        bar value Preference(preference) style "touch_track"

screen preferences():
    variant "touch"
    tag menu
    use game_menu(_("Preferences")):
        vbox:
            spacing 10
            xsize 510
            text _("Language") style "touch_heading"
            for caption, lang in (("English", None), ("Русский", "russian"), ("日本語", "japanese")):
                textbutton caption action Language(lang) style "touch_pref_option" ysize 96
            text _("Skip") style "touch_heading"
            textbutton _("All Text") action Preference("skip", "toggle") style "touch_pref_option" ysize 96
            textbutton _("After Choices") action Preference("after choices", "toggle") style "touch_pref_option" ysize 96
            textbutton _("Transitions") action InvertSelected(Preference("transitions", "toggle")) style "touch_pref_option" ysize 96
        fixed:
            xpos 594
            xsize 690
            vbox:
                spacing 36
                use touch_control(_("Text Speed"), "text speed")
                use touch_control(_("Auto-Forward Time"), "auto-forward time")
                if config.has_music:
                    use touch_control(_("Music Volume"), "music volume")
            vbox:
                ypos 454
                spacing (15 if config.sample_sound or config.sample_voice else 36)
                if config.has_sound:
                    use touch_control(_("Sound Volume"), "sound volume", config.sample_sound)
                if config.has_voice:
                    use touch_control(_("Voice Volume"), "voice volume", config.sample_voice)
                if config.has_music or config.has_sound or config.has_voice:
                    textbutton _("Mute All") action Preference("all mute", "toggle") style "touch_pref_option" xsize 690

screen touch_dialogue_icon(icon, caption, command, position):
    button:
        style "touch_dialogue_icon_button"
        pos position
        alt caption
        action command
        add ("gui/phone/button/dialogue_" + icon + ".png") align (0.5, 0.5)

style touch_dialogue_icon_button is touch_button:
    xysize (120, 120)
    padding (0, 0)

style about_text:
    variant "touch"
    size 39
    color ink
    xmaximum 1240

style about_label_text:
    variant "touch"
    size 46
    xmaximum 1240

# The list scrolls instead of placing the first choices off screen.
screen choice(items):
    variant "touch"
    zorder 150
    viewport:
        align (0.5, 0.5)
        xsize 1392
        ymaximum 932
        yfill False
        draggable True
        mousewheel True
        vbox:
            spacing 20
            for item in items:
                textbutton item.caption action item.action style "choice_button"

# On a touchscreen there is no hover preview. Keep the caption on each card.
screen portrait_choice_screen(choices, background, bg_position="center"):
    variant "touch"
    modal True
    zorder 100


    # Фон показываем ТОЙ ЖЕ трансформой, что и в диалогах (bg_center и т.п.) -
    # разрешение/перспектива совпадают с предыдущей сценой, без "скачка".
    add (background or CHOICE_BLACK_IMAGE) at _choice_bg_transform(bg_position)

    if bg_position == "vignette":
        add "border" at border_left
        add "border" at border_right

    # Ряд портретов - карточками фиксированного размера (не на весь экран).
    # Чуть выше центра (PORTRAIT_ROW_YALIGN), чтобы не наезжали на нижний бар.

    # Allow longer rows to be dragged horizontally.
    viewport:
        align (0.5, 0.5)
        xsize min(1420, max(1, len(choices) * (PORTRAIT_W + 20) - 20))
        xfill False
        yfill False
        draggable True
        mousewheel "horizontal"
        has hbox
        spacing 20
        for ch in choices:
            button:
                style "portrait_card"
                xysize (PORTRAIT_W, PORTRAIT_H + 124)
                action Return(ch["target"])
                vbox:
                    spacing 18
                    $ portrait = char_data.get(ch["char"], {}).get("portrait_choice") or char_data.get(ch["char"], {}).get("portrait_choise")
                    if portrait and renpy.loadable(portrait):
                        add portrait xysize (PORTRAIT_W, PORTRAIT_H) fit "contain"
                    else:
                        add Solid("#D4AF8C") xysize (PORTRAIT_W, PORTRAIT_H)
                    frame:
                        style "portrait_caption"
                        text ch["text"] style "touch_button_text" size 30 align (0.5, 0.5)

style portrait_card is button:
    padding (0, 0)
    background None
    hover_background None

style portrait_caption is empty:
    xsize PORTRAIT_W
    ysize 106
    idle_background menu_button_idle
    hover_background menu_button_hover

style choice_button:
    variant "touch"
    xsize 1392
    ysize None
    yminimum 120
    padding (42, 18)
    background menu_button_idle
    hover_background menu_button_hover

style choice_button_text:
    variant "touch"
    size 45
    color "#382818"
    hover_color "#ffffff"
    align (0.5, 0.5)
    text_align 0.5

style confirm_frame:
    variant "touch"
    padding (70, 56)
    xmaximum 1500

style confirm_prompt_text:
    variant "touch"
    size 44

style confirm_button:
    variant "touch"
    background menu_button_idle
    hover_background menu_button_hover
    xysize (380, 126)

style confirm_button_text:
    variant "touch"
    size 44
    align (0.5, 0.5)
    color "#382818"
    hover_color "#ffffff"

style nvl_window:
    variant "touch"
    background "gui/phone/nvl.png"

# Preserve the original page capacity (four phone slots, six tablet slots).
screen file_slots(title):
    variant "touch"
    default page_name_value = FilePageNameInputValue(pattern=_("Page {}"), auto=_("Automatic saves"), quick=_("Quick saves"))
    use game_menu(title):
        button:
            style "touch_option"
            xsize 670
            ysize 94
            key_events True
            action page_name_value.Toggle()
            input value page_name_value size 38 color ink yalign 0.5
        if config.has_sync:
            textbutton (_("Upload Sync") if CurrentScreenName() == "save" else _("Download Sync")):
                action (UploadSync() if CurrentScreenName() == "save" else DownloadSync())
                style "touch_option"
                text_size 33
                xalign 1.0
                xsize 620
                ysize 94
        grid gui.file_slot_cols gui.file_slot_rows:
            ypos 142
            xspacing 20
            yspacing 32
            for slot in range(1, gui.file_slot_cols * gui.file_slot_rows + 1):
                button:
                    style "mobile_slot"
                    action FileAction(slot)
                    alternate FileDelete(slot)
                    key "save_delete" action FileDelete(slot)
                    vbox:
                        xalign 0.5
                        yalign 0.0
                        fixed:
                            xalign 0.5
                            xysize (352, 198)
                            add empty_slot xysize (352, 198)
                            add FileScreenshot(slot) xysize (352, 198)
                        text FileTime(slot, format="{#file_time}%d.%m.%Y   %H:%M", empty=_("empty slot")) size 34 color ink xalign 0.5
                        text FileSaveName(slot) size 30 xalign 0.5 color ink
        hbox:
            yalign 1.0
            xalign 0.5
            style_prefix "mobile_page"
            spacing 9
            textbutton _("<") action FilePagePrevious()
            key "save_page_prev" action FilePagePrevious()
            if config.has_autosave:
                textbutton _("{#auto_page}A") action FilePage("auto")
            if config.has_quicksave:
                textbutton _("{#quick_page}Q") action FilePage("quick")
            for page in range(1, 10):
                textbutton "[page]" action FilePage(page)
            textbutton _(">") action FilePageNext()
            key "save_page_next" action FilePageNext()

style mobile_page_button is touch_button:
    xysize (90, 102)
    padding (0, 0)
    background menu_button_idle
    hover_background menu_button_hover
    selected_background menu_button_selected
    selected_hover_background menu_button_selected_hover

style mobile_page_button_text is touch_button_text:
    color ink
    selected_color "#ffffff"
    hover_color "#ffffff"
    selected_hover_color "#ffffff"

style mobile_slot is button:
    xysize ((1300 - (gui.file_slot_cols - 1) * 20) // gui.file_slot_cols, 278)
    padding (12, 8)
    background slot_idle
    hover_background slot_hover

screen history():
    variant "touch"
    tag menu
    predict False
    use game_menu(_("History"), scroll="viewport", yinitial=1.0, spacing=32):
        for h in _history_list:
            vbox:
                if h.who:
                    text h.who substitute False size 41 color ink
                text renpy.filter_text_tags(h.what, allow=gui.history_allow_tags) substitute False size 40 xmaximum 1210 color ink
        if not _history_list:
            text _("The dialogue history is empty.") size 40


screen sprite_choice_screen(choices, background, default_sprite, bg_position="center"):
    variant "touch"
    modal True
    zorder 100
    default current_sprite = default_sprite
    add (background or CHOICE_BLACK_IMAGE) at _choice_bg_transform(bg_position)
    if current_sprite:
        add current_sprite at _pc_sprite_swap
    viewport:
        pos (104, 100)
        xysize (900, 880)
        draggable True
        mousewheel True
        vbox:
            spacing 18
            for ch in choices:
                textbutton ch["text"]:
                    style "choice_button"
                    xsize 900
                    action Return(ch["target"])
                    hovered SetScreenVariable("current_sprite", _choice_sprite_of(ch))

