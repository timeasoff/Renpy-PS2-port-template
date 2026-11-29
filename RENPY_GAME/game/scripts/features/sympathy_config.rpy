# sympathy_config.rpy — ДАННЫЕ КОНКРЕТНОЙ ИГРЫ для системы симпатии.
#
# Заполняется агентом из WORKFLOW/reports/project_profile.md и канон-таблицы
# симпатий. В чистом шаблоне списки пусты: механика не падает, но и не
# придумывает персонажей/маршруты. Никаких имён из другой новеллы здесь нет.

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
image sympathy_bar = "gui/project_specific/sympathy/bar.webp"
image sympathy_arrow = "gui/project_specific/sympathy/arrow.webp"
image sympathy_up = "gui/project_specific/sympathy/up.webp"
image sympathy_down = "gui/project_specific/sympathy/down.webp"
image sympathy_hud_icon = "gui/project_specific/sympathy/hud_icon.webp"
