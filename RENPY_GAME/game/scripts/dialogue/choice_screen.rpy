
## Choice screen ###############################################################
##
## This screen is used to display the in-game choices presented by the menu
## statement. The one parameter, items, is a list of objects, each with caption
## and action fields.
##
## https://www.renpy.org/doc/html/screen_special.html#choice

screen choice(items):
    style_prefix "choice"
    zorder 150 

    viewport:
        xalign 0.5
        ypos 1040
        yanchor 1.0
        xsize 1266
        ymaximum 960
        yfill False
        draggable True
        mousewheel True
        vbox:
            spacing 16
            for i in items:
                textbutton i.caption action i.action

style choice_vbox is vbox
style choice_button is button:
    xsize 1266
    ysize None
    yminimum 84
    padding (48, 16)
    background menu_button_idle
    hover_background menu_button_hover
    selected_background menu_button_selected
    selected_hover_background menu_button_selected_hover
    insensitive_background menu_button_idle

style choice_button_text is button_text:
    font gui.choice_button_text_font
    align (0.5, 0.5)
    text_align 0.5
    size 34
    color ink
    hover_color "#ffffff"
    selected_color "#ffffff"
    insensitive_color "#665449"
