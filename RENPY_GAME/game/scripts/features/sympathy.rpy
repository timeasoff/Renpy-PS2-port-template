## sympathy.rpy - Система симпатии (Tsun/Dere)

# ============================================
# ШРИФТ И UI — из sympathy_config.rpy (профиль проекта).
# ============================================
# В config заданы SYMPATHY_FONT и нейтральные image sympathy_*.
# Иконки персонажей регистрируются из SYMPATHY_CHARACTERS (поле "icon").
define sympathy_font = SYMPATHY_FONT

# ============================================
# ПЕРЕМЕННЫЕ СИМПАТИИ (НЕ persistent - для корректного rollback)
# Диапазон: -100 (tsun) до +100 (dere), начало = 0 (нейтральный)
# ============================================
# Значения создаются динамически: <key>_sympathy по каждому персонажу из
# SYMPATHY_CHARACTERS (см. sympathy_config.rpy). Начало = 0 (нейтральный).

# Маршрут главы: вычисляется compute_zero_route() по макс. симпатии
default zero_route = 1

# Отслеживание "известных" персонажей (показываются в меню только после первого взаимодействия)
default known_characters = set()

# Видимость HUD иконки симпатии
default sympathy_hud_visible = False

# ============================================
# ШКАЛА ТУНДЭРЕ (zero_tundele) — отдельная от zero_likes шкала PS2.
# Нулевая точка, кламп, пороги сцен и веса слотов — в sympathy_config.rpy.
# event==0 → ×1, event==1 → ×4, event==2 → приоритетный уровень, event>=3 → выбывает.
# ============================================
default zero_tundele = SYMPATHY_TUNDELE_INIT
default zero_tundele_count = 0
default zero_tun_event = [0] * SYMPATHY_SLOT_COUNT
default zero_dele_event = [0] * SYMPATHY_SLOT_COUNT

# Словарь данных персонажей строится из профильного конфига (sympathy_config.rpy).
init python:
    sympathy_characters = {c["key"]: c for c in SYMPATHY_CHARACTERS}

    def _sympathy_default_key():
        if SYMPATHY_DEFAULT_CHAR_KEY:
            return SYMPATHY_DEFAULT_CHAR_KEY
        return SYMPATHY_CHARACTERS[0]["key"] if SYMPATHY_CHARACTERS else "unknown"

# ============================================
# ТРАНСФОРМАЦИИ ДЛЯ АНИМАЦИЙ
# ============================================

# Анимация блока уведомления (правый верхний угол)
transform sympathy_notification_anim:
    xpos 1.0
    ypos 0.0
    anchor (1.0, 0.0)
    xoffset -30
    yoffset 30
    alpha 0.0
    easein 0.3 alpha 1.0
    pause 2.0
    easeout 0.4 alpha 0.0

# Анимация полоски симпатии (только для Louise, по центру сверху)
transform sympathy_bar_anim:
    xpos 0.5
    ypos 0.0
    anchor (0.5, 0.0)
    yoffset 15
    alpha 0.0
    zoom 0.8
    linear 0.3 alpha 1.0
    pause 2.0
    linear 0.4 alpha 0.0

# Анимация стрелки/указателя на полоске
# Прогресс-бар идёт от -100 до +100, где 0 = середина
transform sympathy_arrow_anim(start_val, end_val, bar_width_px):
    xpos 0.5
    ypos 0.0
    zoom 0.8
    anchor (0.5, 0.0)
    yoffset 85
    # Позиция: при 0 стрелка по центру, при -100 слева, при +100 справа
    xoffset int(float(start_val) / 100.0 * (bar_width_px / 2.0))
    alpha 0.0
    linear 0.3 alpha 1.0
    # Плавное движение к новой позиции
    linear 1.0 xoffset int(float(end_val) / 100.0 * (bar_width_px / 2.0))
    pause 1.0
    linear 0.4 alpha 0.0

# Анимация второго блока для Louise (tsun/dere + up)
transform sympathy_second_anim:
    xpos 1.0
    ypos 0.0
    anchor (1.0, 0.0)
    xoffset -30
    yoffset 30
    alpha 0.0
    easein 0.3 alpha 1.0
    pause 2.0
    easeout 0.4 alpha 0.0

# ============================================
# HUD ИКОНКА ДЛЯ ОТКРЫТИЯ МЕНЮ СИМПАТИИ (отдельный экран)
# ============================================

