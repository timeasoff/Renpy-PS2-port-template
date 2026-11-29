# `RENPY_GAME/game/` — рабочие файлы игры

Ren'Py-база (`renpy RENPY_GAME compile`). Все рабочие файлы игры находятся
здесь; временные скрипты и логи — только в корневом `.tmp/`.

| Путь | Назначение |
|---|---|
| `chapters/` | сюжет и диалоги EN-базы (`script-ch<N>_<M>.rpy`) |
| `audio/bgm`, `audio/sfx`, `audio/voices` | музыка, звуки, озвучка `.ogg` |
| `tl/japanese`, `tl/russian` | переводы `old/new` (old = дословная EN-строка) |
| `scripts/` | реализации Ren'Py-функций, screens, *_fx |
| `definitions.rpy` | имена изображений/звуков, id(K), audio-алиасы |
| `characters.rpy` | персонажи и char_data |
| `gui.rpy`, `options.rpy`, `script.rpy` | GUI, настройки, точка входа |

Правила: EN — дефолтный язык базовых скриптов; JA-канон хранится только
в `new` японского `tl/` и не редактируется; `id(K)` — PROVISIONAL, пока нет
доказательной таблицы ресурс→индекс; бинарные медиа в git не коммитятся.
