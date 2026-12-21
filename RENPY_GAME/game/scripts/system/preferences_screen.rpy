
## Preferences screen ##########################################################
##
## The preferences screen allows the player to configure the game to better suit
## themselves.
##
## https://www.renpy.org/doc/html/screen_special.html#preferences

screen preferences():

    tag menu

    use game_menu(_("Preferences"), scroll="viewport"):

        vbox:

            hbox:
                box_wrap True

                if renpy.variant("pc") or renpy.variant("web"):

                    vbox:
                        style_prefix "radio"
                        label _("Display")
                        textbutton _("Window") action Preference("display", "window")
                        textbutton _("Fullscreen") action Preference("display", "fullscreen")

                vbox:
                    style_prefix "check"
                    label _("Skip")
                    textbutton _("All Text") action Preference("skip", "toggle")
                    textbutton _("After Choices") action Preference("after choices", "toggle")
                    textbutton _("Transitions") action InvertSelected(Preference("transitions", "toggle"))

                vbox:
                    style_prefix "radio"
                    label _("Language")
                    textbutton "English" action [
                        Language(None),
                    ]
                    textbutton "Русский" action [
                        Language("russian"),
                    ]
                    textbutton "日本語" action [
                        Language("japanese"),
                    ]


                ## Additional vboxes of type "radio_pref" or "check_pref" can be
                ## added here, to add additional creator-defined preferences.

            null height (4 * gui.pref_spacing)

            hbox:
                style_prefix "slider"
                box_wrap True

                vbox:

                    label _("Text Speed")

                    bar value Preference("text speed")

                    label _("Auto-Forward Time")

                    bar value Preference("auto-forward time")

                vbox:

                    if config.has_music:
                        label _("Music Volume")

                        hbox:
                            bar value Preference("music volume")

                    if config.has_sound:

                        label _("Sound Volume")

                        hbox:
                            bar value Preference("sound volume")

                            if config.sample_sound:
                                textbutton _("Test") action Play("sound", config.sample_sound)


                    if config.has_voice:
                        label _("Voice Volume")

                        hbox:
                            bar value Preference("voice volume")

                            if config.sample_voice:
                                textbutton _("Test") action Play("voice", config.sample_voice)

                    if config.has_music or config.has_sound or config.has_voice:
                        null height gui.pref_spacing

                        textbutton _("Mute All"):
                            action Preference("all mute", "toggle")
                            style "mute_all_button"

style pref_label is gui_label
style pref_label_text is gui_label_text
style pref_vbox is vbox

style radio_label is pref_label
style radio_label_text is pref_label_text
style radio_button is pref_toggle_button
style radio_button_text is pref_toggle_button_text
style radio_vbox is pref_vbox

style check_label is pref_label
style check_label_text is pref_label_text
style check_button is pref_toggle_button
style check_button_text is pref_toggle_button_text
style check_vbox is pref_vbox

style slider_label is pref_label
style slider_label_text is pref_label_text
style slider_slider is gui_slider
style slider_button is gui_button
style slider_button_text is gui_button_text
style slider_pref_vbox is pref_vbox

style mute_all_button is check_button
style mute_all_button_text is check_button_text

style pref_label:
    top_margin 20
    bottom_margin 10

style pref_label_text:
    yalign 1.0
    color "#523727"

style pref_vbox:
    xsize 338

style pref_toggle_button is gui_button:
    background Frame("gui/button/choice_idle_background.png", 25, 14)
    hover_background Frame("gui/button/choice_hover_background.png", 25, 14)
    selected_background Frame("gui/button/choice_hover_background.png", 25, 14)
    xysize (315, 60)
    padding (24, 6)

style pref_toggle_button_text is gui_button_text:
    size 32
    color "#382818"
    hover_color "#ffffff"
    selected_color "#ffffff"
    selected_hover_color "#ffffff"

style radio_vbox:
    spacing gui.pref_button_spacing

style check_vbox:
    spacing gui.pref_button_spacing

style slider_slider:
    xsize 525
    ysize 38
    base_bar None
    left_bar Solid("#b08359")
    right_bar Solid("#e8d5be")
    thumb Frame("gui/button/choice_hover_background.png", 6, 6, xsize=22, ysize=38)
    thumb_offset 11

style slider_button:
    properties gui.button_properties("slider_button")
    yalign 0.5
    left_margin 15

style slider_button_text:
    properties gui.text_properties("slider_button")

style slider_vbox:
    xsize 640