transform icon_hover:
    zoom 1.0
    on hover:
        ease 0.1 zoom 1.1
    on idle:
        ease 0.1 zoom 1.0

screen sympathy_hud_icon():
    zorder 100
    
    if sympathy_hud_visible:
        imagebutton:
            xpos 0.1
            ypos 0.1
            anchor (1.0, 0.5)
            xoffset -20
            idle "sympathy_hud_icon"
            hover "sympathy_hud_icon"
            at icon_hover
            action ShowMenu("sympathy_status")

# ============================================
# ЭКРАН УВЕДОМЛЕНИЯ О ИЗМЕНЕНИИ СИМПАТИИ (КЕЙС 1 - ДЛЯ ВСЕХ ПЕРСОНАЖЕЙ)
# ============================================

screen sympathy_notification(char_key, change_value):
    zorder 150
    modal False
    
    $ char_data = sympathy_characters.get(char_key, {"name": "???", "icon": None, "color": "#ffffff"})
    $ char_icon = char_data.get("icon", None)
    
    # Блок в правом верхнем углу: [Уровень симпатии] [Иконка персонажа] [UP/DOWN]
    frame at sympathy_notification_anim:
        xpos 1.0
        ypos 0.0
        anchor (1.0, 0.0)
        xoffset -30
        yoffset 30
        background None
        padding (0, 0)
        
        hbox:
            spacing 15
            yalign 0.5
            
            # 1. Текст "Уровень симпатии" (кастомный шрифт)
            text "Sympathy level":
                font sympathy_font
                size 32
                color "#ffffff"
                yalign 0.5
                outlines [(2, "#000000", 0, 0)]
            
            # 2. Иконка персонажа (умеренный размер)
            if char_icon and renpy.loadable(char_icon):
                add char_icon:
                    zoom 0.5
                    yalign 0.5
            
            # 3. Иконка UP или DOWN (маленький размер)
            if change_value > 0:
                add "sympathy_up":
                    zoom 0.35
                    yalign 0.5
            elif change_value < 0:
                add "sympathy_down":
                    zoom 0.35
                    yalign 0.5

# ============================================
# ЭКРАН УВЕДОМЛЕНИЯ ДЛЯ LOUISE - ВТОРОЙ БЛОК (TSUN/DERE + ПРОГРЕСС-БАР)
# ============================================

screen sympathy_second(change_value, old_value, new_value):
    zorder 150
    modal False
    
    # Определяем текст: dere если повышаем симпатию, tsun если понижаем
    $ display_text = "Dere" if change_value > 0 else "Tsun"
    $ text_color = "#ff69b4" if change_value > 0 else "#ff6b6b"
    
    # Прогресс бар по центру сверху (300 пикселей ширина)
    add "sympathy_bar" at sympathy_bar_anim
    add "sympathy_arrow" at sympathy_arrow_anim(old_value, new_value, 300)
    
    # Блок в правом верхнем углу: [tsun/dere] [UP]
    frame at sympathy_second_anim:
        xpos 1.0
        ypos 0.0
        anchor (1.0, 0.0)
        xoffset -30
        yoffset 30
        background None
        padding (0, 0)
        
        hbox:
            spacing 15
            yalign 0.5
            
            # 1. Текст tsun/dere (кастомный шрифт)
            text display_text:
                font sympathy_font
                size 32
                color text_color
                yalign 0.5
                outlines [(2, "#000000", 0, 0)]
            
            # 2. Иконка UP (всегда, маленький размер)
            add "sympathy_up":
                zoom 0.35
                yalign 0.5

# ============================================
# ЭКРАН ПРОСМОТРА СИМПАТИИ (меню)
# ============================================

