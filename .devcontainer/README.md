# `.devcontainer/` — окружение шаблона

Python 3.14, Ren'Py SDK, ffmpeg, cwebp, ripgrep, xvfb,
soundfile/Pillow и OpenCode. `renpy` — headless-обёртка (xvfb + dummy audio).

Медиа монтируются из внешнего каталога `{images,gui,audio,video}` в каталог игры.
Эту папку создаёт пользователь шаблона; в git она не коммитится. Декодированные
голоса лежат в зоне источника и отдельного монта не требуют.

Проверка окружения при сборке — финальный `RUN` в `Dockerfile`; если какой-то
инструмент не встал, сборка падает.
