################################################################################
## Initialization
################################################################################

init offset = -1


################################################################################
## Styles
################################################################################

# Academy palette. Coordinates are in the 1920 x 1080 virtual canvas.
define ink = "#38291F"
define title_ink = "#593823"
define walnut = "#67432D"
define brass = "#A77942"
define dialogue_touch = renpy.variant("touch") or renpy.variant("small")
define dialogue_width = 1392 if dialogue_touch else 1272
define dialogue_height = 293 if dialogue_touch else 277
define dialogue_margin = 6 if dialogue_touch else 0
define dialogue_inset = 68 if dialogue_touch else 78
define dialogue_size = 38 if dialogue_touch else 31
define dialogue_leading = 3
define dialogue_start = 78 if dialogue_touch else gui.dialogue_ypos
define dialogue_bottom = 19
define dialogue_opacity = .90
define gui_art_path = "gui/phone/" if dialogue_touch else "gui/"

# The drawing occupies the centre 1266 px of a 1920 px transparent canvas.
# Keep the four cut-out corners at their native size when the panel grows.
define parchment_frame = Frame(Crop((324, 0, 1272, 277), gui_art_path + "textbox.png"), 72, 60)
define dialogue_panel = Transform(parchment_frame, alpha=dialogue_opacity)
define academy_panel = parchment_frame
define menu_paper = Solid("#FAF6EF")
define menu_border_strip = Crop((0, 220, 76, 891), gui_art_path + "border.png")

init python:
    def _menu_button_art(state, brightness=0.0):
        art = Transform(gui_art_path + "button/choice_" + state + "_background.png",
                        matrixcolor=BrightnessMatrix(brightness))
        # Underpaint the translucent fringe in the same ink as the outline.
        return Frame(Composite((1185, 52), (0, 0), Solid("#3c1e13"), (0, 0), art), 25, 14)

define menu_button_idle = _menu_button_art("idle")
define menu_button_hover = _menu_button_art("hover")
define menu_button_selected = _menu_button_art("hover", -.07)
define menu_button_selected_hover = _menu_button_art("hover", -.13)
define nav_button_idle = menu_button_idle
define nav_button_hover = _menu_button_art("idle", .08)
define nav_button_selected = menu_button_selected
define nav_button_selected_hover = menu_button_selected_hover
define slot_idle = nav_button_idle
define slot_hover = nav_button_hover
define empty_slot = Solid("#C59F7A")

style default:
    properties gui.text_properties()
    language gui.language

style input:
    properties gui.text_properties("input", accent=True)
    adjust_spacing False

style hyperlink_text:
    properties gui.text_properties("hyperlink", accent=True)
    hover_underline True

style gui_text:
    properties gui.text_properties("interface")


style button:
    properties gui.button_properties("button")

style button_text is gui_text:
    properties gui.text_properties("button")
    yalign 0.5


style label_text is gui_text:
    properties gui.text_properties("label", accent=True)

style prompt_text is gui_text:
    properties gui.text_properties("prompt")


style bar:
    ysize gui.bar_size
    left_bar Solid(brass)
    right_bar Solid("#E8D5BE")

style vbar:
    xsize gui.bar_size
    top_bar Solid("#E8D5BE")
    bottom_bar Solid(brass)

style scrollbar:
    ysize gui.scrollbar_size
    base_bar Solid("#e8d5be")
    thumb Solid("#b08359")
    hover_thumb Solid("#946340")

style vscrollbar:
    xsize gui.scrollbar_size
    base_bar Solid("#e8d5be")
    thumb Solid("#b08359")
    hover_thumb Solid("#946340")

style slider:
    ysize gui.slider_size
    base_bar Solid("#E8D5BE")
    thumb Solid(walnut, xysize=(24, 24))

style vslider:
    xsize gui.slider_size
    base_bar Solid("#E8D5BE")
    thumb Solid(walnut, xysize=(24, 24))


style frame:
    padding gui.frame_borders.padding
    background academy_panel




