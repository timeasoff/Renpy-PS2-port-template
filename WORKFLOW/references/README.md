# `WORKFLOW/references/` — канонические справочники порта

Сюда кладутся **сгенерированные из источника** таблицы, а не догадки:

| Файл | Содержание |
|---|---|
| `ps2_to_renpy.csv` | соответствие событий PS2 → вызовам Ren'Py |
| `image_id_map.csv` | image_id → `filename` (пока пусто — `id(K)` PROVISIONAL) |
| `voice_id_map.csv` | `voice_name` → `voice_id` + `wav_file` |
| `sympathy_canon.csv` | все `【好感度】` события с scene/char_key/value |
| `routes.md` | схема развилок, условий и ветвлений |
| `parts_map_<game>.csv` | границы частей: first/last — номера СТРОК источника |

Если соответствие «символическое имя ресурса → номер записи архива» не
доказано, колонка `filename` остаётся пустой; в скриптах используется `id(K)`.