screen sympathy_status():
    tag menu
    modal True
    zorder 200
    
    # Затемнённый фон
    add Solid("#00000099")
    
    $ _frame_bg = Frame("gui/frame_wood.webp", 20, 20, 20, 20) if renpy.loadable("gui/frame_wood.webp") else Solid("#e8d5b8")
    
    # Основной контейнер
    frame:
        xpos 0.5
        ypos 0.5
        anchor (0.5, 0.5)
        xsize 800
        ysize 600
        background _frame_bg
        padding (30, 30)
        
        vbox:
            xfill True
            spacing 20
            
            # Заголовок
            text "Sympathy level":
                xalign 0.5
                font sympathy_font
                size 40
                color "#5c3d2e"
                outlines [(2, "#d4a574", 0, 0)]
            
            null height 20
            
            # Список ТОЛЬКО известных персонажей
            for char_key in sympathy_characters:
                if char_key in known_characters:
                    $ char_data = sympathy_characters[char_key]
                    $ var_name = char_data["var"]
                    $ current_val = getattr(renpy.store, var_name, 0)
                    $ char_name = char_data["name"]
                    $ char_color = char_data["color"]
                    $ char_icon = char_data["icon"]
                    $ has_tsun_dere = char_data.get("has_tsun_dere", False)
                    # Для бара: преобразуем -100..+100 в 0..200 для отображения
                    $ bar_value = current_val + 100
                    
                    frame:
                        xfill True
                        ysize 80
                        background Solid("#f5ead8")
                        padding (15, 10)
                        
                        hbox:
                            spacing 20
                            yalign 0.5
                            
                            # Иконка персонажа
                            if char_icon and renpy.loadable(char_icon):
                                add char_icon:
                                    zoom 0.4
                                    yalign 0.5
                            else:
                                null width 60
                            
                            # Имя персонажа
                            text char_name:
                                font sympathy_font
                                size 28
                                color "#5c3d2e"
                                yalign 0.5
                                min_width 120
                            
                            # Полоска симпатии (от -100 до +100, центр = 0)
                            vbox:
                                yalign 0.5
                                spacing 5
                                xsize 350
                                
                                # Бар (0..200 диапазон, где 100 = нейтраль)
                                bar:
                                    value bar_value
                                    range 200
                                    xsize 350
                                    ysize 20
                                    left_bar Solid(char_color)
                                    right_bar Solid("#3a3a3a")
                                
                                # Подписи Tsun / Dere - ТОЛЬКО для Louise
                                if has_tsun_dere:
                                    hbox:
                                        xfill True
                                        text "Tsun":
                                            font sympathy_font
                                            size 16
                                            color "#8b4513"
                                        text "Dere":
                                            font sympathy_font
                                            size 16
                                            color "#ff69b4"
                                            xalign 1.0
                            
                            # Числовое значение
                            text "[current_val]":
                                font sympathy_font
                                size 28
                                color char_color
                                yalign 0.5
            
            # Если нет известных персонажей
            if not known_characters:
                text "No characters unlocked yet":
                    xalign 0.5
                    font sympathy_font
                    size 24
                    color "#888888"
            
            null height 20
            
            # Кнопка закрыть
            textbutton "Close":
                xalign 0.5
                action Return()
                text_font sympathy_font
                text_size 28
                text_color "#5c3d2e"
                text_hover_color "#8b5a2b"

# ============================================
# ФУНКЦИИ PYTHON
# ============================================

