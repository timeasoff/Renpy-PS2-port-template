# `Novel_Draft/.devcontainer/`

Окружение шаблона: Python 3.14, Ren'Py SDK, ffmpeg, cwebp, ripgrep, xvfb,
soundfile/Pillow и OpenCode. `renpy` — headless-обёртка (xvfb + dummy audio).

Медиа монтируются из `<корень проекта>/MEDIA/{images,gui,audio,video}` в
`RENPY_GAME/game/...`. Эту папку создаёт пользователь шаблона; в git она не
коммитится. Декодированные голоса лежат внутри проекта в
`SOURCE/converted_resourses/voices_wav/` и отдельного монта не требуют.

Проверка окружения при сборке — финальный `RUN` в `Dockerfile`; если какой-то
инструмент не встал, сборка падает.
