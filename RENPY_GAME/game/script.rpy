label intro:
    $ renpy.movie_cutscene("video/intro.webm")
    return

label splashscreen:
    scene black
    pause (0.5)
    scene disclaimer with fade
    pause(2)
    scene black with fade
    pause(1)
    call intro from _call_intro
    return       


label start:
    # Stage 4 (S7): ZnT2 has no ported chapter yet. The JA source prologue is
    # SOURCE/converted_resourses/chapters/chapter_08_プロローグ.txt (TITLE title("プロローグ")),
    # not a ZnT1-style "ch0". Do NOT create ch0: the project/source chapter map
    # is Stage 3 work. This stub is the first existing ZnT2 game label.
    jump znt2_entry

label znt2_entry:
    # Stage 6 replaces the jump above with the first real part label.
    # Unreachable placeholder text is intentionally not added: an empty
    # label runner avoids inventing a scene that is not in the source.
    return