init python:
    def show_sympathy_hud():
        """Show HUD icon of Sympathy menu"""
        renpy.store.sympathy_hud_visible = True
        renpy.show_screen("sympathy_hud_icon")
    
    def hide_sympathy_hud():
        """Hide HUD icon of Sympathy menu"""
        renpy.store.sympathy_hud_visible = False
        renpy.hide_screen("sympathy_hud_icon")
    
    def toggle_sympathy_hud():
        """Toggle HUD icon visibility"""
        if renpy.store.sympathy_hud_visible:
            hide_sympathy_hud()
        else:
            show_sympathy_hud()

    def update_sympathy(value, char_key=None, min_val=SYMPATHY_MIN, max_val=SYMPATHY_MAX,
                        up_sound="audio/sfx/sympathy_up.wav", 
                        down_sound="audio/sfx/sympathy_down.wav"):
        """
        Update character sympathy with animation
        
        Диапазон: -100 (tsun) до +100 (dere), начало = 0 (нейтральный)
        
        Логика:
        - Для всех персонажей: показываем блок [Уровень симпатии] [Иконка] [UP/DOWN]
        - Для Louise: дополнительно показываем прогресс-бар + блок [tsun/dere] [UP]
        """
        
        char_key = char_key or _sympathy_default_key()
        # Получаем данные персонажа
        char_data = sympathy_characters.get(char_key, None)
        if char_data is None:
            var_name = char_key + "_sympathy"
        else:
            var_name = char_data["var"]
        
        # Получаем текущее значение (из store, не persistent - для rollback)
        old_value = getattr(renpy.store, var_name, 0)
        
        # Вычисляем новое значение с ограничением
        new_value = old_value + value
        new_value = max(min_val, min(max_val, new_value))
        
        # Сохраняем новое значение в store (поддерживает rollback)
        setattr(renpy.store, var_name, new_value)
        
        # Добавляем персонажа в "известные"
        renpy.store.known_characters.add(char_key)
        
        # Проигрываем звук
        #if value > 0 and renpy.loadable(up_sound):
            #renpy.sound.play(up_sound, channel="sound")
        #elif value < 0 and renpy.loadable(down_sound):
            #renpy.sound.play(down_sound, channel="sound")
        
        # ============================================
        # КЕЙС 1: Все персонажи (включая Louise)
        # Показываем блок: [Уровень симпатии] [Иконка персонажа] [UP/DOWN]
        # ============================================
        #renpy.show_screen("sympathy_notification", 
                         # char_key=char_key,
                          #change_value=value)
        
        # Ждём завершения анимации первого блока
        #renpy.pause(2.8, hard=False)
        
        # Скрываем первый экран
        #renpy.hide_screen("sympathy_notification")
        
        # ============================================
        # КЕЙС 2: Только для Louise - дополнительный блок с прогресс-баром
        # После задержки показываем прогресс-бар + [tsun/dere] [UP]
        # ============================================
       # if char_key == SYMPATHY_DEFAULT_CHAR_KEY:
            # Небольшая задержка перед вторым блоком
            #renpy.pause(0.3, hard=False)
            
            # Показываем второй экран для Louise (прогресс-бар + tsun/dere)
           # renpy.show_screen("sympathy_second", 
                            #  change_value=value,
                            ##  new_value=new_value)
            
            # Ждём завершения анимации
           # renpy.pause(2.8, hard=False)
            
            # Скрываем экран
           # renpy.hide_screen("sympathy_second")
        
        return new_value
    
    def get_sympathy(char_key=None):
        """Получить текущее значение симпатии персонажа"""
        char_key = char_key or _sympathy_default_key()
        char_data = sympathy_characters.get(char_key, None)
        if char_data:
            var_name = char_data["var"]
        else:
            var_name = char_key + "_sympathy"
        
        return getattr(renpy.store, var_name, 0)
    
    def set_sympathy(char_key, value, min_val=SYMPATHY_MIN, max_val=SYMPATHY_MAX):
        """Установить значение симпатии напрямую (без анимации)"""
        char_data = sympathy_characters.get(char_key, None)
        if char_data:
            var_name = char_data["var"]
        else:
            var_name = char_key + "_sympathy"
        
        value = max(min_val, min(max_val, value))
        setattr(renpy.store, var_name, value)
        
        # Добавляем в известные
        renpy.store.known_characters.add(char_key)
        
        return value
    
    def is_character_known(char_key):
        """Проверить, известен ли персонаж"""
        return char_key in renpy.store.known_characters

    def compute_zero_route():
        """Маршрут — аналог PS2 checkRoute(): персонаж с МАКСИМАЛЬНОЙ симпатией.

        Порядок проверок, номера маршрутов, порог тундэре и принудительный
        маршрут задаются в sympathy_config.rpy из профиля проекта. При
        равенстве побеждает более ранняя проверка; последний — fallback.
        """
        if (SYMPATHY_TUNDELE_THRESHOLD is not None
                and store.zero_tundele_count >= SYMPATHY_TUNDELE_THRESHOLD):
            return SYMPATHY_FORCED_ROUTE or 1
        order = SYMPATHY_ROUTE_ORDER or [
            (c["key"], i + 1) for i, c in enumerate(SYMPATHY_CHARACTERS)]
        if not order:
            return 1
        vals = [(name, route, get_sympathy(name)) for name, route in order]
        best = max(v for _, _, v in vals)
        for _, route, v in vals[:-1]:
            if v == best:
                return route
        return order[-1][1]

# ============================================
# ПРИМЕР ИСПОЛЬЗОВАНИЯ
# ============================================
# 
# В скрипте игры:
#
# # Показать HUD иконку меню симпатии
# $ show_sympathy_hud()
#
# # Скрыть HUD иконку
# $ hide_sympathy_hud()
#
# # Переключить видимость
# $ toggle_sympathy_hud()
#
# # Повысить симпатию персонажа (ключ — из SYMPATHY_CHARACTERS)
# $ update_sympathy(10, "<key>")
#
# # Понизить симпатию
# $ update_sympathy(-5, "<key>")
#
# # Получить текущую симпатию (диапазон SYMPATHY_MIN..SYMPATHY_MAX)
# $ current = get_sympathy("<key>")
#
# # Проверить, известен ли персонаж
# if is_character_known("<key>"):
#     "<роль> уже известна!"
#
# # Показать экран просмотра симпатии (видны только известные персонажи)
# call screen sympathy_status
# ============================================

