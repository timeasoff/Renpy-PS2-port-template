# RENPY_GAME/game/characters.rpy — пример таблицы говорящих (шаблон).
# Код speaking role — префикс имени голоса ch<N>_<code>_<NNN>.
# Имена и цвета ниже — пример из ZnT; для другой новеллы замените их
# по TRANSLATION/dictionary.md и TRANSLATION/addresses.md.
# Нового говорящего сначала регистрируют здесь, и только потом пишут реплики.

# --- Пример: два speaking role -----------------------------------------
define s = Character(_("Saito"),          color="#3874a3")
define l = Character(_("Louise"),         color="#fd7589")

# Мысли — не DISPNAME: определяются по форме строки (в скобках / без name box).
define th = Character(None,
    what_italic=True,
    what_color="#3874a3",
    window_style='thought_window'
)

# Реестр сущностей для portrait/sprite choice.
# Пустые значения — явное «нет зарегистрированного ассета», а не догадка;
# имя ассета заполняется только по справочнику image id → имя.
# Ключи `portrait_choice` / `sprite_choice` — нормальные имена проекта.
define char_data = {
    "saito": {
        "name": "Saito", "color": "#3874a3",
        "description": "Пример: JA-имя speaking role; voice-диапазон — из профиля проекта.",
        "portrait_choice": "", "sprite_choice": "",
    },
    "louise": {
        "name": "Louise", "color": "#fd7589",
        "description": "Пример: JA-имя speaking role; voice-диапазон — из профиля проекта.",
        "portrait_choice": "", "sprite_choice": "",
    },
    "thoughts": {
        "name": "Thoughts", "color": "#3874a3",
        "description": "Мысли (в скобках / без name box), не DISPNAME.",
        "portrait_choice": "", "sprite_choice": "",
    },
}
