image test_bg = "images/test_bg.webp"
image test_cg = "images/test_cg.webp"
image test_chara = "images/test_chara.webp"
image test_chara mirror = Transform("images/test_chara.webp", xzoom=-1)
# Холст tall 2352×1635, исходный спрайт 1541×1344 стоит по центру снизу.
image test_tall = Composite((2352, 1635), (405, 291), "images/test_chara.webp")

label test_ch:
    $ fade_fx("test_bg", bg_position="cover")
    $ show_sprites("test_chara")
    s "Hey, see that tower behind me?"

    menu:
        "yes":
            "goood"
        "no":
            "baaad"

    $ show_sprites("test_chara", side="left")
    s "Race you there!"

    $ show_sprites("test_chara", side="right")
    "show_sprites moves a single sprite. Set side to left, center or right."

    $ show_sprites(("test_chara", "test_chara"), anim_in="slide_left")
    "Pass two sprites to show_sprites to place one on each side. Both use the same image here."

    $ show_sprites(("test_chara", "test_chara", "test_chara"), center_front=True, anim="dissolve")
    "With three sprites, center_front=True puts the middle one in front. The third sprite fades in."

    $ show_sprites(("test_chara", "test_chara", "test_chara"), mode="big", center_front=False)
    "Set mode to big for a close-up. With center_front=False the side sprites overlap the one in the middle."

    $ show_sprites("test_chara", mode="normal", anim_out="slide_right")
    "Back to normal size. The two outer sprites leave to the right using anim_out."

    $ show_sprites("test_chara mirror", emote="dissolve", raise_z=False)
    "emote blends between expressions without changing the layer order here. A mirrored pose stands in for a second expression."

    $ show_sprites(None)
    $ show_sprites(("test_tall", "test_tall"), mode="tall", hide_window=True)
    "The tall layout uses wider canvases. Here the same sprite has extra transparent space around it."

    $ show_sprites((), anim_out="dissolve")
    "An empty tuple clears all sprites. The background stays in place."

    $ show_sprites("test_chara", anim=None)
    $ shake_fx()
    "anim=None shows the sprite instantly. shake_fx gives the scene a slight tremor."

    $ hit_fx(sound=None)
    "hit_fx simulates a hit with a short shake that dies away."

    $ blow_fx(sound=None)
    "blow_fx shakes the screen in random directions to simulate an explosion. Next comes a white flash."

    $ flash_fx("test_bg", sprites=("test_chara", "test_chara"), duration=1.2)
    "flash_fx hides the change of cast behind a white flash. Next, fade_fx will reveal a framed illustration."

    $ fade_fx("test_cg", type="cg")
    pause
    "With type=“cg”, fade_fx centers the illustration and adds borders on both sides."

    $ dissolve_fx("test_bg", bg_position="cover", hide=True, sprites=("test_chara",))
    "dissolve_fx blends the illustration into the background. The borders disappear as the sprite returns."

    $ scene_fx(("hit", "fade"), "test_bg", duration=(0.3, 0.8), bg_position="cover")
    "scene_fx chains effects. Here a hit leads into a fade. Click to finish the demo."
    return