# ============================================
# ФУНКЦИИ ШКАЛЫ ТУНДЭРЕ (механика оригинала PS2)
# ============================================
init python:
    def tndl(add=None):
        """Шкала тундэре: None → сброс в SYMPATHY_TUNDELE_INIT.

        Иначе прибавить add с клампом SYMPATHY_TUNDELE_MIN..MAX.
        Константы — из sympathy_config.rpy (профиль проекта).
        """
        if add is None:
            renpy.store.zero_tundele = SYMPATHY_TUNDELE_INIT
        else:
            cur = getattr(renpy.store, "zero_tundele", SYMPATHY_TUNDELE_INIT)
            renpy.store.zero_tundele = max(
                SYMPATHY_TUNDELE_MIN,
                min(SYMPATHY_TUNDELE_MAX, cur + add))

    def tndl_pick(events):
        """Выбор слота extra-сцены (реплика getTunDeleScene():2485-2529 при
        restrict = false): уровень 2 (event == 2) приоритетен, иначе уровень 1
        с весами (event == 0 → ×1, event == 1 → ×4); event >= 3 →
        слот выбывает. Возвращает номер слота 0..5 или None (показывать
        нечего).
        """
        level1, level2 = [], []
        for i, ev in enumerate(events):
            if ev == 0:
                level1.append(i)
            elif ev == 1:
                level1.extend((i, i, i, i))
            elif ev == 2:
                level2.append(i)
        if level2:
            return renpy.random.choice(level2)
        if level1:
            return renpy.random.choice(level1)
        return None
# ============================================

# =============================================================================
#  ВЫЗОВ EXTRA-СЦЕНЫ ПО СЛОТУ
#  base сцен, пороги и таблицы слотов — из sympathy_config.rpy (профиль проекта).
# =============================================================================
init python:
    DELE_SCENES = SYMPATHY_DELE_SCENES
    TUN_SCENES = SYMPATHY_TUN_SCENES

    def tndl_scene_label(is_tun, slot, event_value=0):
        """Лейбл extra-сцены: из таблицы слотов или base + 2 + slot*3 + event."""
        base = SYMPATHY_TUN_BASE if is_tun else SYMPATHY_DELE_BASE
        if not base:
            return None
        table = TUN_SCENES if is_tun else DELE_SCENES
        if slot in table:
            return table[slot]
        scene_id = base + 2 + slot * 3 + event_value
        prefix = "sp90_scene_" if is_tun else "sp91_scene_"
        return prefix + str(scene_id)

    def tndl_call_extra(is_tun, events, counter_kind="count"):
        """Выбрать слот и показать extra-сцену; вернуть True, если показана."""
        slot = tndl_pick(events)
        if slot is None:
            return False
        label = tndl_scene_label(is_tun, slot, events[slot])
        if label is None:
            return False

        if is_tun:
            store.zero_tun_event[slot] += 1
        else:
            store.zero_dele_event[slot] += 1
        store.zero_tundele_count += 1
        renpy.call(label)
        return True

# checkKiss() — PS2 SCENE_0003.txt:2955-2961:
#   zero_kiss = zero_tundele_count >= SYMPATHY_TUNDELE_THRESHOLD ? 0 : 1.
# Ветка Kiss: 1 -> сцены 519/864/900/991, 0 -> 520/865/901/992.
init python:
    def check_kiss():
        if SYMPATHY_TUNDELE_THRESHOLD is None:
            store.zero_kiss = 1
        else:
            store.zero_kiss = 0 if store.zero_tundele_count >= SYMPATHY_TUNDELE_THRESHOLD else 1
        return store.zero_kiss

default zero_kiss = 1
default zero_tndl_done = None

# tndlEnd() — PS2 SCENE_0003.txt:2904: next(zero_tndl_done, true).
# В порте возврат из extra-сцены делается `return` в конце каждой сцены
# (sp90/sp91/sp_d1), что функционально эквивалентно. Хелпер оставлен для
# прямого соответствия канону и на случай вызова из сценария.
init python:
    def tndlEnd():
        target = store.zero_tndl_done
        if target:
            renpy.jump(target)
        renpy.return_statement()
