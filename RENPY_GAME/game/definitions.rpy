# RENPY_GAME/game/definitions.rpy — реестр ресурсов проекта (шаблон).
#
# Здесь регистрируются ТОЛЬКО доказанные соответствия:
#   - изображения: обычными image-объявлениями с префиксом bg / cg;
#     пока имя не доказано, в скриптах пишется заглушка id(K);
#   - BGM: имя по правилу t{K-1} из [BGM play=+K] (правило — в профиле проекта);
#   - SE: sfx_<id> по фактическим decoded-файлам источника.
# Имя «на глазок» не подбирается. Медиа-файлы (.ogg/.webp) поставляются
# отдельным архивом и в git не коммитятся.
#
# Полный список алиасов генерируется под конкретную игру из SOURCE/ и
# справочников WORKFLOW/references/; в шаблоне оставлен только минимум,
# необходимый работающим экранам.

init python:
    import os

    def get_localized_path(path):
        """Вернуть локализованный вариант файла, если он есть."""
        base, ext = os.path.splitext(path)
        localized = path
        if _preferences.language == "japanese":
            localized = f"{base}_jp{ext}"
        elif _preferences.language == "russian":
            localized = f"{base}_ru{ext}"
        if renpy.loadable(localized):
            return localized
        return path

# --- Пример алиаса BGM, используемого options.rpy (config.main_menu_music) ---
# Замените на реальный трек своей игры по справочнику/профилю.
# define audio.t2 = "audio/bgm/t2.ogg"

# Дверные звуки хелпера open_door (scripts/features/helpers.rpy).
# Имена зафиксированы в самом хелпере; файлы .ogg поставляются медиа-архивом,
# до их установки хелпер проигрывает звук только если файл loadable.
define audio.open_door = "audio/sfx/open_door.ogg"
define audio.close_door = "audio/sfx/close_door.ogg"

# --- Примеры (раскомментируйте после доказательства соответствия) ---
# image bg forest  = "bg/forest.webp"
# image cg ha_sick = "cg/ha_sick.webp"
# define audio.t1 = "audio/bgm/t1.ogg"
# define audio.sfx_0001 = "audio/sfx/sfx_0001.ogg"
#
# Пока соответствие id → файл не доказано, заглушку id(K) можно только
# временно и через renpy.image("id(K)", ...): синтаксис `image` не допускает
# скобок в имени. Как только имя доказано — замените на обычное `image bg/cg`.
