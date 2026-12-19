# Самодостаточная тестовая сцена для проверки фона, спрайта и диалога.
image test_bg = "images/test_bg.webp"
image test_chara = "images/test_chara.webp"

label test_ch:
    scene test_bg:
        xysize (1920, 1080)
        fit "cover"
        align (0.5, 0.5)
    show test_chara:
        zoom 0.84
        align (0.5, 1.0)
    s "Hey, see that tower behind me?"
    s "Race you there!"
    return
