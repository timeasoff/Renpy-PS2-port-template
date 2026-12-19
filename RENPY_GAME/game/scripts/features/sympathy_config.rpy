# sympathy_config.rpy — ДАННЫЕ КОНКРЕТНОЙ ИГРЫ для системы симпатии.
#
# Заполняется агентом из WORKFLOW/reports/project_profile.md и канон-таблицы
# симпатий. В чистом шаблоне списки пусты: механика не падает, но и не
# придумывает персонажей/маршруты. Никаких имён из другой новеллы здесь нет.

# Константы этого файла должны существовать ДО выполнения `define`/`init python`
# в sympathy.rpy. Без offset оба файла идут на приоритете 0, а сортировка по
# имени ставит "sympathy.rpy" ('.' = 0x2E) раньше "sympathy_config.rpy"
# ('_' = 0x5F) → NameError: name 'SYMPATHY_*' is not defined.
init offset = -20

define SYMPATHY_CHARACTERS = []   # [{"key","name","icon","var","color","has_tsun_dere"}, ...]
define SYMPATHY_DEFAULT_CHAR_KEY = None  # None -> первый из SYMPATHY_CHARACTERS
define SYMPATHY_ROUTE_ORDER = []  # [(key, route), ...] в порядке проверок канона
define SYMPATHY_FORCED_ROUTE = None      # маршрут при N+ тундэре-сценах
define SYMPATHY_TUNDELE_THRESHOLD = None # None -> принудительного маршрута нет
define SYMPATHY_SLOT_COUNT = 1    # число слотов тундэре/дэре (по числу героинь)
define SYMPATHY_MIN = -100
define SYMPATHY_MAX = 100
define SYMPATHY_TUNDELE_INIT = 127   # нулевая точка шкалы
define SYMPATHY_TUNDELE_MIN = 0
define SYMPATHY_TUNDELE_MAX = 255
define SYMPATHY_TUNDELE_TUN = 40     # порог тундэре-сцены
define SYMPATHY_TUNDELE_DERE = 211   # порог дэре-сцены
define SYMPATHY_TUN_BASE = 0          # base тундэре-сцен (0 = не настроено)
define SYMPATHY_DELE_BASE = 0         # base дэре-сцен
define SYMPATHY_TUN_SCENES = {}       # {slot: label}
define SYMPATHY_DELE_SCENES = {}      # {slot: label}
define SYMPATHY_TUN_PREFIX = ""       # префикс лейбла тундэре-сцены
define SYMPATHY_DERE_PREFIX = ""      # префикс лейбла дэре-сцены

# Нейтральные UI-пути; под конкретную игру заменяются на project_specific/*.
define SYMPATHY_FONT = "fonts/KuroHanaMincho.ttf"

# UI-картинки симпатии регистрируются условно: файлы .webp поставляются
# медиа-архивом (в git их нет). Пока файла нет — вместо image с битым
# путём (lint: "not loadable", краш при показе) ставится прозрачная
# заглушка; после установки медиа файлы подхватятся автоматически.
init python:
    _sympathy_ui_images = {
        "sympathy_bar": "gui/project_specific/sympathy/bar.webp",
        "sympathy_arrow": "gui/project_specific/sympathy/arrow.webp",
        "sympathy_up": "gui/project_specific/sympathy/up.webp",
        "sympathy_down": "gui/project_specific/sympathy/down.webp",
        "sympathy_hud_icon": "gui/project_specific/sympathy/hud_icon.webp",
    }
    for _name, _path in _sympathy_ui_images.items():
        if renpy.loadable(_path):
            renpy.image(_name, _path)
        else:
            renpy.image(_name, Solid("#00000000"))
    del _name, _path, _sympathy_ui_images
