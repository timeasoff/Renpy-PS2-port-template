# Phone and tablet layouts. All dimensions use the game's 1920 × 1080 canvas.
# Keep the desktop artwork's edges intact when expanding touch targets.
define touch_idle = Frame("gui/phone/button/choice_idle_background.png", 25, 14)
define touch_hover = Frame("gui/phone/button/choice_hover_background.png", 25, 14)
define touch_marker = Transform("gui/phone/button/radio_selected_foreground.png", xysize=(38, 90), yalign=0.5)

style touch_button is button:
    background touch_idle
    hover_background touch_hover
    selected_background touch_hover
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
    background Frame("gui/phone/button/idle_background.png", 10, 10)
    hover_background Frame("gui/phone/button/hover_background.png", 10, 10)
    selected_background None
    selected_foreground touch_marker
    padding (48, 4)
    xfill True

style touch_option_text is touch_button_text:
    xalign 0.0
    color "#2e3b6b"
    selected_color "#225b89"
    hover_color "#3874a3"
    selected_hover_color "#225b89"

style navigation_button:
    variant "touch"
    xysize (406, 116)
    padding (26, 6)
    background Frame("gui/phone/button/idle_background.png", 10, 10)
    hover_background Frame("gui/phone/button/hover_background.png", 10, 10)
    selected_background Frame("gui/phone/button/idle_background.png", 10, 10)
    selected_foreground touch_marker

style navigation_button_text:
    variant "touch"
    size 41
    color "#213e61"
    selected_color "#28638d"
    hover_color "#245579"
    selected_hover_color "#28638d"
    align (0.0, 0.5)
    text_align 0.0

style main_menu_frame:
    variant "touch"
    xsize 500
    background Frame(Crop((0, 0, 420, 1080), "gui/phone/overlay/main_menu.png"), 8, 8)

screen game_menu(title, scroll=None, yinitial=0.0, spacing=0):
    variant "touch"
    add (gui.main_menu_background if main_menu else gui.game_menu_background):
        align (0.5, 0.5)
        fit "cover"
    # Widen only the left pane by 80. Preserve the four-pixel divider.
    add Frame(Crop((0, 0, 1840, 1080), "gui/phone/overlay/game_menu.png"), 8, 8, 1424, 8) xysize (1920, 1080)
    use navigation
    textbutton _("Return"):
        action Return()
        style "touch_button"
        pos (46, 918)
        xsize 406
    text title size 56 color "#204e73" pos (560, 36)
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
    base_bar Frame("gui/phone/scrollbar/vertical_idle_bar.png", 3, 3)
    thumb Frame("gui/phone/scrollbar/vertical_idle_thumb.png", 3, 3)
    unscrollable "hide"

style touch_heading is gui_text:
    size 41
    color "#235779"

style touch_track is bar:
    xsize 690
    ysize 64
    base_bar Frame("gui/phone/slider/horizontal_idle_bar.png", 8, 8)
    thumb Transform("gui/phone/slider/horizontal_idle_thumb.png", xysize=(40, 64))
    thumb_offset 0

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
            spacing 12
            xsize 510
            text _("Language") style "touch_heading"
            for caption, lang in (("English", None), ("Русский", "russian"), ("日本語", "japanese")):
                textbutton caption action Language(lang) style "touch_option"
            null height 6
            text _("Skip") style "touch_heading"
            textbutton _("All Text") action Preference("skip", "toggle") style "touch_option"
            textbutton _("After Choices") action Preference("after choices", "toggle") style "touch_option"
            textbutton _("Transitions") action InvertSelected(Preference("transitions", "toggle")) style "touch_option"
        vbox:
            xpos 594
            spacing (16 if config.sample_sound or config.sample_voice else 24)
            use touch_control(_("Text Speed"), "text speed")
            use touch_control(_("Auto-Forward Time"), "auto-forward time")
            if config.has_music:
                use touch_control(_("Music Volume"), "music volume")
            if config.has_sound:
                use touch_control(_("Sound Volume"), "sound volume", config.sample_sound)
            if config.has_voice:
                use touch_control(_("Voice Volume"), "voice volume", config.sample_voice)
            if config.has_music or config.has_sound or config.has_voice:
                textbutton _("Mute All") action Preference("all mute", "toggle") style "touch_option" xsize 690

# Keep controls inside the dialogue screen. They disappear with the text during
# effects and the unobstructed CG pause, even if an effect changed quick_menu.
screen say(who, what):
    variant "touch"
    if not renpy.get_screen("choice"):
        window:
            id "window"
            style "window"
            has vbox
            if who:
                window:
                    id "namebox"
                    style "namebox"
                    text who id "who" style "say_label"
            text what id "what" style "say_dialogue"
            hbox:
                style_prefix "touch_quick"
                spacing 12
                textbutton _("Back") action Rollback()
                textbutton _("History") action ShowMenu("history")
                textbutton _("Skip") action Skip() alternate Skip(fast=True, confirm=True)
                textbutton _("Auto") action Preference("auto-forward", "toggle")
                textbutton _("Menu") action ShowMenu("save")

