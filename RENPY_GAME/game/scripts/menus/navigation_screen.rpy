
################################################################################
## Main and Game Menu Screens
################################################################################

define menu_border_strip = Crop((0, 220, 76, 891), "gui/border.png")

screen navigation():
    $ align_with_preferences = not renpy.variant("touch") and CurrentScreenName() == "preferences"
    vbox:
        style_prefix "navigation"
        xpos gui.navigation_xpos
        if align_with_preferences:
            ypos 252
        else:
            yalign (0.32 if renpy.variant("touch") and not main_menu else 0.5)
        spacing (gui.navigation_spacing if renpy.variant("touch") else 21)

        if main_menu:
            textbutton _("New Game") action Start()
            textbutton _("Load Game") action ShowMenu("load")
            
            #textbutton _("Gallery") action Jump("gallery")
            #textbutton _("Music") action Jump("music")
            #textbutton _("Scene Select") action ShowMenu("gallery")
            if renpy.variant("touch"):
                null height 20
                
        else:
            ## Стандартные кнопки для игрового меню
            textbutton _("History") action ShowMenu("history")
            textbutton _("Save") action ShowMenu("save")
            textbutton _("Load") action ShowMenu("load")
            
            if _in_replay:
                textbutton _("End Replay") action EndReplay(confirm=True)
            elif not main_menu:
                textbutton _("Main Menu") action MainMenu()

        textbutton _("Options") action ShowMenu("preferences")        
        textbutton _("About") action ShowMenu("about")
                
        ##if renpy.variant("pc") or (renpy.variant("web") and not renpy.variant("mobile")):
            ##textbutton _("Help") action ShowMenu("help")

        if renpy.variant("pc"):
            textbutton _("Quit") action Quit(confirm=not main_menu)


style navigation_button is gui_button
style navigation_button_text is gui_button_text

style navigation_button:
    size_group "navigation"
    properties gui.button_properties("navigation_button")
    xysize (350, 84)
    padding (20, 6)
    background Frame("gui/button/choice_idle_background.png", 25, 14)
    hover_background Frame("gui/button/choice_hover_background.png", 25, 14)
    selected_background Frame("gui/button/choice_hover_background.png", 25, 14)

style navigation_button_text:
    properties gui.text_properties("navigation_button")
    size 37
    align (0.5, 0.5)
    text_align 0.5
    color "#382818"
    hover_color "#ffffff"
    selected_color "#ffffff"
    selected_hover_color "#ffffff"

