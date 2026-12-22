## Say screen ##################################################################
##
## The say screen is used to display dialogue to the player. It takes two
## parameters, who and what, which are the name of the speaking character and
## the text to be displayed, respectively. (The who parameter can be None if no
## name is given.)
##
## This screen must create a text displayable with id "what", as Ren'Py uses
## this to manage text display. It can also create displayables with id "who"
## and id "window" to apply style properties.
##
## https://www.renpy.org/doc/html/screen_special.html#say

screen say(who, what):
    if not renpy.get_screen("choice"):
        if renpy.variant("touch"):
            use touch_dialogue_icon("menu", _("Menu"), ShowMenu("save"), (1772, 28))
            use touch_dialogue_icon("auto", _("Auto"), Preference("auto-forward", "toggle"), (1772, 164))
            use touch_dialogue_icon("hide", _("Hide Interface"), HideInterface(), (1772, 300))
            use touch_dialogue_icon("back", _("Back"), Rollback(), (1772, 436))

            button:
                style "touch_dialogue_icon_button"
                pos (1772, 572)
                alt _("Skip")
                action Skip()
                alternate Skip(fast=True, confirm=True)
                add "gui/phone/button/dialogue_skip.png" align (0.5, 0.5)

        window:
            id "window"
            style "academy_window"
            if who:
                window:
                    id "namebox"
                    style "namebox"
                    text who id "who" style "say_label" xalign 0.5

            # Reserve the same baseline for narration. Only oversized text scrolls.
            viewport:
                id "dialogue_body"
                pos (dialogue_inset, dialogue_start)
                xysize (dialogue_width - 2*dialogue_inset, dialogue_height - dialogue_start - dialogue_bottom)
                draggable True
                mousewheel "change"
                scrollbars "vertical"
                side_yfill True
                vscrollbar_unscrollable "hide"
                text what id "what" style "say_dialogue"

    if not renpy.variant("small"):
        add SideImage() xalign 0.0 yalign 1.0

init python:
    config.character_id_prefixes.append('namebox')

style academy_window is default:
    align (0.5, 1.0)
    yoffset -dialogue_margin
    xysize (dialogue_width, dialogue_height)
    padding (0, 0)
    background dialogue_panel

style window is academy_window
style thought_window is academy_window

style namebox is default
style say_label is default

style namebox:
    xalign gui.name_xalign
    xsize gui.namebox_width
    ypos gui.name_ypos
    ysize gui.namebox_height

    background None
    padding gui.namebox_borders.padding

style say_label:
    properties gui.text_properties("name", accent=True)
    xalign gui.name_xalign
    yalign 0.5
    outlines [(0.1, "#000000", 0, 0)]

style say_label:
    variant "touch"
    size 44

style say_label:
    variant "small"
    size 44

style say_dialogue is default:
    font gui.text_font
    size dialogue_size
    color ink
    bold False
    text_align 0.0
    line_spacing dialogue_leading
    outlines []
    adjust_spacing False

style say_thought is say_dialogue
