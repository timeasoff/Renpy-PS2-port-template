# `.devcontainer/` — окружение шаблона

Откройте корень проекта в VS Code и выполните `Dev Containers: Reopen in Container`.
Для запуска из терминала с установленным Dev Containers CLI выполните `devcontainer up --workspace-folder .`.
Закрытие редактора оставляет контейнер в фоне. Docker запускает его повторно
после перезапуска, пока вы явно не остановите его через Docker Desktop или
`docker stop <имя>`. Для возобновления используйте `docker start <имя>`.
После правок запускайте проверки в том же контейнере из `/workspace`:

```sh
python TOOLS/task_board.py status
python TOOLS/template_ready.py
```

При создании контейнера `postCreateCommand` автоматически выполняет эту проверку
готовности. Она проверяет инструменты, добавляет отсутствующие ресурсы GUI,
компилирует игру и сохраняет снимок в `.tmp/renpy_gui/screenshot.png`.
Уже существующая тема сохраняется. При ошибке запуска смотрите
`.tmp/renpy_gui/run.log` и `RENPY_GAME/traceback.txt`.

Для запуска игры файлы хоста `~/.gitconfig` и
`~/.config/opencode/container-opencode.json` не требуются. Если нужен сервер
OpenCode, перед созданием контейнера задайте `OPENCODE_SERVER_PASSWORD`
и при использовании шлюза `LLM_GATEWAY_API_KEY`. VS Code перенаправляет
порт 4097 при подключении. Для своей конфигурации добавьте в массив
`mounts` локальную привязку файла к `/root/.config/opencode/opencode.json`
с параметрами `type=bind,readonly`.

Python 3.14, Ren'Py SDK, ffmpeg, cwebp, ripgrep, xvfb,
soundfile/Pillow и OpenCode. `renpy` — headless-обёртка (xvfb + dummy audio).

Медиа лежат в самих папках игры: `RENPY_GAME/game/{images,gui,audio,video}`.
Отдельных монтов нет — каталог игры уже входит в общий bind рабочего пространства.
Базовый GUI входит в Git. Графика `gui/project_specific/` и прочие медиа игры остаются локальными. Декодированные
голоса в зоне источника отдельного монта не требуют. Если хранилище медиа внешнее,
подключите его на уровне хоста как эти папки — изменений в контейнере не нужно.

Проверка окружения при сборке — финальный `RUN` в `Dockerfile`; если какой-то
инструмент не встал, сборка падает.