style touch_quick_button is touch_button:
    xysize (340, 108)
    background Frame("gui/phone/button/quick_idle_background.png", 8, 8)
    hover_background touch_hover
    selected_background touch_hover

style touch_quick_button_text is touch_button_text:
    size 39
    color "#382818"

style window:
    variant "touch"
    xfill True
    ysize None
    yfill False
    padding (86, 20, 86, 28)
    yalign 1.0
    background Frame(Crop((324, 0, 1272, 277), "gui/phone/textbox.png"), 72, 48)

style thought_window is window:
    variant "touch"

style namebox:
    variant "touch"
    xanchor 0.0
    pos (0, 0)
    padding (0, 0)
    xsize 1700
    ysize 66

style say_label:
    variant "touch"
    xalign 0.0
    outlines []
    size 48
    color "#21587f"
    yalign 0.5

style say_dialogue:
    variant "touch"
    pos (0, 0)
    xsize 1748
    yminimum 148
    size 45
    color "#182f47"
    adjust_spacing False

style about_text:
    variant "touch"
    size 39
    color "#263d53"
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
        xysize (1620, 932)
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
    add (background or CHOICE_BLACK_IMAGE) at _choice_bg_transform(bg_position)
    if bg_position == "vignette":
        add "border" at border_left
        add "border" at border_right
    viewport:
        align (0.5, 0.5)
        xysize (1540, 900)
        draggable True
        mousewheel True
        vbox:
            spacing 18
            for ch in choices:
                $ data = char_data.get(ch["char"], {})
                $ portrait = data.get("portrait_choice")
                button:
                    style "choice_button"
                    xsize 1540
                    action Return(ch["target"])
                    hbox:
                        spacing 40
                        if portrait and renpy.loadable(portrait):
                            add portrait xysize (182, 170) fit "cover" yalign 0.0
                        else:
                            text _(data.get("name") or ch["char"]) color "#24375a" size 40 xsize 300 yalign 0.5
                        text ch["text"] style "choice_button_text" xmaximum 1080 yalign 0.5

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

style choice_button:
    variant "touch"
    xsize 1620
    ysize None
    yminimum 120
    padding (42, 18)
    background touch_idle
    hover_background touch_hover

style choice_button_text:
    variant "touch"
    size 45
    color "#382818"
    hover_color "#ffffff"
    align (0.5, 0.5)
    text_align 0.5

style confirm_frame:
    variant "touch"
    background Frame("gui/phone/frame.png", 85, 60)
    padding (70, 56)
    xmaximum 1500

style confirm_prompt_text:
    variant "touch"
    size 44
    color "#ffffff"

style confirm_button:
    variant "touch"
    background touch_idle
    hover_background touch_hover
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
            input value page_name_value size 38 color "#245577" yalign 0.5
        if config.has_sync:
            textbutton (_("Upload Sync") if CurrentScreenName() == "save" else _("Download Sync")):
                action (UploadSync() if CurrentScreenName() == "save" else DownloadSync())
                style "touch_option"
                text_size 33
                xalign 1.0
                xsize 620
                ysize 94
        grid gui.file_slot_cols gui.file_slot_rows:
            ypos 100
            spacing 20
            for slot in range(1, gui.file_slot_cols * gui.file_slot_rows + 1):
                button:
                    style "mobile_slot"
                    action FileAction(slot)
                    alternate FileDelete(slot)
                    key "save_delete" action FileDelete(slot)
                    vbox:
                        xalign 0.5
                        fixed:
                            xalign 0.5
                            xysize (352, 198)
                            add Crop((15, 15, 384, 216), "gui/phone/button/slot_idle_background.png") xysize (352, 198)
                            add FileScreenshot(slot) xysize (352, 198)
                        text FileTime(slot, format="{#file_time}%d.%m.%Y   %H:%M", empty=_("empty slot")) size 34 color "#203f5b" xalign 0.5
                        text FileSaveName(slot) size 30 xalign 0.5 color "#203f5b"
        hbox:
            yalign 1.0
            xalign 0.5
            style_prefix "mobile_page"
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
    xysize (98, 102)
    padding (0, 0)
    background Frame("gui/phone/button/idle_background.png", 5, 5)
    hover_background Frame("gui/phone/button/hover_background.png", 5, 5)
    selected_background touch_idle

style mobile_page_button_text is touch_button_text:
    color "#2e3b6b"
    selected_color "#452d1d"
    hover_color "#3874a3"
    selected_hover_color "#452d1d"

style mobile_slot is button:
    xysize ((1300 - (gui.file_slot_cols - 1) * 20) // gui.file_slot_cols, 310)
    padding (12, 8)
    background None
    hover_background None

screen history():
    variant "touch"
    tag menu
    predict False
    use game_menu(_("History"), scroll="viewport", yinitial=1.0, spacing=32):
        for h in _history_list:
            vbox:
                if h.who:
                    text h.who substitute False size 41 color "#245577"
                text renpy.filter_text_tags(h.what, allow=gui.history_allow_tags) substitute False size 40 xmaximum 1210 color "#24375a"
        if not _history_list:
            text _("The dialogue history is empty.") size 40

