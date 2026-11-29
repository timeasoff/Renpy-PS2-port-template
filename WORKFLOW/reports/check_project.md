# check_project — отчёт автопроверок

Команда: `python TOOLS/check_project.py` (опция `--chapter N` ограничивает проверку одной главей).

Строго (ERROR) проверяются строки в `RENPY_GAME/game/chapters/`; остальной игре — предупреждения; `game/remark/` исключён (у него свои файлы на каждый язык).

## ERROR (1)

- E9 WORKFLOW/references/image_id_map.csv missing but 1865 placeholder(s) id(K) in use

## WARNING (3)

- W5 124 string(s) outside RENPY_GAME/game/chapters/ missing in tl/japanese (UI/screens)
- W5 124 string(s) outside RENPY_GAME/game/chapters/ missing in tl/russian (UI/screens)
- W2 0 ogg not referenced by any script

## INFO (5)

- speakers defined: 40
- overlay K: max=0 used=0 next_free=1
- voices: refs=0 ogg=0 missing=0
- image map: ids=0 named=0 open=0 | placeholders=1865 in 1 file(s)
- labels=8 rpy=29 strings(strict=0) tl_old=japanese:0,russian:0

