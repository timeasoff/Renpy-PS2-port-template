
################################################################################
## Main and Game Menu Screens
################################################################################



screen navigation():
    vbox:
        style_prefix ("touch_navigation" if renpy.variant("touch") else "navigation")
        xpos (46 if renpy.variant("touch") else 60)
        ypos (90 if not main_menu else 220)
        spacing 14

        if main_menu:
            textbutton _("New Game") action Start()
            textbutton _("Load Game") action ShowMenu("load")
            
            #textbutton _("Gallery") action Jump("gallery")
            #textbutton _("Music") action Jump("music")
            #textbutton _("Scene Select") action ShowMenu("gallery")
                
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
    xysize (350, 78)
    padding (20, 6)
    background nav_button_idle
    hover_background nav_button_hover
    selected_background nav_button_selected
    selected_hover_background nav_button_selected_hover

style navigation_button_text:
    properties gui.text_properties("navigation_button")
    size 37
    align (0.5, 0.5)
    text_align 0.5
    color "#493321"
    hover_color "#493321"
    selected_color "#ffffff"
    selected_hover_color "#ffffff"

