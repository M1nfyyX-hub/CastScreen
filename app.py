# -*- coding: utf-8 -*-
"""
CastScreen 2.4 — Android + iOS дзеркалінг без водяного знака.
Окрема сторінка на кожен пункт меню, дизайн «скло» / «матовий»,
перемикач ANDROID | IOS, AirPlay-ресівер для iPhone (без введення IP),
Wi-Fi підключення Android без введення IP (adb mdns).
"""

import ctypes
import ctypes.wintypes
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
import urllib.error
import urllib.request
from tkinter import ttk, messagebox, scrolledtext
from functools import lru_cache
from pathlib import Path
from android_embed import EmbeddedAndroidWindow
import update_service

import pystray
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageTk

APP_NAME = "CastScreen"
APP_VERSION = "2.10"
IOS_FPS_OPTIONS = (30, 60, 90, 120)
IOS_QUALITY_OPTIONS = {"480p": (854, 480), "720p": (1280, 720), "1080p": (1920, 1080), "1440p": (2560, 1440)}
SCRCPY_VERSION = "5.1"

W, H = 1360, 720
TAB_X, TAB_Y, TAB_W, TAB_H = 256, 146, 1080, 546
SIDE_X, SIDE_Y, SIDE_W, SIDE_H = 20, 146, 220, 546

# ---------- Мови ----------
LANGS = {"uk": "Українська", "ru": "Русский", "en": "English"}

T = {
    "uk": {
        "sub": "ДЗЕРКАЛО ANDROID / IOS / КЕРУВАННЯ / БЕЗ ВОДЯНОГО ЗНАКА",
        "tab_devices": "Пристрої", "tab_graphics": "Графіка", "tab_settings": "Налаштування",
        "tab_update": "Оновлення",
        "devices": "ПРИСТРОЇ", "connection": "ПІДКЛЮЧЕННЯ", "quality": "ЯКІСТЬ ЗОБРАЖЕННЯ",
        "control_audio": "КЕРУВАННЯ ТА ЗВУК", "start_card": "ПОКИД",
        "settings_title": "НАЛАШТУВАННЯ", "info_title": "ІНФОРМАЦІЯ",
        "group_main": "ОСНОВНЕ", "group_monitor": "МОНІТОРИНГ",
        "group_tune": "ОПТИМІЗАЦІЯ", "group_apps": "ЗАСТОСУНКИ",
        "nav_home": "Головна", "nav_update": "Оновлення", "nav_graphics": "Графіка",
        "nav_control": "Керування", "nav_sound": "Звук", "nav_connect": "Підключення",
        "nav_lang": "Мова", "nav_theme": "Тема", "nav_blur": "Блюр екрана",
        "nav_help": "Довідка", "nav_tray": "Трей", "beta": "BETA",
        "nav_ios": "iPhone (iOS)", "plat_tip": "ANDROID — телефон з Android, IOS — iPhone (AirPlay)",
        "ios_title": "IOS ДЗЕРКАЛО · AIRPLAY", "ios_screen": "ЕКРАН IPHONE",
        "ios_start": "ЗАПУСТИТИ AIRPLAY", "ios_stop": "ЗУПИНИТИ",
        "ios_status_off": "ВИМКНЕНО — ресівер не запущено",
        "ios_status_wait": "СЛУХАЄ — відкрий Центр керування на iPhone",
        "ios_status_conn": "ПІДКЛЮЧЕННЯ",
        "ios_audio": "ЗВУК З IPHONE",
        "android_screen": "ЕКРАН ANDROID",
        "android_connecting": "Підключення Android…",
        "android_embed_error": "Не вдалося вбудувати екран Android.",
        "ios_fps": "МАКСИМАЛЬНИЙ FPS",
        "ios_quality": "ЯКІСТЬ IPHONE",
        "ios_quality_tip": "Запитана роздільна здатність AirPlay. Застосовується при наступному підключенні. 720p зменшує навантаження мережі.",
        "ios_fps_tip": "Запитана частота AirPlay. Застосовується при наступному підключенні; фактична залежить від iPhone.",
        "ios_fps_actual": "Кадрів/с: {received} декодовано · {drawn} показано",
        "ios_audio_tip": "Передавати звук iPhone на ПК (застосується при наступному підключенні)",
        "ios_steps": (
            "1. iPhone і ПК — в одній Wi-Fi мережі.\n"
            "2. На iPhone: Центр керування → «Підключення до екрана» (Screen Mirroring).\n"
            "3. Обери CastScreen — з'явиться екран iPhone.\n"
            "4. DRM-відео (Netflix тощо) показуються чорним.\n"
            "5. Керування мишею для iPhone неможливе (обмеження Apple)."
        ),
        "ios_import_err": "Модуль iOS не знайдено (iphone_mirror).",
        "ios_idle": "ТУТ З'ЯВИТЬСЯ ЕКРАН IPHONE",
        "find_wifi": "ЗНАЙТИ ПО WI-FI",
        "find_wifi_tip": "Автопоиск: adb mdns services — підключення без введення IP",
        "find_wifi_none": "Wi-Fi пристроїв не знайдено. Підключи телефон по USB і увімкни «Отладку по Wi-Fi», потім повтори.",
        "design": "ДИЗАЙН", "design_tip": "Скло — напівпрозорий iOS-стиль, матовий — плоский",
        "design_glass": "Скло (як на iPhone)", "design_matte": "Матовий",
        "dev_combo_tip": "Вибір моделі пристрою для дзеркаління",
        "blur_label_short": "БЛЮР ЕКРАНА (ДЕМО)",
        "help_control_note": ("ЛКМ — тап, перетягування — свайп, колесо — прокрутка. "
                              "Якщо гра вилітає (INJECT_EVENTS) — вимкни CONTROL."),
        "lang_note": "Мова інтерфейсу змінюється одразу після вибору.",
        "settings_lang": "МОВА ІНТЕРФЕЙСУ", "settings_theme": "КОЛІР ІНТЕРФЕЙСУ",
        "settings_update": "ОНОВЛЕННЯ", "update_card": "ПЕРЕВІРКА ОНОВЛЕНЬ",
        "refresh_tip": "Оновити список пристроїв", "help_tip": "Інструкція / довідка",
        "update_tip": "Перевірити оновлення на GitHub", "tray_tip": "Сховати вікно в трей",
        "quit_tip": "Вийти з програми",
        "blur_on": "БЛЮР: УВІМКН.", "blur_off": "БЛЮР: ВИМКН.", "blur": "БЛЮР",
        "blur_tip": "Розмити / повернути екран",
        "blur_label": "ДЕМО-РЕЖИМ · ЕКРАН РОЗМИТИЙ",
        "connect_tip": "Підключити по Wi-Fi",
        "disconnect_tip": "Відключити Wi-Fi", "adb_tip": "Перевірити ADB і scrcpy",
        "clear_tip": "Очистити журнал", "start_tip": "Почати / зупинити показ",
        "seg_tip": "Перемкнути спосіб підключення: USB / Wi-Fi / CAST", "ip_tip": "IP-адреса телефону з портом",
        "res_tip": "Роздільна здатність", "fps_tip": "Частота кадрів", "q_tip": "Якість (бітрейт)",
        "ctrl_tip": "Керувати телефоном з ПК", "sound_tip": "Передавати звук на ПК",
        "top_tip": "Поверх усіх вікон", "touch_tip": "Показувати дотики",
        "empty": "Підключи телефон по USB і натисни ⟳",
        "found": "Знайдено пристроїв: {n}. Обери потрібний.",
        "usb": "USB-КАБЕЛЬ", "wifi": "WI-FI", "address": "АДРЕСА",
        "cast": "CAST",
        "cast_title": "ТРАНСЛЮВАЦІЯ ЕКРАНА (ВБУДОВАНА)",
        "cast_steps": (
            "1. Комп і телефон — в одній Wi-Fi мережі.\n"
            "2. Натисни «ПРИЙМАЧ» — ПК стане схожий на телевізор.\n"
            "3. На телефоні: Налаштування → Транслювати → вибери назву цього ПК.\n"
            "4. Екран телефона відкриється у вікні Windows «Підключення»."
        ),
        "cast_settings": "НАЛАШТУВАННЯ ПК",
        "cast_settings_tip": "Відкрити параметри Windows «Проєктування на цей ПК»",
        "cast_receiver": "ПРИЙМАЧ",
        "cast_receiver_tip": "Запустити вбудований приймач бездротового дисплея (Miracast)",
        "cast_note": ("Працює без кабелю і без ADB. Керування мишею в цьому режимі "
                      "неможливе — це екран телефона, який транслюється системою Windows."),
        "cast_missing_title": "Потрібен приймач",
        "cast_missing_msg": ("На цьому ПК не встановлено компонент «Бездротовий дисплей» (Miracast-приймач).\n\n"
                             "Відкрити «Додаткові компоненти Windows», щоб встановити його?\n\n"
                             "Що зробити: Додаткові компоненти → Додати компонент → знайти «Бездротовий дисплей» / Wireless Display → встановити.\n"
                             "Після встановлення перезавантаж ПК і натисни «ПРИЙМАЧ» ще раз."),
        "cast_hint": ("CAST — ПК приймає екран телефона (Miracast), без кабелю й ADB.\n"
                      "Натисни «ПРИЙМАЧ», потім на телефоні: Налаштування → Транслювати "
                      "→ назва цього ПК."),
        "usb_hint": ("Режим USB — підключення кабелем, IP-адреса не потрібна.\n"
                     "Увімкни «Отладку по USB» у телефоні, підключи кабель і підтверди дозвіл."),
        "connect": "ПІДКЛЮЧИТИ", "disconnect": "ВІДКЛЮЧИТИ",
        "resolution": "РОЗДІЛЬНА", "frame_rate": "КАДРИ/С", "bitrate": "БІТРЕЙТ",
        "control": "КЕРУВАННЯ", "sound": "ЗВУК", "on_top": "ПОВЕРХ", "touches": "ДОТИКИ",
        "start": "ПОЧАТИ ПОКАЗ", "stop": "ЗУПИНИТИ ПОКАЗ",
        "sub_start": "USB / WI-FI  •  КЕРУВАННЯ  •  БЕЗ ВОДЯНОГО ЗНАКА",
        "sub_stop": "НАТИСНИ, ЩОБ ЗАКІНЧИТИ СЕАНС",
        "language": "Мова", "theme": "Тема", "check_updates": "ПЕРЕВІРИТИ ОНОВЛЕННЯ",
        "current": "Поточна версія", "latest": "Остання версія", "releases": "Сторінка релізів",
        "up_to_date": "У тебе актуальна версія {v}.",
        "new_version": "Доступна версія {v}.\nПоточна: {c}.\n\nСкачати й встановити?",
        "update_ready_q": "Оновлення завантажено. Перезапустити зараз?",
        "no_owner": "Автооновлення не налаштоване.",
        "help_title": "CastScreen — інструкція",
        "help_text": (
            "ANDROID:\n"
            "1. Увімкни «Режим розробника»: 7 разів натисни «Номер збірки».\n"
            "2. Увімкни «Отладку по USB» у параметрах розробника.\n"
            "3. Підключи кабель і підтвердь дозвіл.\n"
            "4. «Пристрої» — обери телефон. «Графіка» — «ПОЧАТИ ПОКАЗ».\n"
            "5. Wi-Fi без IP: «Підключення» → «ЗНАЙТИ ПО WI-FI».\n"
            "6. Транслювати (вбудована функція, без ADB): «Підключення» → CAST\n"
            "   → «ПРИЙМАЧ», на телефоні Налаштування → Транслювати → цей ПК.\n\n"
            "Керування: ЛКМ — тап, тягнути — свайп, колесо — прокрутка.\n"
            "Тумблери CONTROL / ПОВЕРХ / ДОТИКИ — на сторінці «Керування».\n\n"
            "IOS (iPhone):\n"
            "1. Перемикач ANDROID | IOS угорі вікна → сторінка iPhone → «ЗАПУСТИТИ AIRPLAY».\n"
            "2. На iPhone: Центр керування → «Підключення до екрана» → CastScreen.\n"
            "3. iPhone і ПК мають бути в одній Wi-Fi мережі (перший запуск\n"
            "   попросить дозвіл брандмауера для приватних мереж).\n"
            "4. DRM-відео показуються чорним, керування мишею неможливе.\n\n"
            "Дизайн «скло / матовий» — сторінка «Тема».\n"
            "Оновлення — сторінка «Оновлення» (вручну, без авто-завантаження).\n"
        ),
    },
    "ru": {
        "sub": "ЗЕРКАЛО ANDROID / IOS / УПРАВЛЕНИЕ / БЕЗ ВОДЯНОГО ЗНАКА",
        "tab_devices": "Устройства", "tab_graphics": "Графика", "tab_settings": "Настройки",
        "tab_update": "Обновление",
        "devices": "УСТРОЙСТВА", "connection": "ПОДКЛЮЧЕНИЕ", "quality": "КАЧЕСТВО ИЗОБРАЖЕНИЯ",
        "control_audio": "УПРАВЛЕНИЕ И ЗВУК", "start_card": "ПОКАЗ",
        "settings_title": "НАСТРОЙКИ", "info_title": "ИНФОРМАЦИЯ",
        "group_main": "ОСНОВНОЕ", "group_monitor": "МОНИТОРИНГ",
        "group_tune": "ОПТИМИЗАЦИЯ", "group_apps": "ПРИЛОЖЕНИЯ",
        "nav_home": "Главная", "nav_update": "Обновление", "nav_graphics": "Графика",
        "nav_control": "Управление", "nav_sound": "Звук", "nav_connect": "Подключение",
        "nav_lang": "Язык", "nav_theme": "Тема", "nav_blur": "Блюр экрана",
        "nav_help": "Справка", "nav_tray": "Трей", "beta": "BETA",
        "nav_ios": "iPhone (iOS)", "plat_tip": "ANDROID — телефон с Android, IOS — iPhone (AirPlay)",
        "ios_title": "IOS ЗЕРКАЛО · AIRPLAY", "ios_screen": "ЭКРАН IPHONE",
        "ios_start": "ЗАПУСТИТЬ AIRPLAY", "ios_stop": "ОСТАНОВИТЬ",
        "ios_status_off": "ВЫКЛ — ресивер не запущен",
        "ios_status_wait": "СЛУШАЕТ — открой Центр управления на iPhone",
        "ios_status_conn": "ПОДКЛЮЧЕНИЕ",
        "ios_audio": "ЗВУК С IPHONE",
        "android_screen": "ЭКРАН ANDROID",
        "android_connecting": "Подключение Android…",
        "android_embed_error": "Не удалось встроить экран Android.",
        "ios_fps": "МАКСИМАЛЬНЫЙ FPS",
        "ios_quality": "КАЧЕСТВО IPHONE",
        "ios_quality_tip": "Запрошенное разрешение AirPlay. Применяется при следующем подключении. 720p уменьшает нагрузку на сеть.",
        "ios_fps_tip": "Запрошенная частота AirPlay. Применяется при следующем подключении; фактическая зависит от iPhone.",
        "ios_fps_actual": "Кадров/с: {received} декодировано · {drawn} показано",
        "ios_audio_tip": "Передавать звук iPhone на ПК (применится при следующем подключении)",
        "ios_steps": (
            "1. iPhone и ПК — в одной Wi-Fi сети.\n"
            "2. На iPhone: Центр управления → «Стирание экрана» (Screen Mirroring).\n"
            "3. Выбери CastScreen — появится экран iPhone.\n"
            "4. DRM-видео (Netflix и т.п.) чёрные.\n"
            "5. Управление мышью для iPhone невозможно (ограничение Apple)."
        ),
        "ios_import_err": "Модуль iOS не найден (iphone_mirror).",
        "ios_idle": "ЗДЕСЬ ПОЯВИТСЯ ЭКРАН IPHONE",
        "find_wifi": "НАЙТИ ПО WI-FI",
        "find_wifi_tip": "Автопоиск: adb mdns services — подключение без ввода IP",
        "find_wifi_none": "Wi-Fi устройства не найдены. Подключи телефон по USB и включи «Отладку по Wi-Fi», затем повтори.",
        "design": "ДИЗАЙН", "design_tip": "Стекло — полупрозрачный iOS-стиль, матовый — плоский",
        "design_glass": "Стекло (как на iPhone)", "design_matte": "Матовый",
        "dev_combo_tip": "Выбор модели устройства для зеркала",
        "blur_label_short": "БЛЮР ЭКРАНА (ДЕМО)",
        "help_control_note": ("ЛКМ — тап, перетаскивание — свайп, колесо — прокрутка. "
                              "Если игра вылетает (INJECT_EVENTS) — выключи CONTROL."),
        "lang_note": "Язык интерфейса меняется сразу после выбора.",
        "settings_lang": "ЯЗЫК ИНТЕРФЕЙСА", "settings_theme": "ЦВЕТ ИНТЕРФЕЙСА",
        "settings_update": "ОБНОВЛЕНИЕ", "update_card": "ПРОВЕРКА ОБНОВЛЕНИЙ",
        "refresh_tip": "Обновить список устройств", "help_tip": "Инструкция / справка",
        "update_tip": "Проверить обновление на GitHub", "tray_tip": "Свернуть в трей",
        "quit_tip": "Выйти из программы",
        "blur_on": "БЛЮР: ВКЛ", "blur_off": "БЛЮР: ВЫКЛ",
        "blur_tip": "Размыть / вернуть экран",
        "blur_label": "ДЕМО-РЕЖИМ · ЭКРАН РАЗМЫТ",
        "connect_tip": "Подключить по Wi-Fi",
        "disconnect_tip": "Отключить Wi-Fi", "adb_tip": "Проверить ADB и scrcpy",
        "clear_tip": "Очистить журнал", "start_tip": "Начать / остановить показ",
        "seg_tip": "Переключить способ подключения: USB / Wi-Fi / CAST", "ip_tip": "IP-адрес телефона с портом",
        "res_tip": "Разрешение", "fps_tip": "Частота кадров", "q_tip": "Качество (битрейт)",
        "ctrl_tip": "Управлять телефоном с ПК", "sound_tip": "Передавать звук на ПК",
        "top_tip": "Поверх всех окон", "touch_tip": "Показывать касания",
        "empty": "Подключи телефон по USB и нажми ⟳",
        "found": "Найдено устройств: {n}. Выбери нужное.",
        "usb": "USB-КАБЕЛЬ", "wifi": "WI-FI", "address": "АДРЕС",
        "cast": "CAST",
        "cast_title": "ТРАНСЛЯЦИЯ ЭКРАНА (ВСТРОЕННАЯ)",
        "cast_steps": (
            "1. Комп и телефон — в одной Wi-Fi сети.\n"
            "2. Нажми «ПРИЁМНИК» — ПК станет похож на телевизор.\n"
            "3. На телефоне: Настройки → Трансляция → выбери имя этого ПК.\n"
            "4. Экран телефона откроется в окне Windows «Подключение»."
        ),
        "cast_settings": "НАСТРОЙКИ ПК",
        "cast_settings_tip": "Открыть параметры Windows «Проецирование на этот ПК»",
        "cast_receiver": "ПРИЁМНИК",
        "cast_receiver_tip": "Запустить встроенный приёмник беспроводного дисплея (Miracast)",
        "cast_note": ("Работает без кабеля и без ADB. Управление мышью в этом режиме "
                      "невозможно — это экран телефона, который транслируется системой Windows."),
        "cast_missing_title": "Нужен приёмник",
        "cast_missing_msg": ("На этом ПК не установлен компонент «Беспроводной дисплей» (Miracast-приёмник).\n\n"
                             "Открыть «Дополнительные компоненты Windows», чтобы установить его?\n\n"
                             "Что сделать: Дополнительные компоненты → Добавить компонент → найти «Беспроводной дисплей» / Wireless Display → установить.\n"
                             "После установки перезагрузи ПК и нажми «ПРИЁМНИК» ещё раз."),
        "cast_hint": ("CAST — ПК принимает экран телефона (Miracast), без кабеля и ADB.\n"
                      "Нажми «ПРИЁМНИК», затем на телефоне: Настройки → Трансляция "
                      "→ имя этого ПК."),
        "usb_hint": ("Режим USB — подключение кабелем, IP-адрес не нужен.\n"
                     "Включи «Отладку по USB» в телефоне, подключи кабель и подтверди разрешение."),
        "connect": "ПОДКЛЮЧИТЬ", "disconnect": "ОТКЛЮЧИТЬ",
        "resolution": "РАЗРЕШЕНИЕ", "frame_rate": "КАДРЫ/С", "bitrate": "БИТРЕЙТ",
        "control": "УПРАВЛЕНИЕ", "sound": "ЗВУК", "on_top": "ПОВЕРХ", "touches": "КАСАНИЯ",
        "start": "НАЧАТЬ ПОКАЗ", "stop": "ОСТАНОВИТЬ ПОКАЗ",
        "sub_start": "USB / WI-FI  •  УПРАВЛЕНИЕ  •  БЕЗ ВОДЯНОГО ЗНАКА",
        "sub_stop": "НАЖМИ, ЧТОБЫ ЗАВЕРШИТЬ СЕАНС",
        "language": "Язык", "theme": "Тема", "check_updates": "ПРОВЕРИТЬ ОБНОВЛЕНИЕ",
        "current": "Текущая версия", "latest": "Последняя версия", "releases": "Страница релизов",
        "up_to_date": "У тебя актуальная версия {v}.",
        "new_version": "Доступна версия {v}.\nТекущая: {c}.\n\nСкачать и установить?",
        "update_ready_q": "Обновление загружено. Перезапустить сейчас?",
        "no_owner": "Автообновление не настроено.",
        "help_title": "CastScreen — инструкция",
        "help_text": (
            "ANDROID:\n"
            "1. Включи «Режим разработчика»: 7 раз нажми «Номер сборки».\n"
            "2. Включи «Отладку по USB» в параметрах разработчика.\n"
            "3. Подключи кабель и подтверди разрешение.\n"
            "4. «Устройства» — выбери телефон. «Графика» — «НАЧАТЬ ПОКАЗ».\n"
            "5. Wi-Fi без IP: «Подключение» → «НАЙТИ ПО WI-FI».\n"
            "6. Трансляция (встроенная функция, без ADB): «Подключение» → CAST\n"
            "   → «ПРИЁМНИК», на телефоне Настройки → Трансляция → этот ПК.\n\n"
            "Управление: ЛКМ — тап, тянуть — свайп, колесо — прокрутка.\n"
            "Тумблеры CONTROL / ПОВЕРХ / КАСАНИЯ — на странице «Управление».\n\n"
            "IOS (iPhone):\n"
            "1. Переключатель ANDROID | IOS вверху окна → страница iPhone → «ЗАПУСТИТЬ AIRPLAY».\n"
            "2. На iPhone: Центр управления → «Стирание экрана» → CastScreen.\n"
            "3. iPhone и ПК должны быть в одной Wi-Fi сети (при первом запуске\n"
            "   запросится доступ брандмауера для частных сетей).\n"
            "4. DRM-видео чёрные, управление мышью невозможно.\n\n"
            "Дизайн «стекло / матовый» — страница «Тема».\n"
            "Обновление — страница «Обновление» (вручную, без авто-загрузки).\n"
        ),
    },
    "en": {
        "sub": "ANDROID MIRROR / CONTROL / NO WATERMARK",
        "tab_devices": "Devices", "tab_graphics": "Graphics", "tab_settings": "Settings",
        "tab_update": "Update",
        "devices": "DEVICES", "connection": "CONNECTION", "quality": "OUTPUT QUALITY",
        "control_audio": "CONTROL & AUDIO", "start_card": "MIRROR",
        "settings_title": "SETTINGS", "info_title": "INFORMATION",
        "group_main": "BASIC", "group_monitor": "MONITORING",
        "group_tune": "OPTIMIZATION", "group_apps": "APPLICATIONS",
        "nav_home": "Home", "nav_update": "Update", "nav_graphics": "Graphics",
        "nav_control": "Control", "nav_sound": "Sound", "nav_connect": "Connection",
        "nav_lang": "Language", "nav_theme": "Theme", "nav_blur": "Screen blur",
        "nav_help": "Help", "nav_tray": "Tray", "beta": "BETA",
        "nav_ios": "iPhone (iOS)", "plat_tip": "ANDROID — Android phone, IOS — iPhone (AirPlay)",
        "ios_title": "IOS MIRROR · AIRPLAY", "ios_screen": "IPHONE SCREEN",
        "ios_start": "START AIRPLAY", "ios_stop": "STOP",
        "ios_status_off": "OFF — receiver not running",
        "ios_status_wait": "LISTENING — open Control Center on iPhone",
        "ios_status_conn": "CONNECTING",
        "ios_audio": "IPHONE AUDIO",
        "android_screen": "ANDROID SCREEN",
        "android_connecting": "Connecting Android…",
        "android_embed_error": "Could not embed Android screen.",
        "ios_fps": "MAXIMUM FPS",
        "ios_quality": "IPHONE QUALITY",
        "ios_quality_tip": "Requested AirPlay resolution. Applies to the next connection. 720p reduces network load.",
        "ios_fps_tip": "Requested AirPlay frame rate. Applies to the next connection; actual rate depends on the iPhone.",
        "ios_fps_actual": "FPS: {received} decoded · {drawn} displayed",
        "ios_audio_tip": "Forward iPhone audio to PC (applies on next connection)",
        "ios_steps": (
            "1. iPhone and PC on the same Wi-Fi network.\n"
            "2. On iPhone: Control Center → Screen Mirroring.\n"
            "3. Pick CastScreen — the iPhone screen appears.\n"
            "4. DRM video (Netflix etc.) shows black.\n"
            "5. Mouse control is not possible on iOS (Apple restriction)."
        ),
        "ios_import_err": "iOS module not found (iphone_mirror).",
        "ios_idle": "IPHONE SCREEN WILL APPEAR HERE",
        "find_wifi": "FIND OVER WI-FI",
        "find_wifi_tip": "Auto-scan: adb mdns services — connect without typing an IP",
        "find_wifi_none": "No Wi-Fi devices found. Connect the phone via USB, enable USB debugging (Wi-Fi), then retry.",
        "design": "DESIGN", "design_tip": "Glass — translucent iOS style, matte — flat",
        "design_glass": "Glass (iPhone style)", "design_matte": "Matte",
        "dev_combo_tip": "Choose the device model to mirror",
        "blur_label_short": "SCREEN BLUR (DEMO)",
        "help_control_note": ("Left click — tap, drag — swipe, wheel — scroll. "
                              "If a game crashes (INJECT_EVENTS) — turn CONTROL off."),
        "lang_note": "The interface language changes right after selection.",
        "settings_lang": "INTERFACE LANGUAGE", "settings_theme": "INTERFACE COLOR",
        "settings_update": "UPDATE", "update_card": "CHECK FOR UPDATES",
        "refresh_tip": "Refresh device list", "help_tip": "Help / instructions",
        "update_tip": "Check GitHub for updates", "tray_tip": "Hide window to tray",
        "quit_tip": "Quit application",
        "blur_on": "BLUR: ON", "blur_off": "BLUR: OFF",
        "blur_tip": "Blur / unblur the phone screen",
        "blur_label": "DEMO MODE · SCREEN BLURRED",
        "connect_tip": "Connect over Wi-Fi",
        "disconnect_tip": "Disconnect Wi-Fi", "adb_tip": "Check ADB and scrcpy",
        "clear_tip": "Clear log", "start_tip": "Start / stop mirroring",
        "seg_tip": "Switch connection method: USB / Wi-Fi / CAST", "ip_tip": "Phone IP address with port",
        "res_tip": "Resolution", "fps_tip": "Frame rate", "q_tip": "Quality (bitrate)",
        "ctrl_tip": "Control phone from PC", "sound_tip": "Forward phone audio to PC",
        "top_tip": "Always on top", "touch_tip": "Show physical touches",
        "empty": "Connect phone via USB and press ⟳",
        "found": "Devices found: {n}. Choose one.",
        "usb": "USB CABLE", "wifi": "WI-FI", "address": "ADDRESS",
        "cast": "CAST",
        "cast_title": "SCREEN CAST (BUILT-IN)",
        "cast_steps": (
            "1. PC and phone on the same Wi-Fi network.\n"
            "2. Press \"RECEIVER\" — the PC will act like a TV.\n"
            "3. On the phone: Settings → Cast → pick this PC's name.\n"
            "4. The phone screen opens in the Windows \"Connect\" window."
        ),
        "cast_settings": "PC SETTINGS",
        "cast_settings_tip": "Open Windows \"Projecting to this PC\" settings",
        "cast_receiver": "RECEIVER",
        "cast_receiver_tip": "Start the built-in wireless display receiver (Miracast)",
        "cast_note": ("Works without a cable and without ADB. Mouse control is not available "
                      "in this mode — it is the phone screen streamed by Windows itself."),
        "cast_missing_title": "Receiver needed",
        "cast_missing_msg": ("The Wireless Display (Miracast receiver) component is not installed on this PC.\n\n"
                             "Open Windows Optional Features to install it?\n\n"
                             "What to do: Optional features → Add a feature → search for \"Wireless Display\" → install.\n"
                             "After installing, restart the PC and press RECEIVER again."),
        "cast_hint": ("CAST — the PC receives the phone screen (Miracast), no cable, no ADB.\n"
                      "Press \"RECEIVER\", then on the phone: Settings → Cast → this PC's name."),
        "usb_hint": ("USB mode — connect with a cable, no IP address needed.\n"
                     "Enable USB debugging on the phone, plug the cable and allow the prompt."),
        "connect": "CONNECT", "disconnect": "DISCONNECT",
        "resolution": "RESOLUTION", "frame_rate": "FRAME RATE", "bitrate": "BITRATE",
        "control": "CONTROL", "sound": "SOUND", "on_top": "ON TOP", "touches": "TOUCHES",
        "start": "START MIRRORING", "stop": "STOP MIRRORING",
        "sub_start": "USB / WI-FI  •  CONTROL  •  NO WATERMARK",
        "sub_stop": "CLICK TO END SESSION",
        "language": "Language", "theme": "Theme", "check_updates": "CHECK FOR UPDATES",
        "current": "Current version", "latest": "Latest version", "releases": "Releases page",
        "up_to_date": "You have the latest version {v}.",
        "new_version": "Version {v} is available.\nCurrent: {c}.\n\nDownload and install?",
        "update_ready_q": "Update downloaded. Restart now?",
        "no_owner": "Auto-update is not configured.",
        "help_title": "CastScreen — instructions",
        "help_text": (
            "ANDROID:\n"
            "1. Enable Developer options: tap Build number 7 times.\n"
            "2. Enable USB debugging in Developer options.\n"
            "3. Connect the cable and allow USB debugging.\n"
            "4. Devices — choose your phone. Graphics — START MIRRORING.\n"
            "5. Wi-Fi without IP: Connection → FIND OVER WI-FI.\n"
            "6. Screen Cast (built-in, no ADB): Connection → CAST → RECEIVER,\n"
            "   on the phone Settings → Cast → this PC.\n\n"
            "Control: left click — tap, drag — swipe, wheel — scroll.\n"
            "CONTROL / ON TOP / TOUCHES toggles live on the Control page.\n\n"
            "IOS (iPhone):\n"
            "1. ANDROID | IOS switch on top → iPhone page → START AIRPLAY.\n"
            "2. On iPhone: Control Center → Screen Mirroring → CastScreen.\n"
            "3. iPhone and PC must be on the same Wi-Fi network (first launch\n"
            "   asks for a firewall permission on private networks).\n"
            "4. DRM video shows black; mouse control is not possible.\n\n"
            "Design «glass / matte» — Theme page.\n"
            "Updates — Update page (manual, no auto-download).\n"
        ),
    },
}

THEMES = {
    "blue": ((37, 99, 235), {"uk": "Синій", "ru": "Синий", "en": "Blue"}),
    "teal": ((13, 148, 136), {"uk": "Бірюзовий", "ru": "Бирюзовый", "en": "Teal"}),
    "orange": ((230, 119, 52), {"uk": "Оранжевий", "ru": "Оранжевый", "en": "Orange"}),
    "purple": ((124, 58, 237), {"uk": "Фіолетовий", "ru": "Фиолетовый", "en": "Purple"}),
    "green": ((22, 163, 74), {"uk": "Зелений", "ru": "Зеленый", "en": "Green"}),
}

# Стиль оформлення: "glass" — напівпрозоре скло як на iPhone, "matte" — плоский
DESIGNS = {
    "glass": {"uk": "Скло (як на iPhone)", "ru": "Стекло (как на iPhone)", "en": "Glass (iPhone style)"},
    "matte": {"uk": "Матовий", "ru": "Матовый", "en": "Matte"},
}

BG = (244, 246, 248)
GRID = (231, 234, 238)
WHITE = (255, 255, 255)
BORDER = (203, 209, 217)
INK = (26, 29, 33)
MUTED = (107, 114, 128)
DANGER = (220, 38, 38)


def base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


ROOT = base_dir()
SCRCPY_DIR = os.path.join(ROOT, "vendor", "scrcpy", f"scrcpy-win64-v{SCRCPY_VERSION}")
ADB_DIR = os.path.join(ROOT, "vendor", "platform-tools", "platform-tools")
SCRCPY = os.path.join(SCRCPY_DIR, "scrcpy.exe")
ADB = os.path.join(SCRCPY_DIR, "adb.exe")
if not os.path.isfile(ADB):
    ADB = os.path.join(ADB_DIR, "adb.exe")
ICO = os.path.join(ROOT, "castscreen.ico")
UPDATE_CONFIG = os.path.join(ROOT, "update_config.json")
APPEARANCE_CONFIG = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "CastScreen" / "appearance.json"


def load_appearance():
    defaults = {"lang": "uk", "theme": "blue", "design": "glass", "ios_fps": 120, "ios_quality": "1080p"}
    try:
        saved = json.loads(APPEARANCE_CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defaults
    if not isinstance(saved, dict):
        return defaults
    for key, choices in (("lang", LANGS), ("theme", THEMES), ("design", DESIGNS)):
        value = saved.get(key)
        if isinstance(value, str) and value in choices:
            defaults[key] = value
    fps = saved.get("ios_fps")
    if isinstance(fps, int) and fps in IOS_FPS_OPTIONS:
        defaults["ios_fps"] = fps
    quality = saved.get("ios_quality")
    if isinstance(quality, str) and quality in IOS_QUALITY_OPTIONS:
        defaults["ios_quality"] = quality
    return defaults


def save_appearance(lang, theme, design, ios_fps=120, ios_quality="1080p"):
    try:
        APPEARANCE_CONFIG.parent.mkdir(parents=True, exist_ok=True)
        temporary = APPEARANCE_CONFIG.with_suffix(".tmp")
        temporary.write_text(json.dumps({"lang": lang, "theme": theme, "design": design,
                                         "ios_fps": ios_fps, "ios_quality": ios_quality}), encoding="utf-8")
        temporary.replace(APPEARANCE_CONFIG)
    except OSError:
        return False
    return True

# AirPlay-ресіер для iOS (вкладений код github.com/0xCodez/iphone-mirror-windows, GPL-3.0)
IOS_IMPORT_ERR = ""
IOSSettings = None
IOSReceiver = None
try:
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from iphone_mirror.config import Settings as IOSSettings
    from iphone_mirror.airplay import Receiver as IOSReceiver
except Exception as _e:  # noqa: BLE001
    IOS_IMPORT_ERR = str(_e)


@lru_cache(maxsize=48)
def font(size, bold=False):
    path = r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf"
    try:
        return ImageFont.truetype(path, size)
    except Exception:  # noqa: BLE001
        return ImageFont.load_default()


def hx(c):
    return "#%02x%02x%02x" % c


def run_cmd(args, timeout=20):
    try:
        p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, encoding="utf-8", errors="replace", timeout=timeout,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        return p.returncode, p.stdout.strip()
    except FileNotFoundError:
        return 1, "File not found: " + args[0]
    except subprocess.TimeoutExpired:
        return 1, "Timeout"
    except Exception as e:  # noqa: BLE001
        return 1, "Error: " + str(e)


def ver_tuple(s):
    digits = "".join(ch if ch.isdigit() or ch == "." else "" for ch in str(s))
    parts = [p for p in digits.split(".") if p]
    try:
        return tuple(int(p) for p in parts)
    except ValueError:
        return (0,)


def wrap_text(text, width=60):
    """Переносить текст по словам для малювання у PIL."""
    lines = []
    for para in str(text).split("\n"):
        words = para.split()
        cur = ""
        for wd in words:
            if cur and len(cur) + len(wd) + 1 > width:
                lines.append(cur)
                cur = wd
            else:
                cur = (cur + " " + wd).strip()
        lines.append(cur)
    return "\n".join(lines)


def icon(d, kind, x, y, color, size=18, scale=1.0):
    """Векторна іконка (координати в логічних пікселях, scale — суперсемплінг)."""
    s = float(scale)
    base_w = 1.55 if size < 18 else 1.95
    W = lambda mult=1.0: max(1, int(round(base_w * mult * s)))
    P = lambda px, py: (x + px * s, y + py * s)
    B = lambda a, b, c, e: (x + a * s, y + b * s, x + c * s, y + e * s)

    def line(pts, width=1.0):
        d.line([P(px, py) for px, py in pts], fill=color, width=W(width), joint="curve")

    def ell(a, b, c, e, **kw):
        d.ellipse(B(a, b, c, e), **kw)

    def rrect(a, b, c, e, radius, **kw):
        d.rounded_rectangle(B(a, b, c, e), radius=max(0, int(round(radius * s))), **kw)

    def poly(pts):
        d.polygon([P(px, py) for px, py in pts], fill=color)

    if kind == "refresh":
        d.arc(B(-7, -7, 7, 7), 35, 325, fill=color, width=W())
        poly([(8, -6), (3, -8.5), (6, -2.5)])
    elif kind == "help":
        ell(-8, -8, 8, 8, outline=color, width=W())
        f = _load_font(r"C:\Windows\Fonts\segoeuib.ttf", max(1, int(round(12.5 * s))))
        d.text(P(0, 0.2), "?", font=f, fill=color, anchor="mm")
    elif kind == "update":
        line([(0, 8), (0, -4)])
        poly([(0, -9.5), (-5.2, -3.5), (5.2, -3.5)])
        line([(-8, 8), (8, 8)])
    elif kind == "tray":
        rrect(-8, -7, 8, 6.5, 2.2, outline=color, width=W())
        line([(-4.2, -0.5), (0, 3.8), (4.2, -0.5)])
    elif kind == "quit":
        line([(-6, -6), (6, 6)])
        line([(6, -6), (-6, 6)])
    elif kind == "sound":
        d.polygon([P(-8.5, -3), P(-4.5, -3), P(0, -7.5), P(0, 7.5), P(-4.5, 3), P(-8.5, 3)], fill=color)
        d.arc(B(0.5, -5.5, 7.5, 5.5), 300, 60, fill=color, width=W())
    elif kind == "control":
        poly([(-6.5, -8.5), (5.5, 2.0), (0.2, 2.6), (3.0, 8.2), (0.2, 9.0), (-2.3, 3.4), (-6.0, 6.4)])
    elif kind == "ontop":
        rrect(-8, -7, 3.5, 3.5, 1.8, outline=color, width=W())
        rrect(-3.5, -1.5, 8, 8, 1.8, outline=color, width=W())
    elif kind == "touch":
        ell(-4.5, -6.5, 4.5, 2.5, outline=color, width=W())
        line([(0, 2.5), (0, 8.5)])
        line([(-4, 7.5), (4, 7.5)])
    elif kind == "phone":
        rrect(-5.8, -8.8, 5.8, 8.8, 3.0, outline=color, width=W())
        line([(-2.6, -6.4), (2.6, -6.4)])
        ell(-1.0, 5.7, 1.0, 7.7, fill=color)
    elif kind == "plug":
        line([(-8.5, 0), (-2.2, 0)])
        rrect(-2.4, -4.0, 3.8, 4.0, 1.4, outline=color, width=W())
        line([(3.8, -2.0), (8.2, -2.0)])
        line([(3.8, 2.0), (8.2, 2.0)])
    elif kind == "wifi":
        d.arc(B(-8.5, -5.5, 8.5, 7.5), 205, 335, fill=color, width=W())
        d.arc(B(-5.0, -1.0, 5.0, 7.5), 205, 335, fill=color, width=W())
        ell(-1.7, 4.6, 1.7, 8.0, fill=color)
    elif kind == "sliders":
        for dy, kx in ((-5, 3.5), (0, -3.0), (5, 2.0)):
            line([(-8.5, dy), (8.5, dy)])
            ell(kx - 2.6, dy - 2.6, kx + 2.6, dy + 2.6, fill=color)
    elif kind == "list":
        for dy in (-5.2, 0, 5.2):
            ell(-7.5, dy - 1.5, -4.5, dy + 1.5, fill=color)
            line([(0, dy), (8.5, dy)])
    elif kind == "clear":
        rrect(-5.2, -3.4, 5.2, 8.6, 1.6, outline=color, width=W())
        line([(-8.5, -3.4), (8.5, -3.4)])
        line([(-2.8, -6.8), (2.8, -6.8)])
        line([(-1.8, 0.4), (-1.8, 5.2)], width=0.8)
        line([(1.8, 0.4), (1.8, 5.2)], width=0.8)
    elif kind == "play":
        poly([(-5.0, -8.2), (8.0, 0), (-5.0, 8.2)])
    elif kind == "stop":
        rrect(-6.5, -6.5, 6.5, 6.5, 2.2, fill=color)
    elif kind == "check":
        line([(-6.5, 0.2), (-1.4, 5.2), (7.2, -6.0)], width=1.55)
    elif kind in ("blur", "eye"):
        ell(-8.8, -5.2, 8.8, 5.2, outline=color, width=W())
        ell(-3.0, -3.0, 3.0, 3.0, fill=color)
        if kind == "blur":
            line([(-8.5, 6.5), (8.5, -6.5)], width=1.35)
    elif kind == "globe":
        ell(-8, -8, 8, 8, outline=color, width=W())
        line([(-8, 0), (8, 0)], width=0.9)
        d.ellipse(B(-3.1, -8, 3.1, 8), outline=color, width=W())
    elif kind == "palette":
        ell(-8.3, -8.3, 8.3, 8.3, outline=color, width=W())
        ell(-4.8, -4.4, -2.4, -2.0, fill=color)
        ell(1.4, -5.2, 3.8, -2.8, fill=color)
        ell(-1.2, 1.8, 1.2, 4.2, fill=color)
    elif kind == "monitor":
        rrect(-8, -6.8, 8, 4.8, 1.8, outline=color, width=W())
        line([(-3.4, 7.8), (3.4, 7.8)])
        line([(0, 4.8), (0, 7.8)])
    elif kind == "gauge":
        d.arc(B(-8, -8, 8, 8), 150, 390, fill=color, width=W())
        line([(0, 0.5), (5.2, -4.8)])
        ell(-1.5, -1.0, 1.5, 2.0, fill=color)
    elif kind == "bar":
        for i, hh in enumerate((5, 9, 13, 17)):
            bx = -8 + i * 4.6
            rrect(bx, 8 - hh, bx + 2.9, 8, 0.8, fill=color)
    elif kind == "home":
        line([(-9, -1.0), (0, -9.0), (9, -1.0)], width=1.15)
        line([(-6.2, -3.2), (-6.2, 8.2), (6.2, 8.2), (6.2, -3.2)], width=1.05)
        rrect(-2.0, 2.4, 2.0, 8.2, 0.8, fill=color)
    elif kind == "chevron":
        line([(-4.4, -2.2), (0, 2.3), (4.4, -2.2)], width=1.15)
    else:
        ell(-4.5, -4.5, 4.5, 4.5, outline=color, width=W())
_FONT_CACHE = {}
_ICON_CACHE = {}


def _load_font(path, size):
    key = (path, size)
    f = _FONT_CACHE.get(key)
    if f is None:
        try:
            f = ImageFont.truetype(path, size)
        except Exception:  # noqa: BLE001
            f = ImageFont.load_default()
        _FONT_CACHE[key] = f
    return f


def font_sb(size):
    """Segoe UI Semibold (як на iPhone) з запасним жирним шрифтом."""
    return _load_font(r"C:\Windows\Fonts\seguisb.ttf", size)


def mix(c1, c2, t):
    return tuple(int(round(c1[i] * (1 - t) + c2[i] * t)) for i in range(3))


def rgba(c, a=255):
    return (int(c[0]), int(c[1]), int(c[2]), int(a))


@lru_cache(maxsize=96)
def rr_mask(w, h, radius, scale=4):
    """Анти-аліасена маска закругленого прямокутника (L)."""
    w, h = max(1, int(w)), max(1, int(h))
    scale = min(scale, 2) if w * h > 100_000 else scale
    m = Image.new("L", (w * scale, h * scale), 0)
    ImageDraw.Draw(m).rounded_rectangle(
        (0, 0, w * scale - 1, h * scale - 1),
        radius=max(0, int(round(radius * scale))), fill=255)
    return m.resize((w, h), Image.LANCZOS)


def rr_layer(w, h, radius, fill=None, outline=None, width=1, scale=4):
    """Анти-аліасений RGBA-шар із закругленим прямокутником."""
    return _rounded_layer(w, h, radius, fill, outline, width, scale).copy()


@lru_cache(maxsize=96)
def _rounded_layer(w, h, radius, fill, outline, width, scale):
    w, h = max(1, int(w)), max(1, int(h))
    scale = min(scale, 2) if w * h > 100_000 else scale
    img = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(
        (0, 0, w * scale - 1, h * scale - 1),
        radius=max(0, int(round(radius * scale))),
        fill=fill, outline=outline,
        width=max(1, int(round(width * scale))) if outline is not None else 0)
    return img.resize((w, h), Image.LANCZOS)


def truncate_text(text, fnt, max_w):
    text = str(text)
    try:
        if fnt.getlength(text) <= max_w:
            return text
        ell = "…"
        lo, hi = 0, len(text)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if fnt.getlength(text[:mid].rstrip() + ell) <= max_w:
                lo = mid
            else:
                hi = mid - 1
        return (text[:lo].rstrip() + ell) if lo > 0 else ell
    except Exception:  # noqa: BLE001
        return text


def icon_img(kind, color, size=20, stroke=None):
    """Анти-аліасена RGBA-іконка size x size (малюється у 4x і зменшується)."""
    color = tuple(color[:3])
    key = (kind, color, size, stroke)
    cached = _ICON_CACHE.get(key)
    if cached is not None:
        return cached.copy()
    ss = 4
    px = size * ss
    big = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    icon(d, kind, px / 2.0, px / 2.0, color + (255,), size, scale=ss)
    out = big.resize((size, size), Image.LANCZOS)
    _ICON_CACHE[key] = out
    return out.copy()


def _panel_solid(img, box, radius, fill_rgb, outline=None, hairline=None):
    """Непрозора закруглена заливка + контур (для полів/панелей)."""
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    w, h = x1 - x0 + 1, y1 - y0 + 1
    if w <= 1 or h <= 1:
        return
    mask = rr_mask(w, h, radius)
    img.paste(Image.new("RGBA", (w, h), rgba(fill_rgb)), (x0, y0), mask)
    if hairline is not None:
        hl = rr_layer(w + 2, h + 2, radius + 1, outline=hairline, width=1)
        img.paste(hl, (x0 - 1, y0 - 1), hl)
    if outline is not None:
        ol = rr_layer(w, h, radius, outline=outline, width=1)
        img.paste(ol, (x0, y0), ol)


def _grad_solid(img, box, radius, top, bottom, outline=None, hairline=None):
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    w, h = x1 - x0 + 1, y1 - y0 + 1
    if w <= 1 or h <= 1:
        return
    grad = Image.new("RGB", (1, max(1, h)))
    px = grad.load()
    for yy in range(h):
        px[0, yy] = mix(top, bottom, yy / max(1, h - 1))
    grad = grad.resize((w, h))
    mask = rr_mask(w, h, radius)
    img.paste(grad.convert("RGBA"), (x0, y0), mask)
    if hairline is not None:
        hl = rr_layer(w + 2, h + 2, radius + 1, outline=hairline, width=1)
        img.paste(hl, (x0 - 1, y0 - 1), hl)
    if outline is not None:
        ol = rr_layer(w, h, radius, outline=outline, width=1)
        img.paste(ol, (x0, y0), ol)


def _soft_shadow(img, box, radius, blur=4, color=(30, 50, 95, 45), dx=0, dy=2):
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    pad = int(blur * 3 + max(abs(dx), abs(dy)) + 2)
    lx0, ly0 = max(0, x0 - pad), max(0, y0 - pad)
    lx1, ly1 = min(img.width, x1 + pad + 1), min(img.height, y1 + pad + 1)
    if lx1 <= lx0 or ly1 <= ly0:
        return
    layer = Image.new("RGBA", (lx1 - lx0, ly1 - ly0), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        (x0 - lx0 + dx, y0 - ly0 + dy, x1 - lx0 + dx, y1 - ly0 + dy),
        radius=max(0, int(radius)), fill=color)
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    if lx0 == 0 and ly0 == 0 and lx1 == img.width and ly1 == img.height:
        img.alpha_composite(layer)
    else:
        region = img.crop((lx0, ly0, lx1, ly1))
        region.alpha_composite(layer)
        img.paste(region, (lx0, ly0))


def wrap_px(text, fnt, max_w):
    """??????? ?????? ?? ?????? ??? ?????? ? ???????? (??? PIL)."""
    out = []
    for para in str(text).split("\n"):
        words = para.split()
        if not words:
            out.append("")
            continue
        cur = ""
        for wd in words:
            cand = (cur + " " + wd).strip()
            try:
                tw = fnt.getlength(cand)
            except Exception:  # noqa: BLE001
                tw = len(cand) * 6
            if cur and tw > max_w:
                out.append(cur)
                cur = wd
            else:
                cur = cand
        out.append(cur)
    return "\n".join(out)


def rr_grad(w, h, radius, top, bottom, outline=None, width=1, inset=0):
    """????-????????? RGBA-???: ???????????? ???????? ? ??????????? ?????."""
    w, h = max(1, int(w)), max(1, int(h))
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    grad = Image.new("RGB", (1, max(1, h)))
    px = grad.load()
    for yy in range(max(1, h)):
        t = yy / max(1, h - 1)
        px[0, yy] = mix(top, bottom, t)
    grad = grad.resize((w, h)).convert("RGBA")
    mask = rr_mask(w, h, radius)
    layer.paste(grad, (0, 0), mask)
    if outline is not None:
        ol = rr_layer(w, h, radius, outline=outline, width=width)
        layer.alpha_composite(ol)
    return layer


def _tint_round(img, box, radius, fill_rgba, outline=None, hairline=None, width=1):
    """???????????? ?????????? ??????? ? ?????-??????????? (RGBA in-place)."""
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    w, h = x1 - x0 + 1, y1 - y0 + 1
    if w <= 0 or h <= 0:
        return
    x0c, y0c = max(0, x0), max(0, y0)
    x1c, y1c = min(img.width - 1, x1), min(img.height - 1, y1)
    if x1c < x0c or y1c < y0c:
        return
    mask = rr_mask(w, h, radius).crop((x0c - x0, y0c - y0, x1c - x0 + 1, y1c - y0 + 1))
    region = img.crop((x0c, y0c, x1c + 1, y1c + 1)).convert("RGBA")
    overlay = Image.new("RGBA", region.size, rgba(fill_rgba[:3], fill_rgba[3] if len(fill_rgba) > 3 else 255))
    region.alpha_composite(overlay)
    img.paste(region, (x0c, y0c), mask)
    if outline is not None:
        ol = rr_layer(w, h, radius, outline=outline, width=width)
        img.paste(ol, (x0, y0), ol)
    if hairline is not None:
        hl = rr_layer(w + 2, h + 2, radius + 1, outline=hairline, width=1)
        img.paste(hl, (x0 - 1, y0 - 1), hl)


def _grad_round(img, box, radius, top, bottom, outline=None, width=1):
    """?????????? ???????? ? ??????????? ?????, ?????????? ? RGBA-??????????."""
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    w, h = x1 - x0 + 1, y1 - y0 + 1
    if w <= 0 or h <= 0:
        return
    layer = rr_grad(w, h, radius, top, bottom, outline=outline, width=width)
    img.paste(layer, (x0, y0), layer)


class GlassSelect(tk.Label):
    """Випадний список у стилі iOS-скла: закруглене поле + власне меню."""

    def __init__(self, master, app, bg_crop, x, y, width, height=34, values=(),
                 value="", textvariable=None, placeholder="—", radius=12, font_size=10):
        super().__init__(master, bd=0, highlightthickness=0, cursor="hand2", takefocus=1,
                         bg="#fbfcff")
        self.app = app
        self._bg = bg_crop.convert("RGBA")
        self._iw, self._ih = int(width), int(height)
        self._radius = radius
        self._font_size = font_size
        self._values = [str(v) for v in values]
        self._var = textvariable
        self._placeholder = placeholder
        self._open = False
        self._hover = False
        self._focus = False
        self._callbacks = []
        self._popup = None
        self._popup_lbl = None
        self._popup_img = None
        self._popup_geom = None
        self._hover_idx = -1
        self._img = None
        self._value = textvariable.get() if textvariable is not None else ("" if value is None else str(value))
        self._trace = None
        if textvariable is not None:
            self._trace = textvariable.trace_add("write", self._on_var)
        self.bind("<Destroy>", self._on_destroy)
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self.bind("<Down>", lambda e: self._open_popup())
        self.bind("<Return>", lambda e: self._open_popup())
        self.bind("<space>", lambda e: self._open_popup())
        self._render()
        self.place(x=x, y=y, width=self._iw, height=self._ih)

    def _on_destroy(self, _e=None):
        self._close_popup()
        if self._trace is not None and self._var is not None:
            try:
                self._var.trace_remove("write", self._trace)
            except Exception:  # noqa: BLE001
                pass
            self._trace = None

    # ----- API сумісний з ttk.Combobox -----
    def get(self):
        if self._var is not None:
            return self._var.get()
        return self._value

    def set(self, value):
        value = "" if value is None else str(value)
        if self._var is not None:
            if self._var.get() != value:
                self._var.set(value)   # trace оновить _value та перемалює
                return
            self._value = value
        else:
            self._value = value
        self._render()

    def configure(self, cnf=None, **kw):
        if isinstance(cnf, dict):
            kw = {**cnf, **kw}
            cnf = None
        changed = False
        if "values" in kw:
            self._values = [str(v) for v in (kw.pop("values") or [])]
            changed = True
        if "state" in kw:
            kw.pop("state")
        if cnf is not None or kw:
            res = super().configure(cnf, **kw)
        else:
            res = None
        if changed:
            self._render()
        return res

    config = configure

    def bind(self, sequence=None, func=None, add=None):
        if sequence == "<<ComboboxSelected>>":
            if func is not None:
                self._callbacks.append(func)
            return None
        return super().bind(sequence, func, add)

    # ----- Внутрішнє -----
    def _on_var(self, *_args):
        val = self._var.get()
        if val != self._value:
            self._value = val
            try:
                self._render()
            except Exception:  # noqa: BLE001
                pass

    def _on_enter(self, _e=None):
        self._hover = True
        if not self._open:
            self._render()

    def _on_leave(self, _e=None):
        self._hover = False
        if not self._open:
            self._render()

    def _on_focus_in(self, _e=None):
        self._focus = True
        self._render()

    def _on_focus_out(self, _e=None):
        self._focus = False
        self._render()

    def _render(self):
        app = self.app
        w, h, r = self._iw, self._ih, self._radius
        accent = app.accent
        img = self._bg.copy()
        active = self._open or self._focus
        if app.design == "glass":
            _soft_shadow(img, (2, 2, w - 3, h - 2), r, blur=3, color=(30, 50, 95, 40), dy=1)
            outline = rgba(accent, 220) if active else (255, 255, 255, 230)
            app.glass_fill(img, (1, 1, w - 2, h - 2), r - 1, tint=0.42, blur=5,
                           outline=outline, base=self._bg)
            if active:
                _tint_round(img, (2, 2, w - 3, h - 3), r - 2, rgba(accent, 18))
            hl = rr_layer(w - 2, h - 2, r - 1, outline=(255, 255, 255, 220), width=1)
            img.alpha_composite(hl, (2, 2))
            if self._hover and not active:
                wash = rr_layer(w - 2, h - 2, r - 1, fill=rgba(accent, 24))
                img.paste(wash, (1, 1), wash)
        else:
            border = accent if active else BORDER
            _panel_solid(img, (0, 0, w - 1, h - 1), 8, (255, 255, 255), outline=rgba(border))
        val = self.get()
        shown = val if val else self._placeholder
        f = font_sb(self._font_size) if val else font(self._font_size)
        col = INK if val else (134, 144, 162)
        d = ImageDraw.Draw(img)
        d.text((15, h / 2 + 0.5), truncate_text(shown, f, w - 48), font=f,
               fill=rgba(col), anchor="lm")
        chev = icon_img("chevron", accent if (active or self._hover) else (104, 116, 136), 14)
        img.paste(chev, (w - 26, (h - 14) // 2), chev)
        self._img = ImageTk.PhotoImage(img.convert("RGB"))
        super().configure(image=self._img)

    def _on_click(self, _e=None):
        try:
            self.focus_set()
        except Exception:  # noqa: BLE001
            pass
        if self._popup is not None:
            self._close_popup()
        else:
            self._open_popup()

    def _open_popup(self):
        if self._popup is not None or not self._values:
            return
        self._open = True
        self._render()
        app = self.app
        vals = self._values
        f = font(self._font_size)
        max_tw = max([int(f.getlength(v)) for v in vals] + [70])
        pw = max(self._iw, min(max_tw + 64, 560))
        row_h, gap, pad, margin = 32, 2, 8, 10
        n = len(vals)
        panel_h = pad * 2 + n * row_h + (n - 1) * gap
        total_w, total_h = pw + margin * 2, panel_h + margin * 2
        self.update_idletasks()
        rx, ry = self.winfo_rootx(), self.winfo_rooty()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        px = rx
        py = ry + self._ih + 4
        if py + total_h > sh - 8:
            py = max(8, ry - total_h + 4)
        if px + total_w > sw - 8:
            px = sw - 8 - total_w
        px = max(8, px)
        self._popup_geom = (total_w, total_h, margin, pw, panel_h, pad, row_h, gap)
        pop = tk.Toplevel(self)
        pop.overrideredirect(True)
        pop.geometry(f"{total_w}x{total_h}+{px}+{py}")
        try:
            pop.attributes("-topmost", True)
        except Exception:  # noqa: BLE001
            pass
        pop.configure(bg="#f7faff", bd=0, highlightthickness=0)
        lbl = tk.Label(pop, bd=0, highlightthickness=0, bg="#f7faff")
        lbl.place(x=0, y=0, width=total_w, height=total_h)
        self._popup = pop
        self._popup_lbl = lbl
        self._hover_idx = -1
        for w in (pop, lbl):
            w.bind("<Motion>", self._popup_motion)
            w.bind("<Button-1>", self._popup_click)
            w.bind("<MouseWheel>", self._popup_wheel)
        pop.bind("<Escape>", lambda e: self._close_popup())
        pop.bind("<Return>", self._popup_return)
        pop.bind("<Up>", lambda e: self._popup_move(-1))
        pop.bind("<Down>", lambda e: self._popup_move(1))
        self._render_popup()
        pop.lift()
        try:
            pop.focus_force()
        except Exception:  # noqa: BLE001
            pass
        pop.after(15, lambda: self._grab_popup(pop))

    def _grab_popup(self, pop):
        try:
            if self._popup is pop and pop.winfo_exists():
                pop.grab_set()
        except Exception:  # noqa: BLE001
            pass

    def _render_popup(self):
        pop = self._popup
        if pop is None or self._popup_geom is None:
            return
        app = self.app
        accent = app.accent
        total_w, total_h, m, pw, panel_h, pad, row_h, gap = self._popup_geom
        glass = app.design == "glass"
        base = Image.new("RGBA", (total_w, total_h), (247, 250, 255, 255))
        _soft_shadow(base, (m, m + 2, m + pw - 1, m + panel_h + 1), 14, blur=5,
                     color=(25, 45, 90, 78), dy=3)
        if glass:
            region = base.crop((m, m, m + pw, m + panel_h)).convert("RGB").filter(ImageFilter.GaussianBlur(6))
            frosted = Image.blend(region, Image.new("RGB", (pw, panel_h), (255, 255, 255)), 0.72)
            base.paste(frosted.convert("RGBA"), (m, m), rr_mask(pw, panel_h, 14))
            _panel_solid(base, (m, m, m + pw - 1, m + panel_h - 1), 14, frosted.getpixel((pw // 2, 4)),
                         outline=(255, 255, 255, 240), hairline=(125, 145, 185, 85))
        else:
            _panel_solid(base, (m, m, m + pw - 1, m + panel_h - 1), 12, (255, 255, 255),
                         outline=rgba(BORDER), hairline=None)
        vals = self._values
        cur = self.get()
        f = font(self._font_size)
        fsb = font_sb(self._font_size)
        rx0, rx1 = m + 6, m + pw - 7
        for i, val in enumerate(vals):
            ry0 = m + pad + i * (row_h + gap)
            ry1 = ry0 + row_h - 1
            hovered = (i == self._hover_idx)
            selected = (str(val) == str(cur))
            if hovered:
                _grad_solid(base, (rx0, ry0, rx1, ry1), 10,
                            mix(accent, (255, 255, 255), 0.74), mix(accent, (255, 255, 255), 0.86),
                            outline=rgba(accent, 120))
            elif selected:
                _panel_solid(base, (rx0, ry0, rx1, ry1), 10, (255, 255, 255),
                             outline=rgba(mix(accent, (255, 255, 255), 0.42)))
            col = accent if (hovered or selected) else INK
            fnt = fsb if (hovered or selected) else f
            d = ImageDraw.Draw(base)
            d.text((rx0 + 14, ry0 + row_h / 2 + 0.5),
                   truncate_text(str(val), fnt, rx1 - rx0 - 44), font=fnt,
                   fill=rgba(col), anchor="lm")
            if selected:
                ic = icon_img("check", accent, 14)
                base.paste(ic, (rx1 - 24, ry0 + (row_h - 14) // 2), ic)
        self._popup_img = ImageTk.PhotoImage(base.convert("RGB"))
        self._popup_lbl.configure(image=self._popup_img)

    def _row_at(self, ex, ey):
        if self._popup_geom is None:
            return -1
        total_w, total_h, m, pw, panel_h, pad, row_h, gap = self._popup_geom
        if ex < m or ex > m + pw or ey < m or ey > m + panel_h:
            return -1
        off = ey - (m + pad)
        if off < 0:
            return -1
        idx = off // (row_h + gap)
        if 0 <= idx < len(self._values) and (off % (row_h + gap)) < row_h:
            return int(idx)
        return -1

    def _popup_motion(self, e):
        idx = self._row_at(e.x, e.y)
        if idx != self._hover_idx:
            self._hover_idx = idx
            self._render_popup()

    def _popup_move(self, d):
        n = len(self._values)
        if n == 0:
            return "break"
        if self._hover_idx < 0:
            cur = self.get()
            idx = self._values.index(cur) if cur in self._values else (-1 if d > 0 else n)
            self._hover_idx = max(0, min(n - 1, idx + d))
        else:
            self._hover_idx = max(0, min(n - 1, self._hover_idx + d))
        self._render_popup()
        return "break"

    def _popup_return(self, _e=None):
        if 0 <= self._hover_idx < len(self._values):
            self._choose(self._values[self._hover_idx])
        else:
            self._close_popup()
        return "break"

    def _popup_click(self, e):
        idx = self._row_at(e.x, e.y)
        if idx >= 0:
            self._choose(self._values[idx])
        else:
            self._close_popup()
        return "break"

    def _popup_wheel(self, e):
        n = len(self._values)
        if n > 1 and e.delta:
            d = -1 if e.delta > 0 else 1
            cur = self._hover_idx
            if cur < 0:
                self._hover_idx = 0 if d > 0 else n - 1
            else:
                self._hover_idx = max(0, min(n - 1, cur + d))
            self._render_popup()
        return "break"

    def _choose(self, value):
        self._close_popup()
        self.set(value)
        for cb in list(self._callbacks):
            try:
                self.app.root.after_idle(cb)
            except Exception:  # noqa: BLE001
                pass

    def _close_popup(self):
        pop = self._popup
        self._popup = None
        self._popup_lbl = None
        self._popup_img = None
        self._hover_idx = -1
        self._open = False
        if pop is not None:
            try:
                pop.grab_release()
            except Exception:  # noqa: BLE001
                pass
            try:
                pop.destroy()
            except Exception:  # noqa: BLE001
                pass
        try:
            self._render()
        except Exception:  # noqa: BLE001
            pass


class GlassTree(tk.Label):
    """Список пристроїв у стилі скла (заміна ttk.Treeview)."""

    def __init__(self, master, app, bg_crop, x, y, width, height):
        super().__init__(master, bd=0, highlightthickness=0, takefocus=1, bg="#fbfcff")
        self.app = app
        self._bg = bg_crop.convert("RGBA")
        self._iw, self._ih = int(width), int(height)
        self._rows = []
        self._sel = None
        self._hover = -1
        self._scroll = 0
        self._focus = False
        self._callbacks = []
        self._next = 0
        self._img = None
        self._header_h = 38
        self._row_h = 32
        self._row_gap = 2
        self._render()
        self.place(x=x, y=y, width=self._iw, height=self._ih)
        self.bind("<Button-1>", self._on_click)
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)
        self.bind("<FocusIn>", lambda e: self._set_focus(True))
        self.bind("<FocusOut>", lambda e: self._set_focus(False))
        self.bind("<MouseWheel>", self._on_wheel)

    # ----- API сумісний з ttk.Treeview -----
    def get_children(self):
        return tuple(r["iid"] for r in self._rows)

    def insert(self, parent, index, values=(), tags=()):
        iid = f"row{self._next}"
        self._next += 1
        self._rows.append({"iid": iid, "values": tuple(values), "tags": tuple(tags)})
        self._render()
        return iid

    def delete(self, *ids):
        if ids:
            idset = set(ids)
            self._rows = [r for r in self._rows if r["iid"] not in idset]
            if self._sel in idset:
                self._sel = None
        else:
            self._rows = []
            self._sel = None
        self._hover = -1
        self._scroll = 0
        self._render()

    def selection(self):
        return (self._sel,) if self._sel else ()

    def selection_set(self, iid):
        if any(r["iid"] == iid for r in self._rows):
            if self._sel != iid:
                self._sel = iid
                self._render()
                self._fire()

    def item(self, iid, option=None):
        for r in self._rows:
            if r["iid"] == iid:
                data = {"values": r["values"], "tags": r["tags"]}
                return data.get(option) if option is not None else data
        return None if option is not None else {}

    def focus(self, iid=None):
        return self._sel

    def see(self, iid):
        pass

    def bind(self, sequence=None, func=None, add=None):
        if sequence == "<<TreeviewSelect>>":
            if func is not None:
                self._callbacks.append(func)
            return None
        return super().bind(sequence, func, add)

    # ----- Внутрішнє -----
    def _fire(self):
        self._hover = -1
        for cb in list(self._callbacks):
            try:
                cb()
            except Exception:  # noqa: BLE001
                pass

    def _set_focus(self, val):
        if self._focus != val:
            self._focus = val
            self._render()

    def _visible_count(self):
        return max(1, (self._ih - self._header_h - 8) // (self._row_h + self._row_gap))

    def _row_at(self, y):
        hh = self._header_h
        if y < hh + 4:
            return -1
        off = y - (hh + 4)
        step = self._row_h + self._row_gap
        vi = off // step
        if vi < 0 or vi >= self._visible_count() or (off % step) >= self._row_h:
            return -1
        i = self._scroll + int(vi)
        return i if 0 <= i < len(self._rows) else -1

    def _on_click(self, e):
        try:
            self.focus_set()
        except Exception:  # noqa: BLE001
            pass
        i = self._row_at(e.y)
        if i >= 0:
            self.selection_set(self._rows[i]["iid"])

    def _on_motion(self, e):
        i = self._row_at(e.y)
        if i != self._hover:
            self._hover = i
            self._render()

    def _on_leave(self, _e=None):
        if self._hover != -1:
            self._hover = -1
            self._render()

    def _on_wheel(self, e):
        vis = self._visible_count()
        maxs = max(0, len(self._rows) - vis)
        if maxs:
            d = -1 if e.delta > 0 else 1
            ns = max(0, min(maxs, self._scroll + d))
            if ns != self._scroll:
                self._scroll = ns
                self._render()
        return "break"

    def _render(self):
        app = self.app
        w, h = self._iw, self._ih
        accent = app.accent
        glass = app.design == "glass"
        hh = self._header_h
        img = self._bg.copy()
        if glass:
            _soft_shadow(img, (2, 2, w - 3, h - 2), 14, blur=5, color=(30, 50, 95, 32), dy=2)
            app.glass_fill(img, (1, 1, w - 2, h - 2), 13, tint=0.46, blur=8,
                           outline=(255, 255, 255, 235), outer_hairline=(125, 145, 185, 80),
                           base=self._bg)
        else:
            _panel_solid(img, (0, 0, w - 1, h - 1), 10, (255, 255, 255), outline=rgba(BORDER))
        if self._focus:
            ring = rr_layer(w - 2, h - 2, 12, outline=rgba(accent, 150), width=1)
            img.paste(ring, (1, 1), ring)
        col2_x0, col2_x1 = w - 156, w - 8
        col2_cx = (col2_x0 + col2_x1) / 2.0
        left_cx = (16 + col2_x0) / 2.0
        d = ImageDraw.Draw(img)
        fh = font_sb(9)
        d.text((left_cx, hh / 2 + 0.5), "DEVICE", font=fh, fill=rgba((104, 114, 132)), anchor="mm")
        d.text((col2_cx, hh / 2 + 0.5), "STATE", font=fh, fill=rgba((104, 114, 132)), anchor="mm")
        line = Image.new("RGBA", (w - 28, 1), (104, 124, 162, 62) if glass else rgba((223, 228, 234)))
        img.paste(line, (14, hh - 1), line)
        rows = self._rows
        vis = self._visible_count()
        max_scroll = max(0, len(rows) - vis)
        self._scroll = max(0, min(self._scroll, max_scroll))
        if self._sel is not None:
            ids = [r["iid"] for r in rows]
            if self._sel in ids:
                si = ids.index(self._sel)
                if si < self._scroll:
                    self._scroll = si
                elif si >= self._scroll + vis:
                    self._scroll = si - vis + 1
        y0 = hh + 4
        step = self._row_h + self._row_gap
        for vi in range(vis):
            i = self._scroll + vi
            if i >= len(rows):
                break
            row = rows[i]
            ry0 = y0 + vi * step
            ry1 = ry0 + self._row_h - 1
            rx0, rx1 = 7, w - 8
            selected = (row["iid"] == self._sel)
            hovered = (i == self._hover)
            if selected:
                if glass:
                    _grad_solid(img, (rx0, ry0, rx1, ry1), 10,
                                mix(accent, (255, 255, 255), 0.84), mix(accent, (255, 255, 255), 0.92),
                                outline=rgba(accent, 105))
                else:
                    _panel_solid(img, (rx0, ry0, rx1, ry1), 8, mix(accent, (255, 255, 255), 0.88),
                                 outline=rgba(accent, 110))
            elif hovered:
                _panel_solid(img, (rx0, ry0, rx1, ry1), 10, (255, 255, 255) if not glass else mix((250, 252, 255), (255, 255, 255), 0.5))
            ic_col = accent if selected else (96, 107, 126)
            ic = icon_img("phone", ic_col, 16)
            img.paste(ic, (18, ry0 + (self._row_h - 16) // 2), ic)
            d = ImageDraw.Draw(img)
            label = str(row["values"][0]) if row["values"] else ""
            state_txt = str(row["values"][1]).upper() if len(row["values"]) > 1 else ""
            fnt = font_sb(10) if selected else font(10)
            d.text((42, ry0 + self._row_h / 2 + 0.5), truncate_text(label, fnt, col2_x0 - 52),
                   font=fnt, fill=rgba(INK), anchor="lm")
            if state_txt == "READY":
                st_col = (22, 163, 74)
            elif state_txt == "ALLOW USB DEBUG":
                st_col = (217, 119, 6)
            elif state_txt in ("OFFLINE", "UNAUTHORIZED"):
                st_col = DANGER
            else:
                st_col = MUTED
            fst = font_sb(8)
            disp = state_txt if state_txt else "—"
            tw = int(fst.getlength(disp))
            pw = tw + (26 if state_txt == "READY" else 16)
            px0 = int(round(col2_cx - pw / 2))
            py0 = ry0 + (self._row_h - 20) // 2
            _panel_solid(img, (px0, py0, px0 + pw - 1, py0 + 19), 10,
                         mix(st_col, (255, 255, 255), 0.88), outline=rgba(mix(st_col, (255, 255, 255), 0.55)))
            d = ImageDraw.Draw(img)
            if state_txt == "READY":
                dot = rr_layer(6, 6, 3, fill=rgba(st_col))
                img.paste(dot, (px0 + 8, py0 + 7), dot)
                d.text((px0 + 18, py0 + 10.5), disp, font=fst, fill=rgba(st_col), anchor="lm")
            else:
                d.text((px0 + pw / 2, py0 + 10.5), disp, font=fst, fill=rgba(st_col), anchor="mm")
        if not rows:
            d = ImageDraw.Draw(img)
            d.text((w / 2, hh + (h - hh) / 2), "—", font=font(14), fill=rgba((178, 186, 200)), anchor="mm")
        if max_scroll > 0:
            track_y0, track_y1 = hh + 8, h - 10
            th = track_y1 - track_y0
            thumb_h = max(26, int(th * vis / len(rows)))
            thumb_y = track_y0 + int((th - thumb_h) * (self._scroll / max_scroll))
            th_img = rr_layer(5, thumb_h, 2, fill=rgba(mix((244, 247, 253), (96, 116, 155), 0.55)))
            img.paste(th_img, (w - 8, thumb_y), th_img)
        self._img = ImageTk.PhotoImage(img.convert("RGB"))
        super().configure(image=self._img)


class GlassLog(tk.Frame):
    """Поле логу з закругленим скляним фоном і тонким скролбаром."""

    def __init__(self, master, app, bg_crop, x, y, width, height, radius=12,
                 font=("Consolas", 9)):
        self.app = app
        self._font = font
        self.text = None
        self._iw, self._ih = int(width), int(height)
        self._bg = bg_crop.convert("RGBA")
        self._radius = radius
        self._m = 5
        glass = app.design == "glass"
        region = self._bg.convert("RGB").filter(ImageFilter.GaussianBlur(10))
        if glass:
            pc = Image.blend(region, Image.new("RGB", (self._iw, self._ih), (255, 255, 255)), 0.60)
            pc_rgb = pc.getpixel((self._iw // 2, self._ih // 2))
        else:
            pc_rgb = (255, 255, 255)
        self._pc = tuple(int(v) for v in pc_rgb)
        self._pc_hex = "#%02x%02x%02x" % self._pc
        corner = self._bg.convert("RGB").getpixel((1, 1))
        self._corner_hex = "#%02x%02x%02x" % corner
        super().__init__(master, bd=0, highlightthickness=0, bg=self._corner_hex)
        self._bg_img = None
        self._sb_img = None
        self._yview = (0.0, 1.0)
        self._sb_drag = None
        self._m = 5
        self._left = self._m + 14
        self._top = self._m + 10
        self._sb_w = 5
        self._sb_x = self._iw - self._m - 10 - self._sb_w
        self._text_w = max(20, self._sb_x - 6 - self._left)
        self._text_h = max(20, self._ih - 2 * self._top)
        self._render_bg()
        self._bg_lbl = tk.Label(self, image=self._bg_img, bd=0, highlightthickness=0,
                                bg=self._corner_hex)
        self._bg_lbl.place(x=0, y=0, width=self._iw, height=self._ih)
        accent = app.accent
        sel_bg = hx(mix(accent, (255, 255, 255), 0.68))
        self.text = tk.Text(self, bd=0, highlightthickness=0, relief="flat", wrap="word",
                            bg=self._pc_hex, fg=hx(INK), insertbackground=hx(INK),
                            font=self._font, padx=0, pady=0,
                            selectbackground=sel_bg, selectforeground=hx(INK),
                            inactiveselectbackground=sel_bg, spacing1=1, spacing3=1)
        self.text.place(x=self._left, y=self._top, width=self._text_w, height=self._text_h)
        self.text.configure(state="disabled")
        self._sb = tk.Canvas(self, width=self._sb_w, height=self._text_h, bd=0,
                             highlightthickness=0, bg=self._pc_hex)
        self._sb.place(x=self._sb_x, y=self._top, width=self._sb_w, height=self._text_h)
        self.text.configure(yscrollcommand=self._on_yscroll)
        for w in (self.text, self._sb, self):
            w.bind("<MouseWheel>", self._on_wheel)
        self._sb.bind("<Button-1>", self._sb_click)
        self._sb.bind("<B1-Motion>", self._sb_drag_move)
        self._sb.bind("<ButtonRelease-1>", self._sb_release)
        self._draw_sb()
        self.place(x=x, y=y, width=self._iw, height=self._ih)

    def _render_bg(self):
        app = self.app
        w, h, m = self._iw, self._ih, self._m
        img = self._bg.copy()
        box = (m, m, w - m - 1, h - m - 1)
        x0, y0, x1, y1 = box
        bw, bh = x1 - x0 + 1, y1 - y0 + 1
        if app.design == "glass":
            _soft_shadow(img, (x0 + 1, y0 + 2, x1 + 1, y1 + 2), self._radius, blur=3,
                         color=(30, 50, 95, 46), dy=2)
            mask = rr_mask(bw, bh, self._radius)
            img.paste(Image.new("RGBA", (bw, bh), rgba(self._pc)), (x0, y0), mask)
            ol = rr_layer(bw, bh, self._radius, outline=(255, 255, 255, 235), width=1)
            img.paste(ol, (x0, y0), ol)
            oh = rr_layer(bw + 2, bh + 2, self._radius + 1, outline=(125, 145, 185, 70), width=1)
            img.paste(oh, (x0 - 1, y0 - 1), oh)
        else:
            _soft_shadow(img, box, 8, blur=3, color=(25, 35, 55, 26), dy=2)
            _panel_solid(img, box, 8, self._pc, outline=rgba((222, 228, 235)))
        self._bg_img = ImageTk.PhotoImage(img.convert("RGB"))

    def _on_yscroll(self, first, last):
        try:
            a, b = float(first), float(last)
        except Exception:  # noqa: BLE001
            return
        if abs(a - self._yview[0]) > 1e-4 or abs(b - self._yview[1]) > 1e-4:
            self._yview = (a, b)
            self._draw_sb()

    def _draw_sb(self):
        if not hasattr(self, "_sb") or self._sb is None:
            return
        self._sb.delete("all")
        self._sb_img = None
        first, last = self._yview
        if first <= 0.001 and last >= 0.999:
            return
        h = self._text_h
        y0 = int(first * h)
        y1 = int(last * h)
        if y1 - y0 < 24:
            y1 = min(h, y0 + 24)
        if y1 > h:
            y1 = h
        thumb = rr_layer(self._sb_w, max(6, y1 - y0), self._sb_w // 2,
                         fill=rgba(mix(self._pc, (96, 116, 155), 0.55)))
        self._sb_img = ImageTk.PhotoImage(thumb)
        self._sb.create_image(0, y0, image=self._sb_img, anchor="nw")

    def _on_wheel(self, e):
        if self.text is None:
            return "break"
        step = int(-e.delta / 120) if e.delta else 0
        if step:
            self.text.yview_scroll(step * 3, "units")
        return "break"

    def _sb_click(self, e):
        first, last = self._yview
        h = max(1, self._text_h)
        ty0 = int(first * h)
        ty1 = max(int(last * h), ty0 + 24)
        if ty0 <= e.y <= ty1:
            self._sb_drag = (e.y, first)
        else:
            self.text.yview_moveto(max(0.0, min(1.0, (e.y - 12) / h)))

    def _sb_drag_move(self, e):
        if self._sb_drag is None:
            return
        y_start, first = self._sb_drag
        h = max(1, self._text_h)
        span = max(0.0, self._yview[1] - self._yview[0])
        delta = (e.y - y_start) / h
        self.text.yview_moveto(max(0.0, min(1.0 - span, first + delta)))

    def _sb_release(self, _e=None):
        self._sb_drag = None

    # ----- Проксі методів tk.Text -----
    def insert(self, *args, **kw):
        res = self.text.insert(*args, **kw)
        try:
            self._on_yscroll(*self.text.yview())
        except Exception:  # noqa: BLE001
            pass
        return res

    def delete(self, *args, **kw):
        res = self.text.delete(*args, **kw)
        try:
            self._on_yscroll(*self.text.yview())
        except Exception:  # noqa: BLE001
            pass
        return res

    def see(self, *args, **kw):
        return self.text.see(*args, **kw)

    def yview(self, *args):
        return self.text.yview(*args)

    def get(self, *args, **kw):
        return self.text.get(*args, **kw)

    def configure(self, cnf=None, **kw):
        if getattr(self, "text", None) is None:
            return super().configure(cnf, **kw)
        if isinstance(cnf, dict):
            kw = {**cnf, **kw}
            cnf = None
        proxy_keys = ("state", "wrap", "font", "fg", "insertbackground", "padx", "pady",
                      "spacing1", "spacing3")
        proxy = {k: kw.pop(k) for k in list(kw) if k in proxy_keys}
        res = None
        if cnf is not None or kw:
            res = super().configure(cnf, **kw)
        if proxy:
            self.text.configure(**proxy)
        return res

    config = configure

class GlassEntry(tk.Frame):
    """Скляне поле вводу: закруглений фон (PIL) + прозорий tk.Entry всередині."""

    def __init__(self, master, app, bg_color, x, y, width, height=40, textvariable=None,
                 radius=12, font_size=10, placeholder=""):
        self.app = app
        self._iw, self._ih = int(width), int(height)
        self._radius = radius
        self._font_size = font_size
        self._placeholder = placeholder
        self._state = "normal"
        self._focus = False
        self._hover = False
        self._img = None
        self._page_rgb = self._parse_color(bg_color)
        self._page_hex = "#%02x%02x%02x" % self._page_rgb
        self._fill_rgb = self._compute_fill()
        self._fill_hex = "#%02x%02x%02x" % self._fill_rgb
        super().__init__(master, bd=0, highlightthickness=0, bg=self._page_hex, takefocus=1)
        self._bg_lbl = tk.Label(self, bd=0, highlightthickness=0, bg=self._page_hex)
        self._bg_lbl.place(x=0, y=0, width=self._iw, height=self._ih)
        self.entry = tk.Entry(self, textvariable=textvariable, bd=0, relief="flat",
                              highlightthickness=0, bg=self._fill_hex, fg=hx(INK),
                              insertbackground=hx(app.accent), disabledbackground=self._fill_hex,
                              disabledforeground=hx(MUTED), font=("Segoe UI", font_size),
                              selectbackground=hx(mix(app.accent, (255, 255, 255), 0.68)),
                              selectforeground=hx(INK))
        self.entry.place(x=16, y=6, width=max(10, self._iw - 32), height=max(10, self._ih - 12))
        self._render()
        self._bg_lbl.bind("<Button-1>", lambda e: self.focus_set())
        for seq in ("<FocusIn>", "<FocusOut>"):
            self.entry.bind(seq, self._on_state, add="+")
        self.entry.bind("<Enter>", lambda e: self._on_wrapper_state(True), add="+")
        self.entry.bind("<Leave>", lambda e: self._on_wrapper_state(False), add="+")
        self.place(x=x, y=y, width=self._iw, height=self._ih)

    @staticmethod
    def _parse_color(c):
        if isinstance(c, str):
            c = c.strip().lstrip("#")
            if len(c) >= 6:
                try:
                    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))
                except Exception:  # noqa: BLE001
                    return BG
            return BG
        return tuple(int(v) for v in c[:3])

    def _compute_fill(self):
        if self.app.design == "glass":
            return mix(self._page_rgb, WHITE, 0.68)
        return WHITE

    def set_bg_hex(self, color):
        rgb = self._parse_color(color)
        if rgb == self._page_rgb:
            return
        self._page_rgb = rgb
        self._page_hex = "#%02x%02x%02x" % rgb
        self._fill_rgb = self._compute_fill()
        self._fill_hex = "#%02x%02x%02x" % self._fill_rgb
        try:
            super().configure(bg=self._page_hex)
        except Exception:  # noqa: BLE001
            pass
        try:
            self._bg_lbl.configure(bg=self._page_hex)
            self.entry.configure(bg=self._fill_hex, disabledbackground=self._fill_hex)
        except Exception:  # noqa: BLE001
            pass
        try:
            self._render()
        except Exception:  # noqa: BLE001
            pass

    def _on_wrapper_state(self, val):
        if self._hover != val:
            self._hover = val
            self._render()

    def _on_state(self, _e=None):
        try:
            self._focus = (self.focus_get() is self.entry)
        except Exception:  # noqa: BLE001
            self._focus = False
        self._render()

    def _render(self):
        app = self.app
        w, h, r = self._iw, self._ih, self._radius
        img = Image.new("RGBA", (w, h), rgba(self._page_rgb))
        base = img.copy()
        accent = app.accent
        active = self._focus and self._state != "disabled"
        if app.design == "glass":
            _soft_shadow(img, (2, 2, w - 3, h - 2), r - 1, blur=3,
                         color=(30, 50, 95, 34), dy=1)
            fill = mix(accent, (255, 255, 255), 0.92) if not active else mix(accent, (255, 255, 255), 0.86)
            outline = rgba(accent, 225) if active else (140, 160, 196, 230)
            _panel_solid(img, (1, 1, w - 2, h - 2), r - 1, fill, outline=outline)
            hl = rr_layer(w - 2, h - 2, r - 1, outline=(255, 255, 255, 220), width=1)
            img.alpha_composite(hl, (2, 2))
            if self._hover and not active and self._state != "disabled":
                _tint_round(img, (2, 2, w - 3, h - 3), r - 1, rgba(accent, 20))
        else:
            border = accent if active else BORDER
            _panel_solid(img, (1, 1, w - 2, h - 2), 8, (255, 255, 255), outline=rgba(border))
        self._img = ImageTk.PhotoImage(img.convert("RGB"))
        self._bg_lbl.configure(image=self._img)

    def _apply_state(self):
        try:
            self.entry.configure(state=self._state)
        except Exception:  # noqa: BLE001
            pass
        try:
            self._render()
        except Exception:  # noqa: BLE001
            pass

    # API сумісний з tk.Entry
    def get(self):
        return self.entry.get()

    def insert(self, *args, **kw):
        return self.entry.insert(*args, **kw)

    def delete(self, *args, **kw):
        return self.entry.delete(*args, **kw)

    def focus_set(self):
        try:
            self.entry.focus_set()
        except Exception:  # noqa: BLE001
            pass

    def bind(self, sequence=None, func=None, add=None):
        if sequence is not None and func is not None:
            try:
                self.entry.bind(sequence, func, add)
                self._bg_lbl.bind(sequence, func, add)
                super().bind(sequence, func, add)
            except Exception:  # noqa: BLE001
                pass
            return None
        return super().bind(sequence, func, add)

    def configure(self, cnf=None, **kw):
        if isinstance(cnf, dict):
            kw = {**cnf, **kw}
            cnf = None
        state = kw.pop("state", None)
        res = super().configure(cnf, **kw) if (cnf is not None or kw) else None
        if state is not None:
            self._state = state
            self._apply_state()
        return res

    config = configure


class ToolTip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip = None
        self.after_id = None
        widget.bind("<Enter>", self.schedule, add="+")
        widget.bind("<Leave>", self.hide, add="+")
        widget.bind("<Motion>", self.on_motion, add="+")
        widget.bind("<Button-1>", self.hide, add="+")
        widget.bind("<Destroy>", self.hide, add="+")

    def schedule(self, _e=None):
        if self.tip is None and self.after_id is None:
            self.after_id = self.widget.after(350, self.show)

    def on_motion(self, _e=None):
        if self.tip is not None:
            self.hide()
            self.schedule()

    def show(self):
        self.after_id = None
        if self.tip:
            return
        x = self.widget.winfo_pointerx() + 16
        y = self.widget.winfo_pointery() + 20
        self.tip = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        tk.Label(tw, text=self.text, bg=hx(INK), fg="#ffffff",
                 font=("Segoe UI", 9), padx=9, pady=5).pack()
        tw.attributes("-topmost", True)

    def hide(self, _e=None):
        if self.after_id:
            self.widget.after_cancel(self.after_id)
            self.after_id = None
        if self.tip:
            self.tip.destroy()
            self.tip = None


class App:
    def __init__(self, root):
        self.root = root
        self.proc = None
        self.reader = None
        self.log_queue = queue.Queue()
        self.devices = []
        self.after_id = None
        self.icon = None
        self.inject_reported = False
        self.update_busy = False
        self.blur_on = False
        self.blur_overlay = None
        self.blur_toggles = []
        self.blur_labels = []
        self.active_nav_key = "home"
        self.focus_refs = {}
        self.segs = []
        self.ip_entries = []
        self.imgs = {}
        self.tips = {}
        appearance = load_appearance()
        self.lang = appearance["lang"]
        self.theme = appearance["theme"]
        self.design = appearance["design"]
        self.adb_busy = False
        self.cast_busy = False
        self.platform = "android"
        self.ios_receiver = None
        self.ios_settings_obj = None
        self.ios_frame = None
        self.ios_frame_lock = threading.Lock()
        self.ios_event_queue = queue.Queue()
        self.ios_status_kind = "off"
        self.ios_generation = 0
        self.ios_stopping = False
        self.ios_stream_active = False
        self.ios_device_name = "iPhone"
        self.ios_last_frame = None
        self.ios_source_size = None
        self.ios_timer_active = False
        self.ios_received_frames = 0
        self.ios_drawn_frames = 0
        self.ios_fps_since = time.perf_counter()
        self.ios_fps_var = tk.StringVar(value=str(appearance["ios_fps"]))
        self.ios_quality_var = tk.StringVar(value=appearance["ios_quality"])
        self.ios_connection_fps = appearance["ios_fps"]

        self.mode = tk.StringVar(value="usb")
        self.ctrl_var = tk.BooleanVar(value=True)
        self.sound_var = tk.BooleanVar(value=True)
        self.top_var = tk.BooleanVar(value=False)
        self.touch_var = tk.BooleanVar(value=False)
        self.ios_audio_var = tk.BooleanVar(value=True)
        self.res_var = tk.StringVar(value="1080p")
        self.fps_var = tk.StringVar(value="60")
        self.quality_var = tk.StringVar(value="HIGH")
        self.ip_var = tk.StringVar(value="192.168.1.100:5555")

        root.title(f"{APP_NAME} {APP_VERSION} — Android / iOS Mirror")
        root.geometry(f"{W}x{H}")
        root.resizable(True, True)
        root.minsize(900, 520)
        root.configure(bg=hx(BG))
        root.grid_rowconfigure(0, weight=1)
        root.grid_columnconfigure(0, weight=1)
        self.viewport = tk.Canvas(root, bd=0, highlightthickness=0, bg=hx(BG))
        self.viewport.grid(row=0, column=0, sticky="nsew")
        self.hscroll = ttk.Scrollbar(root, orient="horizontal", command=self.viewport.xview)
        self.vscroll = ttk.Scrollbar(root, orient="vertical", command=self.viewport.yview)
        self.viewport.configure(xscrollcommand=self.hscroll.set, yscrollcommand=self.vscroll.set)
        self.surface = tk.Frame(self.viewport, width=W, height=H, bd=0, highlightthickness=0, bg=hx(BG))
        self.surface_window = self.viewport.create_window(0, 0, anchor="nw", window=self.surface, width=W, height=H)
        self.surface_width, self.surface_height = W, H
        self.viewport.configure(scrollregion=(0, 0, W, H))
        self.resize_job = None
        root.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

        # The native renderer host lives outside page frames so rebuilding a theme
        # never destroys a live scrcpy child window.
        self.android_panel = tk.Frame(self.surface, bd=0, highlightthickness=0, bg=hx(BG))
        self.android_header = tk.Label(self.android_panel, font=("Segoe UI Semibold", 12),
                                       fg=hx(INK), bg=hx(BG), anchor="w")
        self.android_header.place(x=16, y=14, width=506, height=40)
        self.android_host = tk.Frame(self.android_panel, bg="#090b10", bd=0, highlightthickness=0)
        self.android_host.place(x=16, y=72, width=506, height=452)
        self.android_wait_lbl = tk.Label(self.android_host, fg="#ffffff", bg="#090b10",
                                         font=("Segoe UI", 12))
        self.android_wait_lbl.place(relx=.5, rely=.5, anchor="center")
        self.android_embed = EmbeddedAndroidWindow(self.android_host)
        self.android_deadline = 0.0
        self.android_topmost = None
        self.android_external = False
        self.android_retry_used = False
        self.android_attached_at = 0.0
        self.android_serial = None

        self.build_root_background()
        self.build_toolbar()
        self.build_statusbar()
        self.rebuild()
        self.setup_tray()
        self.check_binaries()
        self.refresh_devices()
        threading.Thread(target=self.cast_receiver_aumid, daemon=True).start()
        self.pump_log()
        self.ios_render_loop()
        self.blur_follow_loop()
        root.bind("<Configure>", self.window_resized, add="+")

    def window_resized(self, event):
        if event.widget is not self.root:
            return
        if self.resize_job is not None:
            self.root.after_cancel(self.resize_job)
        self.resize_job = self.root.after(60, self.layout_window)

    def preview_size(self):
        return (506 + max(0, self.surface_width - W), 452 + max(0, self.surface_height - H))

    def layout_window(self):
        self.resize_job = None
        rw, rh = self.root.winfo_width(), self.root.winfo_height()
        if rw <= 1 or rh <= 1:
            return
        # Keep the existing design usable when smaller via scrollbars. Extra space
        # is assigned to the native/embedded video preview when larger.
        bar_width = self.vscroll.winfo_reqwidth()
        bar_height = self.hscroll.winfo_reqheight()
        vertical = rh < H or (rw < W and rh - bar_height < H)
        horizontal = rw < W or (vertical and rw - bar_width < W)
        if horizontal and rh - bar_height < H:
            vertical = True
        if horizontal:
            self.hscroll.grid(row=1, column=0, sticky="ew")
        else:
            self.hscroll.grid_remove()
            self.viewport.xview_moveto(0)
        if vertical:
            self.vscroll.grid(row=0, column=1, sticky="ns")
        else:
            self.vscroll.grid_remove()
            self.viewport.yview_moveto(0)
        sw = max(W, rw - (bar_width if vertical else 0))
        sh = max(H, rh - (bar_height if horizontal else 0))
        if (sw, sh) == (self.surface_width, self.surface_height):
            return
        self.surface_width, self.surface_height = sw, sh
        self.viewport.itemconfigure(self.surface_window, width=sw, height=sh)
        self.viewport.configure(scrollregion=(0, 0, sw, sh))
        self.resize_pages()

    def extend_background(self, image, width, height):
        if image.size == (width, height):
            return image.copy()
        iw, ih = image.size
        extended = Image.new("RGB", (width, height), image.getpixel((iw - 1, ih - 1))[:3])
        extended.paste(image, (0, 0))
        if width > iw:
            extended.paste(image.crop((iw - 1, 0, iw, ih)).resize((width - iw, ih)), (iw, 0))
        if height > ih:
            extended.paste(image.crop((0, ih - 1, iw, ih)).resize((iw, height - ih)), (0, ih))
        return extended

    def refresh_root_background(self):
        backdrop = self.extend_background(self.root_bg_pil, self.surface_width, self.surface_height)
        extra = self.surface_width - W
        if extra and hasattr(self, "_badge_box"):
            x0, y0, x1, y1 = self._badge_box
            badges = self.root_bg_pil.crop(self._badge_box)
            backdrop.paste(self._badge_backdrop, (x0, y0))
            backdrop.paste(badges, (x0 + extra, y0))
        self.root_display_bg = backdrop
        self.imgs["root"] = ImageTk.PhotoImage(backdrop)
        self.root_bg_lbl.configure(image=self.imgs["root"])
        if hasattr(self, "plat_lbl"):
            x = 1144 + extra
            self._plat_bg_crop = backdrop.crop((x, 78, x + 196, 112)).convert("RGBA")
            self.photo("plat", self.platform_pil(self.platform, self._plat_bg_crop))
            self.plat_lbl.configure(image=self.imgs["plat"])
            self.plat_lbl.place_configure(x=x)

    def refresh_page_background(self, name):
        label = self._page_bg_labels[name]
        pil = self._page_pil[name]
        width = TAB_W + self.surface_width - W
        height = TAB_H + self.surface_height - H
        if (width, height) == (TAB_W, TAB_H):
            display = pil
        else:
            display = self.root_display_bg.crop((TAB_X, TAB_Y, TAB_X + width, TAB_Y + height))
            display.paste(pil, (0, 0))
        key = "pagebg_" + name
        self.imgs[key] = ImageTk.PhotoImage(display)
        label.configure(image=self.imgs[key])
        label.place_configure(width=width, height=height)

    def resize_pages(self):
        self.refresh_root_background()
        width = TAB_W + self.surface_width - W
        height = TAB_H + self.surface_height - H
        self.content.place_configure(width=width, height=height)
        for page in self.pages.values():
            page.place_configure(width=width, height=height)
        for name in self._page_bg_labels:
            self.refresh_page_background(name)
        self.statusbar_lbl.place_configure(y=self.surface_height - 28, width=self.surface_width-40)
        self._render_statusbar()
        if hasattr(self, "ios_screen"):
            pw, ph = self.preview_size()
            self.ios_screen.place_configure(width=pw, height=ph)
            self._ios_screen_bg = self.page_crop("ios", 552, 76, pw, ph)
            if self.ios_stream_active and self.ios_last_frame is not None:
                self.ios_draw_frame(self.ios_last_frame, fresh=False)
            else:
                self._set_ios_placeholder(self.ios_status_kind)
        self.update_android_host()

    @property
    def accent(self):
        return THEMES[self.theme][0]

    def t(self, key, **kwargs):
        s = T[self.lang].get(key, key)
        try:
            return s.format(**kwargs)
        except Exception:  # noqa: BLE001
            return s

    # ---------- Малювання ----------
    def wallpaper_pil(self):
        """Кешовані шпалери вікна: пастельний градієнт + акцентні «хмари» (як на iPhone)."""
        key = self.accent
        cache = getattr(self, "_wallpaper_cache", None)
        if cache is None:
            cache = self._wallpaper_cache = {}
        if key in cache:
            return cache[key]
        top, bottom = (245, 249, 255), mix(key, (235, 243, 255), 0.77)
        img = Image.new("RGB", (1, H), top)
        px = img.load()
        for y in range(H):
            t = y / max(1, H - 1)
            c = mix(top, bottom, t * t * (3 - 2 * t) * 0.55 + t * 0.45)
            px[0, y] = c
        img = img.resize((W, H))
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        pale = mix(self.accent, (255, 255, 255), 0.55)
        soft = mix(self.accent, (176, 208, 255), 0.55)
        od.ellipse((-260, -300, 580, 420), fill=pale + (205,))
        od.ellipse((820, -320, 1640, 400), fill=(172, 206, 255, 120))
        od.ellipse((-220, 420, 640, 1060), fill=(184, 220, 248, 112))
        od.ellipse((660, 360, 1680, 1080), fill=soft + (170,))
        od.ellipse((240, 470, 1100, 1160), fill=(196, 184, 255, 78))
        od.ellipse((980, 80, 1520, 640), fill=(255, 208, 234, 76))
        od.ellipse((40, 60, 680, 600), fill=(255, 255, 255, 115))
        od.ellipse((-160, 120, 240, 640), fill=pale + (80,))
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
        img = img.filter(ImageFilter.GaussianBlur(54))
        cache[key] = img
        return img

    def glass_base(self, w, h):
        if (w, h) == (W, H):
            return self.wallpaper_pil().copy()
        return self.wallpaper_pil().crop((TAB_X, TAB_Y, TAB_X + w, TAB_Y + h)).copy()

    def glass_fill(self, img, box, radius, tint=0.58, blur=8, outline=None,
                   outer_hairline=None, base=None):
        """Матове «морозне скло»: розмиття фону + біла заливка + контур."""
        x0, y0, x1, y1 = [int(round(v)) for v in box]
        w, h = x1 - x0 + 1, y1 - y0 + 1
        if w <= 1 or h <= 1:
            return
        src_img = base if base is not None else img
        src = src_img.crop((x0, y0, x1 + 1, y1 + 1)).convert("RGB")
        if blur:
            src = src.filter(ImageFilter.GaussianBlur(blur))
        frosted = Image.blend(src, Image.new("RGB", (w, h), (255, 255, 255)),
                              max(0.0, min(1.0, tint)))
        img.paste(frosted.convert("RGBA"), (x0, y0), rr_mask(w, h, radius))
        if outline is not None:
            ol = rr_layer(w, h, radius, outline=outline, width=1)
            img.paste(ol, (x0, y0), ol)
        if outer_hairline is not None:
            oh = rr_layer(w + 2, h + 2, radius + 1, outline=outer_hairline, width=1)
            img.paste(oh, (x0 - 1, y0 - 1), oh)

    def _card(self, img, base, box, radius=None):
        x0, y0, x1, y1 = [int(round(v)) for v in box]
        if self.design == "glass":
            r = 18 if radius is None else radius
            _soft_shadow(img, (x0, y0 + 1, x1, y1 + 1), r, blur=8,
                         color=(30, 47, 88, 38), dy=3)
            self.glass_fill(img, box, r, tint=0.34, blur=14,
                            outline=(255, 255, 255, 245),
                            outer_hairline=(112, 132, 172, 65), base=base)
            rim = rr_layer(x1 - x0 - 1, y1 - y0 - 1, r - 1,
                           outline=(255, 255, 255, 105), width=1)
            img.alpha_composite(rim, (x0 + 1, y0 + 1))
        else:
            r = 10 if radius is None else radius
            _soft_shadow(img, (x0, y0 + 1, x1, y1 + 1), r, blur=5,
                         color=(30, 42, 64, 24), dy=2)
            _panel_solid(img, box, r, (255, 255, 255), outline=rgba((219, 224, 231)))

    def _inset_panel(self, img, box, radius=14, alpha=64, outline=(255, 255, 255, 195),
                     hairline=(125, 145, 185, 58)):
        x0, y0, x1, y1 = [int(round(v)) for v in box]
        if self.design == "glass":
            _tint_round(img, (x0, y0, x1, y1), radius, (255, 255, 255, alpha),
                        outline=outline, hairline=hairline)
        else:
            _panel_solid(img, (x0, y0, x1, y1), 8, (247, 249, 251),
                         outline=rgba((225, 229, 235)))

    def _icon_chip(self, img, x, y, kind, size=36, icon_size=18):
        x1, y1 = x + size - 1, y + size - 1
        if self.design == "glass":
            _tint_round(img, (x, y, x1, y1), 11,
                        rgba(mix(self.accent, (255, 255, 255), 0.80), 232),
                        outline=rgba(self.accent, 82), hairline=(255, 255, 255, 150))
        else:
            _panel_solid(img, (x, y, x1, y1), 7,
                         mix(self.accent, (255, 255, 255), 0.86), outline=rgba(self.accent, 90))
        ic = icon_img(kind, self.accent, icon_size)
        img.alpha_composite(ic, (x + (size - icon_size) // 2, y + (size - icon_size) // 2))

    def _page_header(self, img, x, y, kind, text, x1):
        self._icon_chip(img, x, y, kind, 28, 16)
        d = ImageDraw.Draw(img)
        d.text((x + 38, y + 14.5), text, font=font_sb(12), fill=rgba(INK), anchor="lm")
        if self.design == "glass":
            _tint_round(img, (x, y + 40, x1, y + 40), 0,
                        (110, 132, 170, 48))
        else:
            _tint_round(img, (x, y + 40, x1, y + 40), 0, rgba((224, 228, 234)))

    def bg_color_at(self, x, y):
        """Колір фону в точці — щоб віджети з суцільним bg зливалися зі «склом»."""
        img = getattr(self, "root_bg_pil", None)
        if img is None:
            return hx(BG)
        try:
            px = img.getpixel((max(0, min(W - 1, int(x))), max(0, min(H - 1, int(y)))))
            return "#%02x%02x%02x" % (px[0], px[1], px[2])
        except Exception:  # noqa: BLE001
            return hx(BG)

    def page_crop(self, name, x, y, w, h):
        w, h = max(1, int(round(w))), max(1, int(round(h)))
        pil = getattr(self, "_page_pil", {}).get(name)
        if pil is None:
            return Image.new("RGBA", (w, h), (244, 246, 250, 255))
        x, y = int(round(x)), int(round(y))
        sx0, sy0 = max(0, min(pil.width, x)), max(0, min(pil.height, y))
        sx1, sy1 = max(0, min(pil.width, x + w)), max(0, min(pil.height, y + h))
        crop = pil.crop((sx0, sy0, sx1, sy1)).convert("RGBA")
        if crop.size != (w, h):
            canvas = Image.new("RGBA", (w, h), pil.getpixel((min(pil.width - 1, max(0, sx0)),
                                                              min(pil.height - 1, max(0, sy0)))) + (255,))
            canvas.paste(crop, (sx0 - x, sy0 - y))
            return canvas
        return crop

    def page_bg_hex(self, name, x, y):
        pil = getattr(self, "_page_pil", {}).get(name)
        if pil is None:
            return hx(BG)
        try:
            px = pil.getpixel((max(0, min(pil.width - 1, int(x))),
                               max(0, min(pil.height - 1, int(y)))))
            return "#%02x%02x%02x" % px[:3]
        except Exception:  # noqa: BLE001
            return hx(BG)

    def _follow(self, widget, page, x, y, w, h):
        lst = getattr(self, "_follow_bg", None)
        if lst is None:
            lst = self._follow_bg = []
        lst.append((widget, page, int(x), int(y), int(w), int(h)))

    def _apply_follow_bg(self, pages=None):
        for widget, page, x, y, w, h in list(getattr(self, "_follow_bg", [])):
            if pages is not None and page not in pages:
                continue
            hexc = self.page_bg_hex(page, x + w // 2, y + h // 2)
            try:
                if isinstance(widget, GlassEntry):
                    widget.set_bg_hex(hexc)
                else:
                    widget.configure(bg=hexc)
            except Exception:  # noqa: BLE001
                pass

    def _page_btn(self, master, page, key, text, x, y, w, h, cmd, kind=None, tip=None,
                  dark=False, font_size=None, radius=None, follow=False):
        bg = self.page_bg_hex(page, x + w // 2, y + h // 2)
        btn = self.text_btn(key, text, w, h, cmd, kind, master, tip, dark=dark,
                            font_size=font_size, radius=radius, bg=bg)
        btn.place(x=x, y=y)
        if follow:
            self._follow(btn, page, x, y, w, h)
        return btn

    def build_root_background(self):
        if self.design == "glass":
            img = self.wallpaper_pil().copy().convert("RGBA")
        else:
            flat = Image.new("RGB", (W, H), BG)
            db = ImageDraw.Draw(flat)
            for x in range(0, W, 40):
                db.line((x, 0, x, H), fill=GRID, width=1)
            for y in range(0, H, 40):
                db.line((0, y, W, y), fill=GRID, width=1)
            img = flat.convert("RGBA")
        d = ImageDraw.Draw(img)
        f_title = font_sb(27)
        d.text((28, 9), "CAST", font=f_title, fill=rgba(INK))
        tw = d.textlength("CAST", font=f_title)
        d.text((28 + tw, 9), "SCREEN", font=f_title, fill=rgba(self.accent))
        d.text((30, 48), self.t("sub"), font=font(11), fill=rgba(MUTED))
        if self.design == "glass":
            _tint_round(img, (28, 133, 1332, 133), 0, (255, 255, 255, 125))
            _tint_round(img, (28, 134, 1332, 134), 0, (117, 137, 175, 64))
        else:
            _tint_round(img, (28, 133, 1332, 133), 0, rgba(BORDER))
        # Бейджі версії — рівно по правому краю
        fw = font_sb(10)
        badge_specs = [(f"v{APP_VERSION}", self.accent),
                       (f"SCRCPY {SCRCPY_VERSION}", INK),
                       ("NO WATERMARK", (22, 163, 74))]
        widths = [int(d.textlength(text, font=fw)) + 37 for text, _c in badge_specs]
        gap = 10
        bx = 1332 - (sum(widths) + gap * (len(widths) - 1))
        self._badge_box = (bx-2, 18, 1336, 52)
        self._badge_backdrop = img.crop(self._badge_box).convert("RGB")
        for (text, col), bw in zip(badge_specs, widths):
            box = (bx, 22, bx + bw - 1, 47)
            if self.design == "glass":
                _tint_round(img, box, 13, (255, 255, 255, 172),
                            outline=(255, 255, 255, 236),
                            hairline=(mix(col, (140, 155, 185), 0.45) + (85,)))
            else:
                _panel_solid(img, box, 13, (255, 255, 255), outline=rgba(BORDER))
            dot = rr_grad(7, 7, 3.5, col, col)
            img.alpha_composite(dot, (bx + 11, 31))
            d = ImageDraw.Draw(img)
            d.text((bx + 23, 35), text, font=fw, fill=rgba(col), anchor="lm")
            bx += bw + gap
        img = img.convert("RGB")
        self.root_bg_pil = img
        self.surface.configure(bg=self.bg_color_at(W-1, H-1))
        self.set_bg("root", img)

    def set_bg(self, key, pil):
        self.imgs[key] = ImageTk.PhotoImage(pil)
        if key == "root":
            if hasattr(self, "root_bg_lbl"):
                try:
                    self.root_bg_lbl.destroy()
                except Exception:  # noqa: BLE001
                    pass
            self.root_bg_lbl = tk.Label(self.surface, image=self.imgs[key], bd=0,
                                        highlightthickness=0, bg=hx(BG))
            self.root_bg_lbl.place(x=0, y=0)
            self.root_bg_lbl.lower()
            self.refresh_root_background()

    def build_toolbar(self):
        if hasattr(self, "toolbar"):
            for w in self.toolbar.values():
                try:
                    w.destroy()
                except Exception:  # noqa: BLE001
                    pass
        self.toolbar = {}
        specs = [
            ("refresh", "refresh", self.refresh_devices, "refresh_tip"),
            ("help", "help", self.show_help, "help_tip"),
            ("update", "update", self.check_updates, "update_tip"),
            ("tray", "tray", self.hide_to_tray, "tray_tip"),
            ("quit", "quit", self.quit_app, "quit_tip"),
            ("blur", "blur", self.toggle_blur, "blur_tip"),
        ]
        for i, (key, kind, cmd, tipkey) in enumerate(specs):
            x, y = 28 + i * 54, 80
            bg = self.root_bg_pil.crop((x, y, x + 44, y + 44)).convert("RGBA")
            btn = self.icon_btn("tool_" + key, kind, cmd, self.t(tipkey), bg_crop=bg)
            btn.place(x=x, y=y)
            self.toolbar[key] = btn
            self.tips[key] = btn
        # Перемикач ANDROID | IOS (правий верхній кут)
        platform_x = 1144 + self.surface_width - W
        self._plat_bg_crop = self.root_display_bg.crop((platform_x, 78, platform_x+196, 112)).convert("RGBA")
        self.photo("plat", self.platform_pil(self.platform, self._plat_bg_crop))
        self.plat_lbl = tk.Label(self.surface, image=self.imgs["plat"], bd=0,
                                 highlightthickness=0, cursor="hand2", bg=hx(BG))
        self.plat_lbl.place(x=platform_x, y=78)
        self.plat_lbl.bind("<Button-1>", self.on_platform_click)
        ToolTip(self.plat_lbl, self.t("plat_tip"))
        self.toolbar["plat"] = self.plat_lbl

    def platform_pil(self, active, bg=None):
        w, h = 196, 34
        img = bg.copy() if bg is not None else Image.new("RGBA", (w, h), (0, 0, 0, 0))
        img = img.convert("RGBA")
        glass = self.design == "glass"
        if glass:
            _tint_round(img, (0, 0, w - 1, h - 1), 14, (255, 255, 255, 74),
                        outline=(255, 255, 255, 160), hairline=(125, 145, 185, 78))
        else:
            _panel_solid(img, (0, 0, w - 1, h - 1), 9, (255, 255, 255), outline=rgba(BORDER))
        for i, label in enumerate(("ANDROID", "IOS")):
            x0, x1 = (2, 95) if i == 0 else (100, 193)
            on = active == label.lower()
            if on:
                if glass:
                    _soft_shadow(img, (x0 + 2, 3, x1 + 2, 32), 11, blur=3,
                                 color=(30, 50, 95, 46), dy=1)
                    _grad_round(img, (x0, 2, x1, 32), 11,
                                mix(self.accent, (255, 255, 255), 0.11),
                                mix(self.accent, INK, 0.05),
                                outline=rgba(mix(self.accent, (255, 255, 255), 0.32), 145))
                else:
                    _grad_round(img, (x0, 2, x1, 32), 8, self.accent, self.accent,
                                outline=rgba(self.accent))
            col = WHITE if on else (INK if glass else MUTED)
            d = ImageDraw.Draw(img)
            d.text(((x0 + x1) / 2 + 0.5, 17.5), label, font=font_sb(10),
                   fill=rgba(col), anchor="mm")
        return img

    def on_platform_click(self, event):
        self.set_platform("ios" if event.x >= 100 else "android")

    def set_platform(self, plat):
        android_pages = {"devices": "home", "graphics": "graphics", "control": "control",
                         "sound": "sound", "connect": "connect", "lang": "lang",
                         "theme": "theme", "update": "update"}
        if plat == "ios":
            self.nav_go("ios", "ios")
        else:
            page = self.active_page if self.active_page in android_pages else "devices"
            self.nav_go(android_pages[page], page)

    def build_statusbar(self):
        if hasattr(self, "statusbar_lbl"):
            try:
                self.statusbar_lbl.destroy()
            except Exception:  # noqa: BLE001
                pass
        if not hasattr(self, "_status_text"):
            self._status_text = "READY"
            self._status_color = self.accent
            self._bin_text = ""
            self._bin_color = MUTED
        self.statusbar_lbl = tk.Label(self.surface, bd=0, highlightthickness=0, bg=hx(BG))
        self.statusbar_lbl.place(x=20, y=self.surface_height-28, width=self.surface_width-40, height=24)
        self._render_statusbar()

    def _render_statusbar(self):
        lbl = getattr(self, "statusbar_lbl", None)
        if lbl is None:
            return
        try:
            if not lbl.winfo_exists():
                return
        except Exception:  # noqa: BLE001
            return
        w, h = self.surface_width-40, 24
        base = getattr(self, "root_display_bg", None)
        if base is not None:
            y = self.surface_height - 28
            img = base.crop((20, y, 20+w, y+h)).convert("RGBA")
        else:
            img = Image.new("RGBA", (w, h), rgba(BG))
        if self.design == "glass":
            _tint_round(img, (0, 0, w - 1, h - 1), 12, (255, 255, 255, 82),
                        outline=(255, 255, 255, 158), hairline=(125, 145, 185, 58))
        else:
            _panel_solid(img, (0, 0, w - 1, h - 1), 7, (255, 255, 255), outline=rgba(BORDER))
        col = tuple(self._status_color)
        dot = rr_grad(8, 8, 4, col, col)
        img.alpha_composite(dot, (14, 8))
        d = ImageDraw.Draw(img)
        d.text((28, h / 2 + 0.5), str(self._status_text), font=font_sb(9),
               fill=rgba(col), anchor="lm")
        if self._bin_text:
            d.text((w - 16, h / 2 + 0.5), self._bin_text, font=font(9),
                   fill=rgba(self._bin_color), anchor="rm")
        self.imgs["statusbar"] = ImageTk.PhotoImage(img.convert("RGB"))
        lbl.configure(image=self.imgs["statusbar"])

    def photo(self, key, pil):
        self.imgs[key] = ImageTk.PhotoImage(pil.convert("RGBA"))
        return self.imgs[key]

    def icon_btn(self, key, kind, cmd, tip=None, master=None, bg_crop=None):
        m = master or self.surface
        glass = self.design == "glass"
        base = bg_crop.copy().convert("RGBA") if bg_crop is not None else Image.new("RGBA", (44, 44), (240, 243, 248, 255))

        def make(hover):
            img = base.copy()
            if glass:
                _soft_shadow(img, (2, 2, 41, 41), 12, blur=4,
                             color=(30, 50, 95, 40), dy=2)
                self.glass_fill(img, (1, 1, 42, 42), 12,
                                tint=0.40 if hover else 0.30, blur=9,
                                outline=(255, 255, 255, 242),
                                outer_hairline=(125, 145, 185, 82), base=base)
                if hover:
                    _tint_round(img, (2, 2, 41, 41), 11,
                                rgba(self.accent, 34), outline=rgba(self.accent, 120))
            else:
                _panel_solid(img, (0, 0, 43, 43), 8,
                             (232, 237, 243) if hover else (255, 255, 255),
                             outline=rgba(self.accent if hover else BORDER))
            ic = icon_img(kind, self.accent, 20)
            img.alpha_composite(ic, (12, 12))
            return img.convert("RGB")

        self.photo(key + "_n", make(False))
        self.photo(key + "_h", make(True))
        lbl = tk.Label(m, image=self.imgs[key + "_n"], bd=0, highlightthickness=0,
                       cursor="hand2", bg=hx(BG))
        lbl.bind("<Enter>", lambda e: lbl.configure(image=self.imgs[key + "_h"]))
        lbl.bind("<Leave>", lambda e: lbl.configure(image=self.imgs[key + "_n"]))
        lbl.bind("<Button-1>", lambda e: cmd())
        if tip:
            ToolTip(lbl, tip)
        return lbl

    def text_btn(self, key, text, w, h, cmd, kind=None, master=None, tip=None,
                 dark=False, font_size=None, radius=None, bg=None):
        m = master or self.surface
        glass = self.design == "glass"

        def make(hover):
            accent = self.accent
            r = radius if radius is not None else (min(14, max(10, h // 3)) if glass else 8)
            if dark:
                fill = (58, 65, 80) if hover else INK
                fg = WHITE
                icon_col = WHITE
                shape = rr_layer(w, h, r, fill=rgba(fill),
                                 outline=(255, 255, 255, 70) if glass else rgba(INK), width=1)
            elif glass:
                if hover:
                    fill = mix(accent, (255, 255, 255), 0.82)
                    outline = rgba(accent, 175)
                    fg = mix(accent, INK, 0.30)
                    icon_col = accent
                else:
                    fill = (255, 255, 255)
                    outline = (132, 150, 185, 108)
                    fg = INK
                    icon_col = accent
                shape = rr_layer(w, h, r, fill=rgba(fill, 190), outline=outline, width=1)
                hl = rr_layer(max(2, w - 2), max(2, h - 2), max(1, r - 1),
                              outline=(255, 255, 255, 205), width=1)
                shape.alpha_composite(hl, (1, 1))
            else:
                fill = (232, 237, 243) if hover else WHITE
                shape = rr_layer(w, h, r, fill=rgba(fill),
                                 outline=rgba(accent if hover else BORDER), width=1)
                fg = INK
                icon_col = INK
            txt = str(text)
            fsize = font_size or (10 if h <= 40 else 11)
            icon_sz = 16
            icon_w = (icon_sz + 7) if kind else 0
            f = font_sb(fsize)
            while fsize > 7 and (f.getlength(txt) + icon_w) > (w - 24):
                fsize -= 1
                f = font_sb(fsize)
            tw = f.getlength(txt)
            total = icon_w + tw
            x0 = (w - total) / 2.0
            cy = h / 2.0
            if kind:
                ic = icon_img(kind, icon_col, icon_sz)
                shape.alpha_composite(ic, (int(round(x0)), int(round(cy - icon_sz / 2.0))))
            d = ImageDraw.Draw(shape)
            tx = w / 2.0 + (icon_w / 2.0 if kind else 0)
            d.text((tx, cy + 0.5), txt, font=f, fill=rgba(fg), anchor="mm")
            return shape

        self.photo(key + "_n", make(False))
        self.photo(key + "_h", make(True))
        lbl = tk.Label(m, image=self.imgs[key + "_n"], bd=0, highlightthickness=0,
                       cursor="hand2", bg=bg or hx(BG))
        lbl.bind("<Enter>", lambda e: lbl.configure(image=self.imgs[key + "_h"]))
        lbl.bind("<Leave>", lambda e: lbl.configure(image=self.imgs[key + "_n"]))
        lbl.bind("<Button-1>", lambda e: cmd())
        if tip:
            ToolTip(lbl, tip)
        return lbl

    def toggle_pil(self, on):
        """iOS-тумблер 56x32 (RGBA, напівпрозорий поза доріжкою)."""
        ss = 4
        LW, LH = 56, 32
        Wb, Hb = LW * ss, LH * ss
        big = Image.new("RGBA", (Wb, Hb), (0, 0, 0, 0))
        # доріжка
        mask = Image.new("L", (Wb, Hb), 0)
        ImageDraw.Draw(mask).rounded_rectangle((2 * ss, 2 * ss, 53 * ss, 29 * ss),
                                               radius=14 * ss, fill=255)
        track = Image.new("RGBA", (Wb, Hb), (0, 0, 0, 0))
        if on:
            top = mix(self.accent, (255, 255, 255), 0.14)
            bottom = mix(self.accent, INK, 0.05)
            grad = Image.new("RGBA", (Wb, Hb), (0, 0, 0, 0))
            gp = grad.load()
            for yy in range(Hb):
                c = mix(top, bottom, yy / max(1, Hb - 1))
                for xx in range(Wb):
                    gp[xx, yy] = rgba(c)
            track.paste(grad, (0, 0), mask)
        else:
            track.paste(Image.new("RGBA", (Wb, Hb), (106, 120, 145, 96)), (0, 0), mask)
        big.alpha_composite(track)
        d = ImageDraw.Draw(big)
        oc = (255, 255, 255, 108) if on else (255, 255, 255, 135)
        d.rounded_rectangle((2 * ss, 2 * ss, 53 * ss, 29 * ss), radius=14 * ss,
                            outline=oc, width=max(1, int(1.2 * ss)))
        cx = 40 if on else 16
        # тінь під повзунком
        sh = Image.new("RGBA", (Wb, Hb), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse(((cx - 12) * ss, 5 * ss, (cx + 12) * ss, 29 * ss),
                                   fill=(16, 28, 50, 82))
        sh = sh.filter(ImageFilter.GaussianBlur(1.8 * ss))
        big.alpha_composite(sh)
        d = ImageDraw.Draw(big)
        d.ellipse(((cx - 11.3) * ss, 4 * ss, (cx + 11.3) * ss, 27.6 * ss),
                  fill=(254, 255, 255, 255), outline=(70, 86, 112, 26), width=max(1, int(0.6 * ss)))
        return big.resize((LW, LH), Image.LANCZOS)

    def segmented_pil(self, active, bg=None, width=488, height=36):
        w, h = int(width), int(height)
        img = bg.copy() if bg is not None else Image.new("RGBA", (w, h), (0, 0, 0, 0))
        img = img.convert("RGBA")
        glass = self.design == "glass"
        if glass:
            _tint_round(img, (0, 0, w - 1, h - 1), 14, (255, 255, 255, 74),
                        outline=(255, 255, 255, 160), hairline=(125, 145, 185, 78))
        else:
            _panel_solid(img, (0, 0, w - 1, h - 1), 9, (255, 255, 255), outline=rgba(BORDER))
        items = [(self.t("usb"), "plug", "usb"),
                 (self.t("wifi"), "wifi", "wifi"),
                 (self.t("cast"), "monitor", "cast")]
        margin, gap = 2, 4
        seg_w = (w - 2 * margin - 2 * gap) / 3.0
        for i, (label, kind, val) in enumerate(items):
            x0 = margin + i * (seg_w + gap)
            x1 = x0 + seg_w - 1
            on = active == val
            if on:
                if glass:
                    _soft_shadow(img, (x0 + 2, 3, x1 + 2, h - 2), 11, blur=3,
                                 color=(30, 50, 95, 46), dy=1)
                    _grad_round(img, (x0, 2, x1, h - 3), 11,
                                mix(self.accent, (255, 255, 255), 0.11),
                                mix(self.accent, INK, 0.05),
                                outline=rgba(mix(self.accent, (255, 255, 255), 0.32), 145))
                else:
                    _grad_round(img, (x0, 2, x1, h - 3), 8, self.accent, self.accent,
                                outline=rgba(self.accent))
            else:
                if glass:
                    _tint_round(img, (x0 + 1, 3, x1 - 1, h - 4), 10, (255, 255, 255, 34))
                else:
                    _panel_solid(img, (x0 + 1, 3, x1 - 1, h - 4), 7, (247, 249, 251),
                                 outline=rgba((228, 232, 238)))
            col = WHITE if on else (INK if glass else MUTED)
            icon_col = WHITE if on else (self.accent if glass else MUTED)
            f = font_sb(9.5 if False else 9)
            textw = f.getlength(label)
            icon_sz = 15
            total = icon_sz + 6 + textw
            gx0 = (x0 + x1 + 1) / 2.0 - total / 2.0
            cy = (h - 1) / 2.0 + 0.5
            ic = icon_img(kind, icon_col, icon_sz)
            img.alpha_composite(ic, (int(round(gx0)), int(round(cy - icon_sz / 2.0))))
            d = ImageDraw.Draw(img)
            d.text((gx0 + icon_sz + 6, cy), label, font=f, fill=rgba(col), anchor="lm")
        return img

    def start_pil(self, running, w=1040, h=60, bg=None, radius=None):
        w, h = int(w), int(h)
        img = bg.copy() if bg is not None else Image.new("RGBA", (w, h), (0, 0, 0, 0))
        img = img.convert("RGBA")
        glass = self.design == "glass"
        r = radius if radius is not None else (16 if glass else 8)
        accent = self.accent
        if running:
            if glass:
                _grad_round(img, (0, 0, w - 1, h - 1), r, (255, 248, 248), (255, 241, 241),
                            outline=rgba(DANGER, 215), width=2)
                hl = rr_layer(w - 2, h - 2, r - 1, outline=(255, 255, 255, 200), width=1)
                img.alpha_composite(hl, (1, 1))
            else:
                _grad_round(img, (0, 0, w - 1, h - 1), r, (252, 242, 242), (250, 238, 238),
                            outline=rgba(DANGER), width=2)
            col = DANGER
            icon_kind = "stop"
        else:
            if glass:
                top = mix(accent, (255, 255, 255), 0.13)
                bottom = mix(accent, INK, 0.06)
                _soft_shadow(img, (3, 4, w - 4, h - 2), r, blur=5,
                             color=accent + (72,), dy=2)
                _grad_round(img, (0, 0, w - 1, h - 1), r, top, bottom,
                            outline=rgba(mix(accent, (255, 255, 255), 0.34), 160), width=1)
                hl = rr_layer(w - 2, h - 2, r - 1, outline=(255, 255, 255, 88), width=1)
                img.alpha_composite(hl, (1, 1))
            else:
                _grad_round(img, (0, 0, w - 1, h - 1), r, accent, accent,
                            outline=rgba(mix(accent, INK, 0.15)), width=1)
            col = WHITE
            icon_kind = "play"
        text = self.t("stop") if running else self.t("start")
        fs = 18 if w >= 900 else 17
        f = font_sb(fs)
        icon_sz = 20
        gap = 10
        while fs > 11 and (f.getlength(text) + icon_sz + gap) > (w - 40):
            fs -= 1
            f = font_sb(fs)
        tw = f.getlength(text)
        total = icon_sz + gap + tw
        x0 = (w - total) / 2.0
        cy = h / 2.0
        ic = icon_img(icon_kind, col, icon_sz)
        img.alpha_composite(ic, (int(round(x0)), int(round(cy - icon_sz / 2.0))))
        d = ImageDraw.Draw(img)
        d.text((x0 + icon_sz + gap, cy + 0.5), text, font=f, fill=rgba(col), anchor="lm")
        return img.convert("RGB")

    def sync_start_buttons(self):
        """Синхронізує кнопки «ПОЧАТИ ПОКАЗ» на сторінках «Пристрої» і «Графіка»."""
        running = self.mirror_running()
        k1 = "start_r" if running else "start_n"
        k2 = "start2_r" if running else "start2_n"
        if hasattr(self, "start_lbl"):
            self.start_lbl.configure(image=self.imgs[k1])
        if hasattr(self, "start_lbl2"):
            self.start_lbl2.configure(image=self.imgs[k2])

    def blur_btn_pil(self, on, bg=None, w=240, h=40):
        w, h = int(w), int(h)
        img = bg.copy() if bg is not None else Image.new("RGBA", (w, h), (0, 0, 0, 0))
        img = img.convert("RGBA")
        glass = self.design == "glass"
        accent = self.accent
        col = accent if on else (INK if glass else INK)
        if glass:
            _soft_shadow(img, (2, 3, w - 3, h - 2), 13, blur=3,
                         color=(30, 50, 95, 34), dy=1)
            self.glass_fill(img, (1, 1, w - 2, h - 2), 13,
                            tint=0.55 if on else 0.42, blur=8,
                            outline=rgba(accent, 200) if on else (255, 255, 255, 238),
                            outer_hairline=rgba(accent, 90) if on else (125, 145, 185, 80),
                            base=bg)
            if on:
                _tint_round(img, (2, 2, w - 3, h - 3), 12, rgba(accent, 34))
        else:
            _panel_solid(img, (0, 0, w - 1, h - 1), 8,
                         mix(accent, (255, 255, 255), 0.86) if on else (255, 255, 255),
                         outline=rgba(accent if on else BORDER))
        ic = icon_img("blur", accent if on else (MUTED if not on else accent), 16)
        img.alpha_composite(ic, (16, (h - 16) // 2))
        text = self.t("blur_on") if on else self.t("blur_off")
        f = font_sb(10)
        d = ImageDraw.Draw(img)
        d.text((40, h / 2 + 0.5), text, font=f, fill=rgba(col), anchor="lm")
        return img.convert("RGB")

    # ---------- Бічне меню ----------
    def sidebar_item_pil(self, text, kind, active, badge=False, bg_crop=None, hover=False):
        w, h = 204, 34
        if bg_crop is not None:
            img = bg_crop.copy().convert("RGBA")
        else:
            img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        glass = self.design == "glass"
        accent = self.accent
        if glass:
            if active:
                _soft_shadow(img, (2, 2, w - 3, h - 2), 11, blur=3,
                             color=(30, 50, 95, 38), dy=1)
                _grad_round(img, (0, 0, w - 1, h - 1), 11,
                            mix(accent, (255, 255, 255), 0.79),
                            mix(accent, (255, 255, 255), 0.89),
                            outline=rgba(accent, 145))
                hl = rr_layer(w - 2, h - 2, 10, outline=(255, 255, 255, 185), width=1)
                img.alpha_composite(hl, (1, 1))
                _tint_round(img, (0, 8, 2, 25), 1, rgba(accent, 255))
                fg, icon_col = accent, accent
            elif hover:
                _tint_round(img, (0, 0, w - 1, h - 1), 11, (255, 255, 255, 138),
                            outline=(255, 255, 255, 205), hairline=(125, 145, 185, 55))
                fg, icon_col = INK, accent
            else:
                fg, icon_col = (74, 82, 94), (104, 116, 136)
        else:
            if active:
                _panel_solid(img, (0, 0, w - 1, h - 1), 8,
                             mix(accent, (255, 255, 255), 0.82), outline=rgba(accent, 150))
                _tint_round(img, (0, 6, 2, 27), 1, rgba(accent, 255))
                fg, icon_col = accent, accent
            elif hover:
                _panel_solid(img, (0, 0, w - 1, h - 1), 8, (237, 241, 247), outline=rgba(BORDER))
                fg, icon_col = INK, accent
            else:
                fg, icon_col = (74, 82, 94), (104, 116, 136)
        ic = icon_img(kind, icon_col, 15)
        img.alpha_composite(ic, (13, 10))
        f = font_sb(10) if active else font(10)
        max_w = 100 if badge else 156
        label = truncate_text(text, f, max_w)
        d = ImageDraw.Draw(img)
        d.text((37, 17.5), label, font=f, fill=rgba(fg), anchor="lm")
        if badge:
            bx0, bx1, by0, by1 = 148, 196, 8, 26
            _grad_round(img, (bx0, by0, bx1, by1), 9, (36, 188, 98), (18, 154, 78),
                        outline=rgba((22, 163, 74)))
            d = ImageDraw.Draw(img)
            d.text(((bx0 + bx1) / 2, (by0 + by1) / 2 + 0.5), self.t("beta"),
                   font=font_sb(8), fill=rgba(WHITE), anchor="mm")
        return img.convert("RGB")

    def build_sidebar(self):
        groups = [
            (self.t("group_main"), [
                ("home", "nav_home", "home", "devices", None, False),
                ("update", "nav_update", "update", "update", None, False),
            ]),
            (self.t("group_monitor"), [
                ("graphics", "nav_graphics", "sliders", "graphics", None, False),
                ("control", "nav_control", "control", "control", None, False),
                ("sound", "nav_sound", "sound", "sound", None, False),
            ]),
            (self.t("group_tune"), [
                ("connect", "nav_connect", "plug", "connect", None, False),
                ("lang", "nav_lang", "globe", "lang", None, False),
                ("theme", "nav_theme", "palette", "theme", None, False),
                ("blur", "nav_blur", "blur", None, self.toggle_blur, True),
            ]),
            (self.t("group_apps"), [
                ("help", "nav_help", "help", None, self.show_help, False),
                ("tray", "nav_tray", "tray", None, self.hide_to_tray, False),
            ]),
        ]
        # Малюємо скляну/матову панель сайдбару
        if self.design == "glass":
            base = self.root_bg_pil.crop((SIDE_X, SIDE_Y, SIDE_X + SIDE_W,
                                          SIDE_Y + SIDE_H)).convert("RGBA")
            panel_img = base.copy()
            _soft_shadow(panel_img, (5, 4, SIDE_W - 6, SIDE_H - 3), 20, blur=6,
                         color=(30, 48, 88, 38), dy=3)
            self.glass_fill(panel_img, (4, 2, SIDE_W - 5, SIDE_H - 4), 20,
                            tint=0.34, blur=14, outline=(255, 255, 255, 240),
                            outer_hairline=(112, 132, 172, 82), base=base)
        else:
            panel_img = Image.new("RGBA", (SIDE_W, SIDE_H), rgba(BG))
            _panel_solid(panel_img, (3, 2, SIDE_W - 5, SIDE_H - 4), 10,
                         (250, 251, 253), outline=rgba(BORDER))
        self._sidebar_panel = panel_img.convert("RGB")
        sb_bg = "#%02x%02x%02x" % self._sidebar_panel.getpixel((0, SIDE_H - 1))
        self.sidebar = tk.Frame(self.surface, bg=sb_bg, bd=0, highlightthickness=0)
        self.sidebar.place(x=SIDE_X, y=SIDE_Y, width=SIDE_W, height=SIDE_H)
        self.photo("sidebar_panel", self._sidebar_panel)
        panel_lbl = tk.Label(self.sidebar, image=self.imgs["sidebar_panel"], bd=0,
                             highlightthickness=0, bg=sb_bg)
        panel_lbl.place(x=0, y=0, width=SIDE_W, height=SIDE_H)
        pd = ImageDraw.Draw(panel_img)
        focus_map = {"home": "home", "graphics": "quality", "control": "control",
                     "sound": "sound", "connect": "connect", "lang": "lang",
                     "theme": "theme", "ios": "ios"}
        items_spec = []
        y = 10
        for gi, (group_title, items) in enumerate(groups):
            pd.text((14, y + 11), group_title, font=font_sb(9),
                    fill=rgba(self.accent if False else (98, 110, 132)), anchor="lm")
            y += 22
            for key, label_key, kind, page, action, badge in items:
                items_spec.append((key, self.t(label_key), kind, page, action, badge, y))
                y += 37
            if gi < len(groups) - 1:
                y += 8
        self._sidebar_panel = panel_img.convert("RGB")
        self.photo("sidebar_panel", self._sidebar_panel)
        panel_lbl.configure(image=self.imgs["sidebar_panel"])
        self.nav_items = []
        for idx, (key, label, kind, page, action, badge, iy) in enumerate(items_spec):
            bg_crop = self._sidebar_panel.crop((8, iy, 8 + 204, iy + 34)).convert("RGBA")
            imgkey = f"nav_{idx}"
            item = {"key": key, "page": page, "action": action, "label": label,
                    "kind": kind, "badge": badge, "imgkey": imgkey, "bg": bg_crop,
                    "y": iy, "hover": False}
            active = (action is None and key == self.active_nav_key) or (key == "blur" and self.blur_on)
            self.photo(imgkey, self.sidebar_item_pil(label, kind, active, badge, bg_crop))
            lbl = tk.Label(self.sidebar, image=self.imgs[imgkey], bd=0, highlightthickness=0,
                           cursor="hand2", bg=sb_bg)
            lbl.place(x=8, y=iy, width=204, height=34)
            if action is not None:
                def make_cmd(a=action):
                    def run():
                        a()
                    return run
                cmd = make_cmd()
            else:
                def make_nav(k=key, p=page, f=focus_map.get(key)):
                    return lambda: self.nav_go(k, p, f)
                cmd = make_nav()
            lbl.bind("<Button-1>", lambda e, c=cmd: c())
            lbl.bind("<Enter>", lambda e, it=item: self._sidebar_hover(it, True))
            lbl.bind("<Leave>", lambda e, it=item: self._sidebar_hover(it, False))
            item["widget"] = lbl
            item["paint_state"] = (active, False)
            self.nav_items.append(item)

    def _sidebar_hover(self, item, on):
        if item.get("hover") == on:
            return
        item["hover"] = on
        self._update_sidebar_item(item)

    def _update_sidebar_item(self, item):
        active = ((item["action"] is None and item["key"] == self.active_nav_key)
                  or (item["key"] == "blur" and self.blur_on))
        state = (active, item.get("hover", False))
        if state == item.get("paint_state"):
            return
        item["paint_state"] = state
        img = self.sidebar_item_pil(item["label"], item["kind"], active, item["badge"],
                                    item["bg"], hover=item.get("hover", False))
        self.photo(item["imgkey"], img)
        try:
            item["widget"].configure(image=self.imgs[item["imgkey"]])
        except Exception:  # noqa: BLE001
            pass

    def refresh_sidebar(self):
        if not hasattr(self, "nav_items"):
            return
        for item in self.nav_items:
            item["hover"] = False
            self._update_sidebar_item(item)

    def nav_go(self, key, page, focus=None):
        self.active_nav_key = key
        platform = "ios" if key == "ios" else "android"
        changed = platform != self.platform
        self.platform = platform
        if changed and hasattr(self, "plat_lbl"):
            bg = getattr(self, "_plat_bg_crop", None)
            if bg is None and getattr(self, "root_bg_pil", None) is not None:
                bg = self.root_bg_pil.crop((1144, 78, 1340, 112)).convert("RGBA")
            self.photo("plat", self.platform_pil(self.platform, bg))
            self.plat_lbl.configure(image=self.imgs["plat"])
        self.show_page(page)
        if focus:
            self.root.after(80, lambda: self.focus_widget(focus))

    def focus_widget(self, key):
        w = self.focus_refs.get(key)
        if w is not None:
            try:
                w.focus_set()
            except Exception:  # noqa: BLE001
                pass
        labels = {"control": "CONTROL", "sound": "SOUND", "connect": "WI-FI",
                  "lang": "LANGUAGE", "theme": "THEME", "quality": "QUALITY",
                  "home": "DEVICES", "ios": "IOS AIRPLAY"}
        self.set_status("FOCUS: " + labels.get(key, key.upper()), self.accent)

    def _ensure_page(self, name):
        if name in getattr(self, "_built_pages", set()):
            return
        if name not in getattr(self, "pages", {}):
            return
        self.draw_page_bg(name, self.pages[name])
        builder = getattr(self, "_page_builders", {}).get(name)
        if builder:
            builder()
        self._built_pages.add(name)

    def show_page(self, name):
        self.active_page = name
        self._ensure_page(name)
        if name in self.pages:
            self.pages[name].tkraise()
        self.refresh_sidebar()
        self.update_android_host()
        if name == "ios" and self.ios_stream_active and self.ios_last_frame is not None:
            self.ios_draw_frame(self.ios_last_frame, fresh=False)

    # ---------- Вкладки ----------
    def rebuild(self):
        old = getattr(self, "active_page", "devices")
        for var, trace in getattr(self, "_gfx_traces", []):
            var.trace_remove("write", trace)
        self._gfx_traces = []
        for attr in ("start_lbl", "start_lbl2", "blur_btn", "res_lbl", "fps_lbl",
                     "quality_lbl", "ios_status_lbl", "ios_start_lbl", "ios_screen", "ios_fps_lbl",
                     "latest_lbl", "update_log"):
            if hasattr(self, attr):
                delattr(self, attr)
        if hasattr(self, "content"):
            try:
                self.content.destroy()
            except Exception:  # noqa: BLE001
                pass
        if hasattr(self, "sidebar"):
            try:
                self.sidebar.destroy()
            except Exception:  # noqa: BLE001
                pass
        self.segs = []
        self.ip_entries = []
        self.blur_toggles = []
        self.blur_labels = []
        self.toggles = {}
        self.logs = []
        self.focus_refs = {}
        self._page_bg_labels = {}
        self._page_pil = {}
        self._connection_backgrounds = {}
        self._follow_bg = []
        self.cast_widgets = []
        self.conn_widgets = []
        self.cast_widgets_dev = []
        self.conn_widgets_dev = []
        self._dev_combo_labels = []
        self.content = tk.Frame(self.surface, bd=0, highlightthickness=0, bg=hx(BG))
        self.content.place(x=TAB_X, y=TAB_Y, width=TAB_W+self.surface_width-W, height=TAB_H+self.surface_height-H)
        self.pages = {}
        self._built_pages = set()
        self._page_builders = {
            "devices": self.build_devices_page,
            "graphics": self.build_graphics_page,
            "control": self.build_control_page,
            "sound": self.build_sound_page,
            "connect": self.build_connect_page,
            "lang": self.build_lang_page,
            "theme": self.build_theme_page,
            "update": self.build_update_page,
            "ios": self.build_ios_page,
        }
        for name in ("devices", "graphics", "control", "sound", "connect",
                     "lang", "theme", "update", "ios"):
            f = tk.Frame(self.content, bd=0, highlightthickness=0, bg=hx(BG))
            f.place(x=0, y=0, width=TAB_W+self.surface_width-W, height=TAB_H+self.surface_height-H)
            self.pages[name] = f
        self.active_page = old if old in self.pages else "devices"
        self._ensure_page(self.active_page)
        # Device selection is shared by the connection and graphics pages.
        self._ensure_page("devices")
        self.build_sidebar()
        self.show_page(self.active_page)
        self.build_statusbar()

    def page_canvas_bg(self, name, master):
        if self.design == "glass":
            base = self.root_bg_pil.crop((TAB_X, TAB_Y, TAB_X + TAB_W, TAB_Y + TAB_H)).convert("RGB")
        else:
            base = Image.new("RGB", (TAB_W, TAB_H), BG)
            db = ImageDraw.Draw(base)
            for x in range(0, TAB_W, 40):
                db.line((x, 0, x, TAB_H), fill=GRID, width=1)
            for y in range(0, TAB_H, 40):
                db.line((0, y, TAB_W, y), fill=GRID, width=1)
        base_rgba = base.convert("RGBA")
        img = base_rgba.copy()
        glass = self.design == "glass"
        accent = self.accent
        body_col = (80, 92, 110)

        def wtxt(x, y, text, fnt, fill, max_w, spacing=6):
            dd = ImageDraw.Draw(img)
            dd.multiline_text((x, y), wrap_px(text, fnt, max_w), font=fnt,
                              fill=rgba(fill), spacing=spacing)

        if name == "devices":
            self._card(img, base_rgba, (4, 4, 522, 542))
            self._card(img, base_rgba, (536, 4, 1076, 542))
            self._page_header(img, 20, 18, "phone", self.t("devices"), 506)
            self._page_header(img, 552, 18, "plug", self.t("connection"), 1060)
            m = self.mode.get()
            if m == "wifi":
                d = ImageDraw.Draw(img)
                d.text((552, 151), self.t("address"), font=font_sb(10),
                       fill=rgba(MUTED), anchor="lm")
            else:
                self._inset_panel(img, (552, 114, 1060, 246), 14, 64)
                key = "cast_hint" if m == "cast" else "usb_hint"
                ic = icon_img("monitor" if m == "cast" else "plug", accent, 20)
                img.alpha_composite(ic, (570, 130))
                wtxt(602, 130, self.t(key), font(10), body_col, 434, spacing=7)

        elif name == "graphics":
            self._card(img, base_rgba, (4, 4, 1076, 262))
            self._card(img, base_rgba, (4, 274, 1076, 542))
            self._page_header(img, 20, 18, "sliders", self.t("quality"), 1060)
            self._page_header(img, 20, 292, "play", self.t("start_card"), 1060)
            for tx, kind, label in [(20, "monitor", self.t("resolution")),
                                    (372, "gauge", self.t("frame_rate")),
                                    (724, "bar", self.t("bitrate"))]:
                self._inset_panel(img, (tx, 70, tx + 335, 246), 16, 68)
                ic = icon_img(kind, accent, 16)
                img.alpha_composite(ic, (tx + 18, 88))
                d = ImageDraw.Draw(img)
                d.text((tx + 40, 96.5), label, font=font_sb(10), fill=rgba(MUTED), anchor="lm")
            d = ImageDraw.Draw(img)
            d.text((284, 460.5), self.t("blur_tip"), font=font(10),
                   fill=rgba(MUTED), anchor="lm")

        elif name == "control":
            self._card(img, base_rgba, (4, 4, 1076, 542))
            self._page_header(img, 20, 18, "control", self.t("control"), 1060)
            for tx, kind, label, tip in [(20, "control", self.t("control"), "ctrl_tip"),
                                         (372, "ontop", self.t("on_top"), "top_tip"),
                                         (724, "touch", self.t("touches"), "touch_tip")]:
                y0 = 72
                self._inset_panel(img, (tx, y0, tx + 335, y0 + 196), 16, 62)
                self._icon_chip(img, tx + 18, y0 + 20, kind, 36, 18)
                d = ImageDraw.Draw(img)
                d.text((tx + 66, y0 + 38.5), label, font=font_sb(12),
                       fill=rgba(INK), anchor="lm")
                if glass:
                    _tint_round(img, (tx + 18, y0 + 74, tx + 317, y0 + 74), 0,
                                (110, 132, 170, 42))
                else:
                    _tint_round(img, (tx + 18, y0 + 74, tx + 317, y0 + 74), 0,
                                rgba((224, 228, 234)))
                wtxt(tx + 18, y0 + 90, self.t(tip), font(10), body_col, 298, spacing=6)
            self._inset_panel(img, (20, 296, 1060, 518), 16, 58)
            self._icon_chip(img, 40, 372, "help", 36, 18)
            wtxt(92, 376, self.t("help_control_note"), font(10), body_col, 930, spacing=7)

        elif name == "sound":
            self._card(img, base_rgba, (4, 4, 1076, 542))
            self._page_header(img, 20, 18, "sound", self.t("sound"), 1060)
            self._inset_panel(img, (20, 72, 1060, 256), 16, 64)
            self._icon_chip(img, 40, 94, "sound", 36, 18)
            d = ImageDraw.Draw(img)
            d.text((90, 112.5), self.t("sound"), font=font_sb(12), fill=rgba(INK), anchor="lm")
            wtxt(40, 156, self.t("sound_tip"), font(10), body_col, 980, spacing=6)
            self._inset_panel(img, (20, 272, 1060, 456), 16, 52)
            self._icon_chip(img, 40, 294, "phone", 36, 18)
            d = ImageDraw.Draw(img)
            d.text((90, 312.5), self.t("ios_audio"), font=font_sb(12),
                   fill=rgba(INK), anchor="lm")
            wtxt(40, 354, self.t("ios_audio_tip"), font(10), body_col, 980, spacing=6)

        elif name == "connect":
            self._card(img, base_rgba, (4, 4, 522, 542))
            self._card(img, base_rgba, (536, 4, 1076, 542))
            self._page_header(img, 20, 18, "plug", self.t("connection"), 506)
            self._page_header(img, 552, 18, "check", "ADB LOG", 1060)
            m = self.mode.get()
            if m == "wifi":
                d = ImageDraw.Draw(img)
                d.text((20, 151), self.t("address"), font=font_sb(10),
                       fill=rgba(MUTED), anchor="lm")
                wtxt(20, 330, self.t("find_wifi_tip"), font(9), MUTED, 462, spacing=5)
            elif m == "cast":
                d = ImageDraw.Draw(img)
                d.text((24, 176), self.t("cast_title"), font=font_sb(11),
                       fill=rgba(INK), anchor="lm")
                wtxt(24, 196, self.t("cast_steps"), font(10), body_col, 454, spacing=6)
                wtxt(24, 326, self.t("cast_note"), font(9), MUTED, 462, spacing=5)
            else:
                self._inset_panel(img, (20, 114, 506, 286), 16, 60)
                ic = icon_img("plug", accent, 20)
                img.alpha_composite(ic, (40, 132))
                wtxt(70, 132, self.t("usb_hint"), font(10), body_col, 412, spacing=6)

        elif name == "lang":
            self._card(img, base_rgba, (4, 4, 1076, 542))
            self._page_header(img, 20, 18, "globe", self.t("settings_lang"), 1060)
            self._inset_panel(img, (24, 78, 524, 350), 16, 62)
            d = ImageDraw.Draw(img)
            d.text((44, 104), self.t("language"), font=font_sb(12),
                   fill=rgba(INK), anchor="lm")
            wtxt(44, 202, self.t("lang_note"), font(10), body_col, 448, spacing=6)
            self._inset_panel(img, (540, 78, 1056, 350), 16, 50)
            row_x0, row_x1 = 560, 1036
            start_y = 78 + (272 - 163) // 2
            for i, (code, lang_name) in enumerate(LANGS.items()):
                ry0 = start_y + i * 58
                ry1 = ry0 + 47
                on = code == self.lang
                if on:
                    if glass:
                        _grad_round(img, (row_x0, ry0, row_x1, ry1), 13,
                                    mix(accent, (255, 255, 255), 0.80),
                                    mix(accent, (255, 255, 255), 0.90),
                                    outline=rgba(accent, 160))
                    else:
                        _panel_solid(img, (row_x0, ry0, row_x1, ry1), 9,
                                     mix(accent, (255, 255, 255), 0.86), outline=rgba(accent))
                else:
                    if glass:
                        _tint_round(img, (row_x0, ry0, row_x1, ry1), 13,
                                    (255, 255, 255, 68), outline=(255, 255, 255, 150),
                                    hairline=(125, 145, 185, 52))
                    else:
                        _panel_solid(img, (row_x0, ry0, row_x1, ry1), 9,
                                     (255, 255, 255), outline=rgba(BORDER))
                ic = icon_img("globe", accent if on else MUTED, 18)
                img.alpha_composite(ic, (row_x0 + 16, ry0 + 15))
                d = ImageDraw.Draw(img)
                d.text((row_x0 + 46, ry0 + 24.5), lang_name,
                       font=font_sb(11) if on else font(11),
                       fill=rgba(accent if on else INK), anchor="lm")
                if on:
                    ck = icon_img("check", accent, 18)
                    img.alpha_composite(ck, (row_x1 - 34, ry0 + 15))

        elif name == "theme":
            self._card(img, base_rgba, (4, 4, 1076, 542))
            self._page_header(img, 20, 18, "palette", self.t("settings_theme"), 1060)
            self._inset_panel(img, (24, 78, 524, 512), 16, 62)
            d = ImageDraw.Draw(img)
            d.text((44, 104), self.t("theme"), font=font_sb(12), fill=rgba(INK), anchor="lm")
            d.text((44, 206), self.t("design"), font=font_sb(12), fill=rgba(INK), anchor="lm")
            if glass:
                _tint_round(img, (44, 298, 504, 298), 0, (110, 132, 170, 42))
            else:
                _tint_round(img, (44, 298, 504, 298), 0, rgba((224, 228, 234)))
            wtxt(44, 390, self.t("design_tip"), font(10), body_col, 448, spacing=6)
            # Права панель — живий прев’ю акценту й дизайну
            self._inset_panel(img, (540, 78, 1056, 512), 16, 48)
            hero_top = mix(accent, (255, 255, 255), 0.72)
            hero_bot = mix(accent, (255, 255, 255), 0.88)
            if glass:
                _grad_round(img, (560, 98, 1036, 248), 16, hero_top, hero_bot,
                            outline=(255, 255, 255, 200))
            else:
                _panel_solid(img, (560, 98, 1036, 248), 12, hero_bot, outline=rgba(BORDER))
            hero_ink = mix(accent, INK, 0.58)
            d = ImageDraw.Draw(img)
            d.text((584, 128), APP_NAME, font=font_sb(22), fill=rgba(hero_ink), anchor="lm")
            d.text((584, 160), DESIGNS[self.design][self.lang], font=font(11),
                   fill=rgba((70, 82, 104)), anchor="lm")
            # Міні-макет скла / матової картки
            if glass:
                _tint_round(img, (800, 116, 1016, 230), 14, (255, 255, 255, 112),
                            outline=(255, 255, 255, 205), hairline=(125, 145, 185, 62))
            else:
                _panel_solid(img, (800, 116, 1016, 230), 10, (255, 255, 255), outline=rgba(BORDER))
            d = ImageDraw.Draw(img)
            f8 = font_sb(8)
            d.text((814, 142), self.t("control"), font=f8, fill=rgba(hero_ink), anchor="lm")
            # міні-тумблер
            if glass:
                _grad_round(img, (944, 130, 1000, 154), 12,
                            mix(accent, (255, 255, 255), 0.15), accent,
                            outline=rgba(mix(accent, (255, 255, 255), 0.35), 150))
            else:
                _grad_round(img, (944, 130, 1000, 154), 8, accent, accent,
                            outline=rgba(accent))
            d = ImageDraw.Draw(img)
            d.ellipse((974, 133, 993, 152), fill=rgba(WHITE))
            d.text((814, 190), self.t("blur"), font=f8, fill=rgba(hero_ink), anchor="lm")
            if glass:
                _tint_round(img, (930, 176, 1000, 204), 10, (255, 255, 255, 148),
                            outline=rgba(accent, 125), hairline=(255, 255, 255, 200))
            else:
                _panel_solid(img, (930, 176, 1000, 204), 8, (255, 255, 255), outline=rgba(BORDER))
            d = ImageDraw.Draw(img)
            d.text((965, 190.5), self.t("blur"), font=font_sb(8), fill=rgba(accent), anchor="mm")
            d.text((584, 282), self.t("settings_theme"), font=font_sb(9),
                   fill=rgba(MUTED), anchor="lm")
            centers = [606, 698, 790, 882, 974]
            cy = 342
            for i, (code, (col, names)) in enumerate(THEMES.items()):
                cx = centers[i]
                on = code == self.theme
                if on:
                    _grad_round(img, (cx - 28, cy - 28, cx + 28, cy + 28), 28,
                                (255, 255, 255), (255, 255, 255),
                                outline=rgba(col), width=2)
                else:
                    _grad_round(img, (cx - 27, cy - 27, cx + 27, cy + 27), 27,
                                (255, 255, 255), (255, 255, 255),
                                outline=(255, 255, 255, 215), width=2)
                _grad_round(img, (cx - 21, cy - 21, cx + 21, cy + 21), 21,
                            mix(col, (255, 255, 255), 0.14),
                            mix(col, INK, 0.06),
                            outline=rgba(mix(col, INK, 0.18)))
                if on:
                    ck = icon_img("check", WHITE, 18)
                    img.alpha_composite(ck, (cx - 9, cy - 9))
                d = ImageDraw.Draw(img)
                d.text((cx, cy + 47), names[self.lang], font=font_sb(9) if on else font(9),
                       fill=rgba(mix(col, INK, 0.25) if on else MUTED), anchor="mm")
            if glass:
                _tint_round(img, (560, 420, 1036, 474), 14, (255, 255, 255, 74),
                            outline=(255, 255, 255, 160), hairline=(125, 145, 185, 55))
            else:
                _panel_solid(img, (560, 420, 1036, 474), 10, (255, 255, 255), outline=rgba(BORDER))
            ic = icon_img("palette", accent, 18)
            img.alpha_composite(ic, (578, 438))
            d = ImageDraw.Draw(img)
            d.text((606, 447.5), f"{self.t('design')}: {DESIGNS[self.design][self.lang]}",
                   font=font_sb(10), fill=rgba(INK), anchor="lm")
            ck = icon_img("check", accent, 18)
            img.alpha_composite(ck, (998, 438))

        elif name == "update":
            self._card(img, base_rgba, (4, 4, 1076, 542))
            self._page_header(img, 20, 18, "update", self.t("update_card"), 1060)
            d = ImageDraw.Draw(img)
            d.text((24, 80), f"{APP_NAME} {APP_VERSION}", font=font_sb(22),
                   fill=rgba(INK), anchor="la")
            d.text((24, 118), self.t("sub"), font=font(10), fill=rgba(MUTED), anchor="la")

        elif name == "ios":
            self._card(img, base_rgba, (4, 4, 522, 542))
            self._card(img, base_rgba, (536, 4, 1076, 542))
            self._page_header(img, 20, 18, "phone", self.t("ios_title"), 506)
            self._page_header(img, 552, 18, "play", self.t("ios_screen"), 1060)
            self._inset_panel(img, (20, 70, 506, 128), 14, 66)
            self._inset_panel(img, (20, 198, 506, 244), 14, 44)
            if glass:
                _tint_round(img, (24, 326, 502, 326), 0, (110, 132, 170, 42))
            else:
                _tint_round(img, (24, 326, 502, 326), 0, rgba((224, 228, 234)))
            wtxt(26, 338, self.t("ios_steps"), font(10), body_col, 460, spacing=5)
            if IOS_IMPORT_ERR:
                wtxt(26, 486, self.t("ios_import_err"), font(9), DANGER, 456, spacing=5)
            _soft_shadow(img, (552, 80, 1057, 526), 26, blur=8,
                         color=(10, 18, 35, 86), dy=4)
            _grad_round(img, (552, 76, 1057, 527), 26, (20, 24, 34), (8, 10, 15),
                        outline=rgba((255, 255, 255), 60))

        else:
            self._card(img, base_rgba, (4, 4, 1076, 542))
            self._page_header(img, 20, 18, "update", self.t("update_card"), 1060)

        pil = img.convert("RGB")
        self._show_page_background(name, master, pil)

    def _show_page_background(self, name, master, pil):
        self._page_pil[name] = pil
        key = "pagebg_" + name
        self.imgs[key] = ImageTk.PhotoImage(pil)
        labels = getattr(self, "_page_bg_labels", None)
        if labels is None:
            labels = self._page_bg_labels = {}
        old = labels.get(name)
        if old is not None:
            try:
                old.destroy()
            except Exception:  # noqa: BLE001
                pass
        lbl = tk.Label(master, image=self.imgs[key], bd=0, highlightthickness=0, bg=hx(BG))
        lbl.place(x=0, y=0, width=TAB_W, height=TAB_H)
        lbl.lower()
        labels[name] = lbl
        self.refresh_page_background(name)

    def draw_page_bg(self, name, master):
        if name in ("devices", "connect"):
            key = (name, self.mode.get())
            cached = self._connection_backgrounds.get(key)
            if cached is not None:
                if self._page_pil.get(name) is not cached:
                    self._show_page_background(name, master, cached)
                return
            self.page_canvas_bg(name, master)
            self._connection_backgrounds[key] = self._page_pil[name]
            return
        self.page_canvas_bg(name, master)

    def build_devices_page(self):
        p = self.pages["devices"]
        page = "devices"

        # --- Ліва картка: список пристроїв ---
        self.tree = GlassTree(p, self, self.page_crop(page, 16, 62, 494, 250), 16, 62, 494, 250)
        self.tree.bind("<<TreeviewSelect>>", self.on_select_device)
        self.focus_refs["home"] = self.tree

        self.dev_hint = tk.Label(p, text=self.t("empty"), fg=hx(MUTED),
                                 bg=self.page_bg_hex(page, 32, 338),
                                 font=("Segoe UI", 9), wraplength=450,
                                 justify="center", anchor="center")
        self.dev_hint.place(x=20, y=320, width=486, height=36)

        self.dev_combo = GlassSelect(p, self, self.page_crop(page, 252, 14, 254, 32),
                                     252, 14, 254, 32, values=(), value="",
                                     placeholder="—", radius=10, font_size=9)
        self.dev_combo.bind("<<ComboboxSelected>>", self.on_dev_combo)
        ToolTip(self.dev_combo, self.t("dev_combo_tip"))
        self.focus_refs["devcombo"] = self.dev_combo

        # --- Права картка: підключення ---
        seg_bg = self.page_crop(page, 552, 66, 508, 36)
        self.photo("seg", self.segmented_pil(self.mode.get(), bg=seg_bg, width=508, height=36))
        self.seg = tk.Label(p, image=self.imgs["seg"], bd=0, highlightthickness=0,
                            cursor="hand2", bg=self.page_bg_hex(page, 552 + 254, 66 + 18))
        self.seg.place(x=552, y=66)
        self.seg.bind("<Button-1>", self.toggle_mode)
        ToolTip(self.seg, self.t("seg_tip"))
        self.segs.append(self.seg)

        self.ip_entry = GlassEntry(p, self, self.page_bg_hex(page, 806, 183),
                                   552, 164, 508, 38, textvariable=self.ip_var,
                                   radius=12, font_size=10)
        self.ip_entry.configure(state="normal" if self.mode.get() == "wifi" else "disabled")
        ToolTip(self.ip_entry, self.t("ip_tip"))
        self.ip_entries.append(self.ip_entry)
        self._follow(self.ip_entry, page, 552, 164, 508, 38)

        dev_go = self._page_btn(p, page, "connect", self.t("connect"), 552, 214, 246, 38,
                                self.wifi_connect, "plug", self.t("connect_tip"), follow=True)
        dev_no = self._page_btn(p, page, "disconnect", self.t("disconnect"), 814, 214, 246, 38,
                                self.wifi_disconnect, "quit", self.t("disconnect_tip"), follow=True)
        self.conn_widgets_dev = [
            (self.ip_entry, dict(x=552, y=164, width=508, height=38)),
            (dev_go, dict(x=552, y=214)),
            (dev_no, dict(x=814, y=214)),
        ]

        dev_cast1 = self._page_btn(p, page, "dev_cast_set", self.t("cast_settings"),
                                   552, 258, 246, 38, self.cast_open_settings, "monitor",
                                   self.t("cast_settings_tip"), follow=True)
        dev_cast2 = self._page_btn(p, page, "dev_cast_rcv", self.t("cast_receiver"),
                                   814, 258, 246, 38, self.cast_start_receiver, "play",
                                   self.t("cast_receiver_tip"), follow=True)
        self.cast_widgets_dev = [
            (dev_cast1, dict(x=552, y=258)),
            (dev_cast2, dict(x=814, y=258)),
        ]
        self.update_conn_mode()

        self._page_btn(p, page, "adb2", "ADB", 552, 316, 160, 34,
                       self.check_binaries_verbose, "check", self.t("adb_tip"))
        self._page_btn(p, page, "tray2", "TRAY", 726, 316, 160, 34,
                       self.hide_to_tray, "tray", self.t("tray_tip"))
        self._page_btn(p, page, "clear", "CLEAR", 900, 316, 160, 34,
                       self.clear_log, "clear", self.t("clear_tip"), font_size=9)
        self.make_log(p, 552, 362, 508, 168)

        start_bg = self.page_crop(page, 20, 424, 488, 60)
        self.photo("start2_n", self.start_pil(False, 488, 60, bg=start_bg, radius=16))
        self.photo("start2_r", self.start_pil(True, 488, 60, bg=start_bg, radius=16))
        self.start_lbl2 = tk.Label(p, image=self.imgs["start2_r" if self.mirror_running() else "start2_n"],
                                   bd=0, highlightthickness=0, cursor="hand2",
                                   bg=self.page_bg_hex(page, 20 + 244, 424 + 30))
        self.start_lbl2.place(x=20, y=424)
        self.start_lbl2.bind("<Button-1>", lambda e: self.toggle_mirror())
        ToolTip(self.start_lbl2, self.t("start_tip"))

    def build_graphics_page(self):
        p = self.pages["graphics"]
        page = "graphics"

        self.res_lbl = self.stat_label(self.res_var.get(), p, 20)
        self.fps_lbl = self.stat_label(self.fps_var.get(), p, 372)
        self.quality_lbl = self.stat_label(self.quality_var.get(), p, 724)

        self.res_combo = GlassSelect(p, self, self.page_crop(page, 36, 188, 304, 34),
                                     36, 188, 304, 34,
                                     values=["NATIVE", "720p", "1080p", "1440p"],
                                     textvariable=self.res_var, radius=11, font_size=10)
        ToolTip(self.res_combo, self.t("res_tip"))
        self.focus_refs["quality"] = self.res_combo
        self.fps_combo = GlassSelect(p, self, self.page_crop(page, 388, 188, 304, 34),
                                     388, 188, 304, 34,
                                     values=["30", "60", "90", "120"],
                                     textvariable=self.fps_var, radius=11, font_size=10)
        ToolTip(self.fps_combo, self.t("fps_tip"))
        self.q_combo = GlassSelect(p, self, self.page_crop(page, 740, 188, 304, 34),
                                   740, 188, 304, 34,
                                   values=["LOW", "MEDIUM", "HIGH", "MAX"],
                                   textvariable=self.quality_var, radius=11, font_size=10)
        ToolTip(self.q_combo, self.t("q_tip"))
        for _tr in getattr(self, "_gfx_traces", []):
            try:
                _tr[0].trace_remove("write", _tr[1])
            except Exception:  # noqa: BLE001
                pass
        self._gfx_traces = []
        for var in (self.res_var, self.fps_var, self.quality_var):
            self._gfx_traces.append((var, var.trace_add("write", lambda *a: self.update_stats())))

        start_bg = self.page_crop(page, 20, 342, 1040, 60)
        self.photo("start_n", self.start_pil(False, 1040, 60, bg=start_bg, radius=16))
        self.photo("start_r", self.start_pil(True, 1040, 60, bg=start_bg, radius=16))
        self.start_lbl = tk.Label(p, image=self.imgs["start_r" if self.mirror_running() else "start_n"], bd=0, highlightthickness=0,
                                  cursor="hand2", bg=self.page_bg_hex(page, 20 + 520, 342 + 30))
        self.start_lbl.place(x=20, y=342)
        self.start_lbl.bind("<Button-1>", lambda e: self.toggle_mirror())
        ToolTip(self.start_lbl, self.t("start_tip"))

        blur_bg = self.page_crop(page, 20, 440, 240, 40)
        self.photo("blur_btn_n", self.blur_btn_pil(False, bg=blur_bg, w=240, h=40))
        self.photo("blur_btn_r", self.blur_btn_pil(True, bg=blur_bg, w=240, h=40))
        self.blur_btn = tk.Label(p, image=self.imgs["blur_btn_n" if not self.blur_on else "blur_btn_r"],
                                 bd=0, highlightthickness=0, cursor="hand2",
                                 bg=self.page_bg_hex(page, 20 + 120, 440 + 20))
        self.blur_btn.place(x=20, y=440)
        self.blur_btn.bind("<Button-1>", lambda e: self.toggle_blur())
        ToolTip(self.blur_btn, self.t("blur_tip"))

    def stat_label(self, text, master, tx):
        lbl = tk.Label(master, text=text, fg=hx(INK),
                       bg=self.page_bg_hex("graphics", tx + 180, 136),
                       font=("Segoe UI Semibold", 21), anchor="w")
        lbl.place(x=tx + 18, y=118, width=298, height=36)
        return lbl

    def build_control_page(self):
        p = self.pages["control"]
        page = "control"
        specs = [("ctrl", self.ctrl_var, "control", "ctrl_tip", 20),
                 ("top", self.top_var, "ontop", "top_tip", 372),
                 ("touch", self.touch_var, "touch", "touch_tip", 724)]
        for key, var, _kind, tipkey, tx in specs:
            imgkey = "tog2_" + key
            self.photo(imgkey, self.toggle_pil(var.get()))
            x, y = tx + 263, 96
            lbl = tk.Label(p, image=self.imgs[imgkey], bd=0, highlightthickness=0,
                           cursor="hand2", bg=self.page_bg_hex(page, x + 28, y + 16))
            lbl.place(x=x, y=y)
            lbl.bind("<Button-1>", lambda e, v=var, k=key: self.flip_toggle(v, k))
            ToolTip(lbl, self.t(tipkey))
            self.toggles[key] = lbl
            self.focus_refs[key] = lbl
        self.focus_refs["control"] = self.toggles["ctrl"]

    def build_sound_page(self):
        p = self.pages["sound"]
        page = "sound"
        imgkey = "tog2_sound"
        self.photo(imgkey, self.toggle_pil(self.sound_var.get()))
        x, y = 988, 94
        lbl = tk.Label(p, image=self.imgs[imgkey], bd=0, highlightthickness=0,
                       cursor="hand2", bg=self.page_bg_hex(page, x + 28, y + 16))
        lbl.place(x=x, y=y)
        lbl.bind("<Button-1>", lambda e: self.flip_toggle(self.sound_var, "sound"))
        ToolTip(lbl, self.t("sound_tip"))
        self.toggles["sound"] = lbl
        self.focus_refs["sound"] = lbl

    def build_connect_page(self):
        p = self.pages["connect"]
        page = "connect"

        seg_bg = self.page_crop(page, 20, 64, 486, 36)
        self.photo("seg_conn", self.segmented_pil(self.mode.get(), bg=seg_bg, width=486, height=36))
        seg = tk.Label(p, image=self.imgs["seg_conn"], bd=0, highlightthickness=0,
                       cursor="hand2", bg=self.page_bg_hex(page, 20 + 243, 64 + 18))
        seg.place(x=20, y=64)
        seg.bind("<Button-1>", self.toggle_mode)
        ToolTip(seg, self.t("seg_tip"))
        self.segs.append(seg)

        ip3 = GlassEntry(p, self, self.page_bg_hex(page, 263, 183),
                         20, 164, 486, 38, textvariable=self.ip_var,
                         radius=12, font_size=10)
        ToolTip(ip3, self.t("ip_tip"))
        self.ip_entries.append(ip3)
        self.focus_refs["connect"] = ip3
        self._follow(ip3, page, 20, 164, 486, 38)

        conn_go = self._page_btn(p, page, "conn_go", self.t("connect"), 20, 214, 235, 38,
                                 self.wifi_connect, "plug", self.t("connect_tip"), follow=True)
        conn_no = self._page_btn(p, page, "conn_no", self.t("disconnect"), 271, 214, 235, 38,
                                 self.wifi_disconnect, "quit", self.t("disconnect_tip"), follow=True)
        conn_auto = self._page_btn(p, page, "conn_auto", self.t("find_wifi"), 20, 262, 486, 38,
                                   self.wifi_auto, "wifi", self.t("find_wifi_tip"), follow=True)

        self.conn_widgets = [
            (ip3, dict(x=20, y=164, width=486, height=38)),
            (conn_go, dict(x=20, y=214)),
            (conn_no, dict(x=271, y=214)),
            (conn_auto, dict(x=20, y=262)),
        ]

        cast_set = self._page_btn(p, page, "cast_set", self.t("cast_settings"),
                                  20, 114, 235, 42, self.cast_open_settings, "monitor",
                                  self.t("cast_settings_tip"), follow=True)
        cast_rcv = self._page_btn(p, page, "cast_rcv", self.t("cast_receiver"),
                                  271, 114, 235, 42, self.cast_start_receiver, "play",
                                  self.t("cast_receiver_tip"), follow=True)
        self.cast_widgets = [
            (cast_set, dict(x=20, y=114)),
            (cast_rcv, dict(x=271, y=114)),
        ]
        self.update_conn_mode()

        self._page_btn(p, page, "conn_adb", "ADB", 20, 452, 235, 38,
                       self.check_binaries_verbose, "check", self.t("adb_tip"))
        self._page_btn(p, page, "conn_tray", "TRAY", 271, 452, 235, 38,
                       self.hide_to_tray, "tray", self.t("tray_tip"))

        self.make_log(p, 552, 68, 508, 462)
        self._page_btn(p, page, "conn_clear", "CLEAR", 964, 15, 94, 30,
                       self.clear_log, "clear", self.t("clear_tip"), font_size=9)

    # ---------- Транслювати (Miracast) ----------
    def cast_open_settings(self):
        """Відкриваємо параметри Windows «Проєктування на цей ПК»."""
        opened = False
        last_err = None
        for uri in ("ms-settings:project", "ms-settings:connect"):
            try:
                os.startfile(uri)
                opened = True
                break
            except Exception as e:  # noqa: BLE001
                last_err = e
        if opened:
            self.log_line("[cast] opened: Settings → System → Projecting to this PC")
            self.set_status("CAST: SETTINGS", self.accent)
        elif last_err is not None:
            self.log_line("[cast] " + str(last_err))

    CAST_AUMID = "Microsoft.PPIProjection_cw5n1h2txyewy!App"

    def cast_start_receiver(self):
        """Start built-in Miracast receiver, or offer to install it if missing."""
        if self.cast_busy:
            return
        self.cast_busy = True
        self.set_status("CHECKING CAST...", self.accent)
        def work():
            self.log_queue.put(("cast_result", self.cast_receiver_aumid()))
        threading.Thread(target=work, daemon=True).start()

    def finish_cast_receiver(self, aumid):
        self.cast_busy = False
        if aumid:
            try:
                os.startfile("shell:AppsFolder\\" + aumid)
                self.log_line("[cast] receiver started - on the phone open Settings -> Cast and pick this PC")
                self.set_status("CAST: RECEIVER ON", (22, 163, 74))
                return
            except Exception as e:  # noqa: BLE001
                self.log_line("[cast] launch failed: " + str(e))
        self.log_line("[cast] wireless display receiver is NOT installed on this PC")
        self.set_status("CAST: NEED WIRELESS DISPLAY", DANGER)
        msg = self.t("cast_missing_msg")
        title = self.t("cast_missing_title")
        if messagebox.askyesno(title, msg, parent=self.root):
            opened = False
            # Windows Settings > Optional features is the most reliable path.
            for target in (
                "ms-settings:optionalfeatures",
                "ms-settings:project",
            ):
                try:
                    os.startfile(target)
                    opened = True
                    self.log_line("[cast] opened: " + target)
                    break
                except Exception:  # noqa: BLE001
                    continue
            if not opened:
                try:
                    import webbrowser
                    webbrowser.open("ms-settings:optionalfeatures")
                    opened = True
                except Exception:  # noqa: BLE001
                    pass
            self.log_line("[cast] Install optional feature: Wireless Display / Bezdratovy displej / ??????????? ???????")
        else:
            self.cast_open_settings()

    def cast_receiver_aumid(self):
        """Пакет приймача Miracast (Microsoft.PPIProjection) встановлено?
        Повертає AUMID (PackageFamilyName!AppId) або None. Знайдений AUMID
        кешуємо назавжди, відсутність — на 30 с (щоб не гальмувати повторні кліки)."""
        cached = getattr(self, "_cast_aumid_cache", None)
        if cached:
            return cached
        if time.time() - getattr(self, "_cast_aumid_checked_at", 0.0) < 30:
            return None
        aumid = None
        try:
            cmd = (
                "$ErrorActionPreference='SilentlyContinue';"
                "$p = @(Get-AppxPackage -Name Microsoft.PPIProjection)[0];"
                "if ($p) {"
                "$id = ((Get-AppxPackageManifest $p).Package.Applications.Application.Id | "
                "Select-Object -First 1);"
                "if (-not $id) { $id = 'App' };"
                "'AUMID=' + $p.PackageFamilyName + '!' + $id"
                "}"
            )
            r = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=15, creationflags=subprocess.CREATE_NO_WINDOW)
            for line in (r.stdout or "").splitlines():
                line = line.strip()
                if line.startswith("AUMID="):
                    aumid = line[6:].strip() or None
                    break
        except Exception:  # noqa: BLE001
            aumid = None
        self._cast_aumid_checked_at = time.time()
        self._cast_aumid_cache = aumid
        return aumid

    LANG_ROW0 = 132
    LANG_ROW_STEP = 58
    LANG_ROW_H = 47

    def build_lang_page(self):
        p = self.pages["lang"]
        page = "lang"
        self.lang_combo = GlassSelect(p, self, self.page_crop(page, 44, 126, 460, 38),
                                      44, 126, 460, 38, values=list(LANGS.values()),
                                      value=LANGS[self.lang], radius=12, font_size=10)
        self.lang_combo.bind("<<ComboboxSelected>>", self.on_language)
        ToolTip(self.lang_combo, self.t("lang_note"))
        self.focus_refs["lang"] = self.lang_combo

        # Клікабельні рядки мов у правій панелі (малюються у фоні сторінки)
        self.photo("lang_rows", self.page_crop(page, 540, 78, 516, 272))
        rows = tk.Label(p, image=self.imgs["lang_rows"], bd=0, highlightthickness=0,
                        cursor="hand2", bg=self.page_bg_hex(page, 800, 200))
        rows.place(x=540, y=78)
        rows.bind("<Button-1>", self._on_lang_row_click)

    def _on_lang_row_click(self, e):
        y = 78 + e.y
        idx = None
        for i in range(len(LANGS)):
            ry0 = self.LANG_ROW0 + i * self.LANG_ROW_STEP
            if ry0 <= y <= ry0 + self.LANG_ROW_H:
                idx = i
                break
        if idx is None:
            return
        code = list(LANGS)[idx]
        if code == self.lang:
            return
        try:
            self.lang_combo.set(LANGS[code])
        except Exception:  # noqa: BLE001
            pass
        self.on_language()

    def build_theme_page(self):
        p = self.pages["theme"]
        page = "theme"
        theme_vals = [THEMES[k][1][self.lang] for k in THEMES]
        self.theme_combo = GlassSelect(p, self, self.page_crop(page, 44, 126, 460, 38),
                                       44, 126, 460, 38, values=theme_vals,
                                       value=THEMES[self.theme][1][self.lang],
                                       radius=12, font_size=10)
        self.theme_combo.bind("<<ComboboxSelected>>", self.on_theme)
        self.focus_refs["theme"] = self.theme_combo

        design_vals = [DESIGNS[k][self.lang] for k in DESIGNS]
        self.design_combo = GlassSelect(p, self, self.page_crop(page, 44, 228, 460, 38),
                                        44, 228, 460, 38, values=design_vals,
                                        value=DESIGNS[self.design][self.lang],
                                        radius=12, font_size=10)
        self.design_combo.bind("<<ComboboxSelected>>", self.on_design)
        ToolTip(self.design_combo, self.t("design_tip"))


        # Клікабельні кольорові кружечки тем у правій панелі
        self.photo("theme_swatches", self.page_crop(page, 570, 306, 440, 96))
        sw = tk.Label(p, image=self.imgs["theme_swatches"], bd=0, highlightthickness=0,
                      cursor="hand2", bg=self.page_bg_hex(page, 780, 350))
        sw.place(x=570, y=306)
        sw.bind("<Button-1>", self._on_theme_swatch_click)
        self._theme_swatch_centers = [606, 698, 790, 882, 974]

    def _on_theme_swatch_click(self, e):
        px, py = 570 + e.x, 306 + e.y
        if abs(py - 342) > 42:
            return
        centers = getattr(self, "_theme_swatch_centers", [606, 698, 790, 882, 974])
        idx = min(range(len(centers)), key=lambda i: abs(px - centers[i]))
        if abs(px - centers[idx]) > 32:
            return
        codes = list(THEMES)
        if idx >= len(codes):
            return
        code = codes[idx]
        if code == self.theme:
            return
        try:
            self.theme_combo.set(THEMES[code][1][self.lang])
        except Exception:  # noqa: BLE001
            pass
        self.on_theme()

    def build_ios_page(self):
        p = self.pages["ios"]
        page = "ios"
        col = {"off": MUTED, "listen": self.accent, "conn": (22, 163, 74)}.get(
            self.ios_status_kind, DANGER)
        self.ios_status_lbl = tk.Label(p, text=self.t("ios_status_off"), fg=hx(col),
                                       bg=self.page_bg_hex(page, 263, 99),
                                       font=("Segoe UI Semibold", 10), anchor="w",
                                       justify="left", wraplength=430)
        self.ios_status_lbl.place(x=34, y=80, width=458, height=38)
        ToolTip(self.ios_status_lbl, self.t("ios_steps"))

        self._ios_btn_bg = self.page_crop(page, 16, 140, 488, 44)
        self.photo("ios_start", self.ios_btn_pil(self.ios_receiver is not None,
                                                 bg=self._ios_btn_bg))
        self.ios_start_lbl = tk.Label(p, image=self.imgs["ios_start"], bd=0,
                                      highlightthickness=0, cursor="hand2",
                                      bg=self.page_bg_hex(page, 16 + 244, 140 + 22))
        self.ios_start_lbl.place(x=16, y=140)
        self.ios_start_lbl.bind("<Button-1>", lambda e: self.ios_toggle_receiver())
        ToolTip(self.ios_start_lbl, self.t("ios_start") + " / " + self.t("ios_stop"))

        self.photo("tog2_ios_audio", self.toggle_pil(self.ios_audio_var.get()))
        tog = tk.Label(p, image=self.imgs["tog2_ios_audio"], bd=0, highlightthickness=0,
                       cursor="hand2", bg=self.page_bg_hex(page, 32 + 28, 206 + 16))
        tog.place(x=32, y=206)
        tog.bind("<Button-1>", lambda e: self.ios_audio_flip())
        ToolTip(tog, self.t("ios_audio_tip"))
        self.toggles["ios_audio"] = tog
        albl = tk.Label(p, text=self.t("ios_audio"), fg=hx(INK),
                        bg=self.page_bg_hex(page, 160, 222),
                        font=("Segoe UI Semibold", 10), anchor="w")
        albl.place(x=102, y=211, width=380, height=22)

        fps_title = tk.Label(p, text=self.t("ios_fps"), fg=hx(INK),
                             bg=self.page_bg_hex(page, 100, 273), font=("Segoe UI Semibold", 10), anchor="w")
        fps_title.place(x=26, y=249, width=225, height=20)
        fps_select = GlassSelect(p, self, self.page_crop(page, 26, 271, 225, 30),
                                 26, 271, 225, 30, values=[str(fps) for fps in IOS_FPS_OPTIONS],
                                 textvariable=self.ios_fps_var, radius=11, font_size=10)
        fps_select.bind("<<ComboboxSelected>>", self.ios_change_fps)
        ToolTip(fps_select, self.t("ios_fps_tip"))
        quality_title = tk.Label(p, text=self.t("ios_quality"), fg=hx(INK),
                                 bg=self.page_bg_hex(page, 385, 261), font=("Segoe UI Semibold", 10), anchor="w")
        quality_title.place(x=260, y=249, width=242, height=20)
        quality_select = GlassSelect(p, self, self.page_crop(page, 260, 271, 242, 30),
                                     260, 271, 242, 30, values=list(IOS_QUALITY_OPTIONS),
                                     textvariable=self.ios_quality_var, radius=11, font_size=10)
        quality_select.bind("<<ComboboxSelected>>", self.ios_change_quality)
        ToolTip(quality_select, self.t("ios_quality_tip"))
        self.ios_fps_lbl = tk.Label(p, text=self.t("ios_fps_actual", received=0, drawn=0), fg=hx(MUTED),
                                    bg=self.page_bg_hex(page, 200, 300), font=("Segoe UI", 9), anchor="w")
        self.ios_fps_lbl.place(x=26, y=304, width=476, height=20)

        pw, ph = self.preview_size()
        self._ios_screen_bg = self.page_crop(page, 552, 76, pw, ph)
        self.ios_screen = tk.Label(p, bd=0, highlightthickness=0,
                                   bg=self.page_bg_hex(page, 552, 76))
        self.ios_screen.place(x=552, y=76, width=pw, height=ph)
        self._set_ios_placeholder(self.ios_status_kind)
        self.ios_set_status(self.ios_status_kind)
        if self.ios_stream_active and self.ios_last_frame is not None:
            self.ios_draw_frame(self.ios_last_frame, fresh=False)

    def build_update_page(self):
        p = self.pages["update"]
        page = "update"
        self._page_btn(p, page, "upd_main", self.t("check_updates"), 20, 160, 320, 44,
                       self.check_updates, "update", self.t("update_tip"), font_size=11)
        self.latest_lbl = tk.Label(p, text=f"{self.t('latest')}: —", fg=hx(INK),
                                   bg=self.page_bg_hex(page, 180, 228),
                                   font=("Segoe UI Semibold", 10), anchor="w")
        self.latest_lbl.place(x=24, y=214, width=700, height=28)
        self.update_log = GlassLog(p, self, self.page_crop(page, 20, 268, 1040, 204),
                                   20, 268, 1040, 204, radius=12, font=("Consolas", 9))
        self.update_log.configure(state="disabled")
        self._page_btn(p, page, "releases", self.t("releases"), 20, 488, 230, 34,
                       self.open_releases, "globe", None, font_size=9)

    # ---------- Мова / тема ----------
    def on_language(self, _e=None):
        previous = self.lang
        val = self.lang_combo.get()
        for code, name in LANGS.items():
            if name == val:
                self.lang = code
                break
        if self.lang != previous:
            self.apply_appearance()

    def on_theme(self, _e=None):
        previous = self.theme
        val = self.theme_combo.get()
        for code, d in THEMES.items():
            if d[1][self.lang] == val:
                self.theme = code
                break
        if self.theme != previous:
            self.apply_appearance()

    def on_design(self, _e=None):
        previous = self.design
        val = self.design_combo.get()
        for code, labels in DESIGNS.items():
            if labels[self.lang] == val:
                self.design = code
                break
        if self.design != previous:
            self.apply_appearance()

    def apply_appearance(self):
        selected = self.selected_serial()
        saved = save_appearance(self.lang, self.theme, self.design, int(self.ios_fps_var.get()), self.ios_quality_var.get())
        self.build_root_background()
        self.build_toolbar()
        self.rebuild()
        self.populate_devices(self.devices, selected)
        if not saved:
            self.set_status("SETTINGS SAVE FAILED", DANGER)

    def update_stats(self):
        if hasattr(self, "res_lbl"):
            self.res_lbl.configure(text=self.res_var.get())
            self.fps_lbl.configure(text=self.fps_var.get())
            self.quality_lbl.configure(text=self.quality_var.get())

    def flip_toggle(self, var, key):
        var.set(not var.get())
        self.photo("tog2_" + key, self.toggle_pil(var.get()))
        if key in self.toggles:
            self.toggles[key].configure(image=self.imgs["tog2_" + key])

    SEG_MODES = ("usb", "wifi", "cast")

    def toggle_mode(self, _e=None):
        """Перемикач реагує на місце кліка: USB / Wi-Fi / CAST (а не по черзі)."""
        idx = None
        x = getattr(_e, "x", None)
        if isinstance(x, (int, float)):
            width = _e.widget.winfo_width()
            idx = int(x * len(self.SEG_MODES) / max(1, width))
        if idx is None or idx < 0:
            cur = self.mode.get()
            idx = ((self.SEG_MODES.index(cur) + 1) % len(self.SEG_MODES)
                   if cur in self.SEG_MODES else 0)
        elif idx >= len(self.SEG_MODES):
            idx = len(self.SEG_MODES) - 1
        mode = self.SEG_MODES[idx]
        if mode != self.mode.get():
            self.mode.set(mode)
            self.update_segs()

    def update_segs(self):
        self.update_conn_mode()
        for i, seg in enumerate(self.segs):
            key = f"seg_all_{i}"
            width = 508 if seg.master is self.pages["devices"] else 486
            x, y = (552, 66) if width == 508 else (20, 64)
            page = "devices" if width == 508 else "connect"
            bg = self.page_crop(page, x, y, width, 36)
            self.imgs[key] = ImageTk.PhotoImage(self.segmented_pil(self.mode.get(), bg=bg, width=width).convert("RGBA"))
            seg.configure(image=self.imgs[key])

    def update_conn_mode(self):
        """Режим визначає, що показати: USB — підказка, Wi-Fi — IP, CAST — трансляція."""
        mode = self.mode.get()
        for attr in ("cast_widgets", "conn_widgets", "cast_widgets_dev", "conn_widgets_dev"):
            show = (mode == "cast") if attr.startswith("cast_") else (mode == "wifi")
            for item in getattr(self, attr, []):
                w, pos = item
                if show:
                    w.place(**pos)
                else:
                    w.place_forget()
        for entry in self.ip_entries:
            entry.configure(state="normal" if mode == "wifi" else "disabled")
        pages = getattr(self, "pages", {})
        for name in ("devices", "connect"):
            if name in self._page_pil:
                try:
                    self.draw_page_bg(name, pages[name])
                except Exception:  # noqa: BLE001
                    pass
        self._apply_follow_bg(("devices", "connect"))

    def wifi_auto(self):
        if self.adb_busy or not self.check_binaries():
            return
        self.adb_busy = True
        self.set_status("SCANNING WI-FI...", self.accent)
        serial = self.selected_serial()
        self.log_line("[mdns] scanning for wireless adb devices...")

        def work():
            messages = []
            def scan():
                code, out = run_cmd([ADB, "mdns", "services"], timeout=15)
                if code and out:
                    messages.append(out)
                return [part for line in out.splitlines() if "._adb-tls-connect._tcp" in line
                        for part in line.split() if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}:\d{1,5}", part)]
            addresses = scan()
            if not addresses and serial and "." not in serial and ":" not in serial:
                messages.append("[adb] enabling tcpip 5555 on " + serial)
                _, out = run_cmd([ADB, "-s", serial, "tcpip", "5555"], timeout=20)
                messages.append(out)
                time.sleep(2)
                addresses = scan()
            if not addresses:
                return None, 1, messages
            address = addresses[0]
            code, out = run_cmd([ADB, "connect", address], timeout=20)
            messages.append(out)
            return address, code, messages

        def finish(result):
            address, code, messages = result
            for message in messages:
                if message:
                    self.log_line(message)
            if address is None:
                self.log_line(self.t("find_wifi_none"))
                self.set_status("WI-FI: NOT FOUND", DANGER)
                return
            self.ip_var.set(address)
            if self.mode.get() == "wifi":
                self.update_segs()
            self.set_status("WI-FI: " + address, self.accent if code == 0 else DANGER)
            self.refresh_devices()

        self.run_adb_task(work, finish)

    # ---------- iOS / AirPlay ----------
    def ios_settings(self):
        if self.ios_settings_obj is None and IOSSettings is not None:
            try:
                self.ios_settings_obj = IOSSettings(default_name="CastScreen")
            except Exception:  # noqa: BLE001
                self.ios_settings_obj = None
        return self.ios_settings_obj

    def ios_toggle_receiver(self):
        if self.ios_stopping:
            return
        if IOSReceiver is None:
            messagebox.showerror(APP_NAME, self.t("ios_import_err") + "\n" + IOS_IMPORT_ERR)
            return
        if self.ios_receiver is not None:
            self.ios_stop_receiver()
        else:
            self.ios_start_receiver()

    def ios_start_receiver(self):
        try:
            st = self.ios_settings()
            if st is None:
                raise RuntimeError(IOS_IMPORT_ERR or "iphone_mirror not available")
            st["audio"] = bool(self.ios_audio_var.get())
            self.ios_connection_fps = int(self.ios_fps_var.get())
            st["fps"] = self.ios_connection_fps
            st["width"], st["height"] = IOS_QUALITY_OPTIONS[self.ios_quality_var.get()]
            st.save()
            self.ios_generation += 1
            generation = self.ios_generation
            self.ios_receiver = IOSReceiver(
                st,
                lambda img, w, h: self.ios_on_frame(img, w, h, generation),
                lambda event, info: self.ios_on_event(event, info, generation),
            )
            self.ios_receiver.start()
            self.ios_set_status("listen")
            self.set_status("AIRPLAY STARTED", self.accent)
        except Exception as e:  # noqa: BLE001
            self.ios_receiver = None
            self.ios_generation += 1
            self.ios_stream_active = False
            self.ios_clear_frame()
            self.ios_set_status("error", str(e))
            messagebox.showerror(APP_NAME, str(e))

    def ios_stop_receiver(self):
        if self.ios_stopping:
            return
        receiver = self.ios_receiver
        self.ios_receiver = None
        self.ios_generation += 1
        generation = self.ios_generation
        self.ios_stream_active = False
        self.ios_clear_frame()
        with self.ios_frame_lock:
            self.ios_frame = None
        if receiver is not None:
            self.ios_stopping = True
            threading.Thread(target=self._ios_stop_worker, args=(receiver, generation), daemon=True).start()
        self.ios_set_status("off")
        self.set_status("AIRPLAY STOPPED", MUTED)

    def _ios_stop_worker(self, receiver, generation):
        try:
            receiver.stop()
        except Exception as error:
            self.log_queue.put("[AirPlay] " + str(error))
        finally:
            self.ios_event_queue.put(("stopped", {}, generation))

    def ios_change_fps(self):
        fps = int(self.ios_fps_var.get())
        save_appearance(self.lang, self.theme, self.design, fps, self.ios_quality_var.get())
        settings = self.ios_settings()
        if settings is not None:
            settings["fps"] = fps
            settings.save()
        self.set_status(f"AIRPLAY MAX {fps} FPS", self.accent)

    def ios_change_quality(self):
        quality = self.ios_quality_var.get()
        save_appearance(self.lang, self.theme, self.design, int(self.ios_fps_var.get()), quality)
        settings = self.ios_settings()
        if settings is not None:
            settings["width"], settings["height"] = IOS_QUALITY_OPTIONS[quality]
            settings.save()
        self.set_status(f"AIRPLAY {quality}", self.accent)

    def ios_set_timer(self, enabled):
        if self.ios_timer_active == enabled:
            return
        try:
            timer = ctypes.windll.winmm
            result = timer.timeBeginPeriod(1) if enabled else timer.timeEndPeriod(1)
            if result == 0:
                self.ios_timer_active = enabled
        except (AttributeError, OSError):
            pass

    def ios_update_fps(self, now):
        elapsed = now - self.ios_fps_since
        if elapsed < 1.0:
            return
        with self.ios_frame_lock:
            received, self.ios_received_frames = self.ios_received_frames, 0
        drawn, self.ios_drawn_frames = self.ios_drawn_frames, 0
        self.ios_fps_since = now
        if hasattr(self, "ios_fps_lbl"):
            self.ios_fps_lbl.configure(text=self.t("ios_fps_actual", received=round(received / elapsed),
                                                  drawn=round(drawn / elapsed)))

    def ios_clear_frame(self):
        self.ios_last_frame = None
        self.ios_source_size = None
        self.ios_set_timer(False)

    def ios_draw_frame(self, frame, fresh=True):
        self.ios_last_frame = frame
        width, height = self.preview_size()
        # Decode directly at the preview resolution. AirPlay can send a larger stream,
        # but the embedded screen needs only the pixels that are actually displayed.
        decoder = getattr(self.ios_receiver, "decoder", None)
        if decoder is not None and self.ios_source_size is not None:
            sw, sh = self.ios_source_size
            if sw > 0 and sh > 0:
                factor = min(1.0, width / sw, height / sh)
                target = (max(16, int(sw * factor)), max(16, int(sh * factor)))
                if decoder.target != target:
                    decoder.target = target
        if getattr(self, "ios_screen", None) is None or self.active_page != "ios":
            return
        scale = min(width / frame.width, height / frame.height)
        size = (max(1, int(frame.width * scale)), max(1, int(frame.height * scale)))
        fitted = frame if frame.size == size else frame.resize(size, Image.Resampling.BILINEAR)
        canvas = Image.new("RGB", (width, height), (9, 11, 16))
        canvas.paste(fitted, ((width - size[0]) // 2, (height - size[1]) // 2))
        out = self._ios_screen_bg.copy()
        out.paste(canvas, (0, 0), rr_mask(width, height, 24))
        out.alpha_composite(rr_layer(width, height, 25, outline=(255, 255, 255, 62), width=1))
        # Keep the same Tk image object for OBS and the label throughout playback.
        photo = self.imgs.get("ios_screen")
        if photo is None or photo.width() != width or photo.height() != height:
            photo = self.imgs["ios_screen"] = ImageTk.PhotoImage(out.convert("RGB"))
            self.ios_screen.configure(image=photo, text="")
        else:
            photo.paste(out.convert("RGB"))
        self.ios_drawn_frames += int(fresh)

    def ios_audio_flip(self):
        self.ios_audio_var.set(not self.ios_audio_var.get())
        self.photo("tog2_ios_audio", self.toggle_pil(self.ios_audio_var.get()))
        if "ios_audio" in getattr(self, "toggles", {}):
            self.toggles["ios_audio"].configure(image=self.imgs["tog2_ios_audio"])
        st = self.ios_settings()
        if st is not None:
            st["audio"] = bool(self.ios_audio_var.get())
            st.save()
        self.set_status("IOS AUDIO " + ("ON" if self.ios_audio_var.get() else "OFF"), self.accent)

    def _set_ios_placeholder(self, kind=None, extra=""):
        base = getattr(self, "_ios_screen_bg", None)
        if base is None or getattr(self, "ios_screen", None) is None:
            return
        base = base.copy().convert("RGBA")
        w, h = base.size
        _tint_round(base, (w // 2 - 42, 124, w // 2 + 42, 208), 42,
                    rgba(mix(self.accent, (255, 255, 255), 0.18), 92),
                    outline=(255, 255, 255, 72), hairline=None)
        ic = icon_img("phone", WHITE, 36)
        base.alpha_composite(ic, (w // 2 - 18, 148))
        if kind == "error":
            title = extra or self.t("ios_import_err")
            tcol = (255, 160, 160)
        elif kind == "listen":
            title = self.t("ios_status_wait") + ((" · " + extra) if extra else "")
            tcol = (238, 243, 252)
        elif kind == "conn":
            title = self.t("ios_status_conn") + ((" · " + extra) if extra else "")
            tcol = (150, 236, 180)
        else:
            title = self.t("ios_idle")
            tcol = (232, 238, 248)
        f_title = font_sb(12)
        lines = wrap_px(title, f_title, 380).split("\n")
        d = ImageDraw.Draw(base)
        lh = 22
        y = 272 - (len(lines) - 1) * lh / 2.0
        for ln in lines:
            d.text((w / 2, y), ln, font=f_title, fill=rgba(tcol), anchor="mm")
            y += lh
        sub = "AIRPLAY  ·  " + APP_NAME if kind not in ("conn", "error") else "AIRPLAY"
        d.text((w / 2, 334), sub, font=font(9), fill=rgba((142, 152, 172)), anchor="mm")
        self.imgs["ios_screen"] = ImageTk.PhotoImage(base.convert("RGB"))
        self.ios_screen.configure(image=self.imgs["ios_screen"], text="")

    def ios_set_status(self, kind, extra=""):
        self.ios_status_kind = kind
        texts = {"off": self.t("ios_status_off"), "listen": self.t("ios_status_wait"),
                 "conn": self.t("ios_status_conn")}
        if kind == "error":
            txt = extra or "ERROR"
        else:
            txt = texts.get(kind, kind)
            if extra:
                txt = txt + " — " + extra
        if hasattr(self, "ios_status_lbl"):
            col = {"off": MUTED, "listen": self.accent, "conn": (22, 163, 74)}.get(
                kind, DANGER if kind == "error" else INK)
            self.ios_status_lbl.configure(text=txt, fg=hx(col))
        if hasattr(self, "ios_start_lbl"):
            running = self.ios_receiver is not None
            self.photo("ios_start", self.ios_btn_pil(running, bg=getattr(self, "_ios_btn_bg", None)))
            self.ios_start_lbl.configure(image=self.imgs["ios_start"])
        try:
            self._set_ios_placeholder(kind, extra)
        except Exception:  # noqa: BLE001
            pass

    def ios_btn_pil(self, running, bg=None, w=488, h=44):
        w, h = int(w), int(h)
        img = bg.copy().convert("RGBA") if bg is not None else Image.new("RGBA", (w, h), (0, 0, 0, 0))
        glass = self.design == "glass"
        r = 14 if glass else 8
        accent = self.accent
        if running:
            if glass:
                _grad_round(img, (0, 0, w - 1, h - 1), r, (255, 248, 248), (255, 241, 241),
                            outline=rgba(DANGER, 215), width=2)
            else:
                _grad_round(img, (0, 0, w - 1, h - 1), r, (252, 242, 242), (250, 238, 238),
                            outline=rgba(DANGER), width=2)
            col = DANGER
            icon_kind = "stop"
        else:
            if glass:
                _soft_shadow(img, (3, 4, w - 4, h - 2), r, blur=4,
                             color=accent + (64,), dy=2)
                _grad_round(img, (0, 0, w - 1, h - 1), r,
                            mix(accent, (255, 255, 255), 0.13),
                            mix(accent, INK, 0.06),
                            outline=rgba(mix(accent, (255, 255, 255), 0.34), 160), width=1)
                hl = rr_layer(w - 2, h - 2, r - 1, outline=(255, 255, 255, 88), width=1)
                img.alpha_composite(hl, (1, 1))
            else:
                _grad_round(img, (0, 0, w - 1, h - 1), r, accent, accent,
                            outline=rgba(mix(accent, INK, 0.15)), width=1)
            col = WHITE
            icon_kind = "play"
        text = self.t("ios_stop") if running else self.t("ios_start")
        fs = 13
        f = font_sb(fs)
        icon_sz = 18
        gap = 9
        while fs > 9 and (f.getlength(text) + icon_sz + gap) > (w - 36):
            fs -= 1
            f = font_sb(fs)
        tw = f.getlength(text)
        total = icon_sz + gap + tw
        x0 = (w - total) / 2.0
        cy = h / 2.0
        ic = icon_img(icon_kind, col, icon_sz)
        img.alpha_composite(ic, (int(round(x0)), int(round(cy - icon_sz / 2.0))))
        d = ImageDraw.Draw(img)
        d.text((x0 + icon_sz + gap, cy + 0.5), text, font=f, fill=rgba(col), anchor="lm")
        return img.convert("RGB")

    def ios_on_frame(self, img, _w, _h, generation=None):
        """The decoder thread only publishes its most recent frame."""
        with self.ios_frame_lock:
            if generation is None or generation == self.ios_generation:
                self.ios_frame = img
                self.ios_source_size = (_w, _h)
                self.ios_received_frames += 1

    def ios_on_event(self, event, info, generation=None):
        if generation is None:
            generation = self.ios_generation
        self.ios_event_queue.put((event, info, generation))

    def _ios_handle_event(self, event, info):
        if event == "stopped":
            self.ios_stopping = False
        elif event == "listening":
            self.ios_set_status("listen", str(info.get("name", "")))
        elif event == "connecting":
            self.ios_device_name = str(info.get("name") or info.get("model") or "iPhone")
            self.ios_stream_active = True
            self.ios_connection_fps = int(self.ios_fps_var.get())
            self.ios_set_timer(True)
            self.ios_fps_since = time.perf_counter()
            with self.ios_frame_lock:
                self.ios_received_frames = 0
            self.ios_drawn_frames = 0
            self.ios_set_status("conn", self.ios_device_name)
            self.set_status("IOS CONNECTED", (22, 163, 74))
        elif event == "mirror_stopped":
            self.ios_stream_active = False
            self.ios_clear_frame()
            with self.ios_frame_lock:
                self.ios_frame = None
            self.ios_set_status("listen")
            self.set_status("IOS MIRROR STOPPED", self.accent)
        elif event == "error":
            self.ios_stream_active = False
            self.ios_clear_frame()
            msg = str(info.get("message", "error"))
            self.ios_set_status("error", msg)
            self.set_status("IOS ERROR", DANGER)

    def ios_render_loop(self):
        """Consume decoder events and paint the independent iPhone window on Tk's thread."""
        started = time.perf_counter()
        try:
            while True:
                try:
                    event, info, generation = self.ios_event_queue.get_nowait()
                except queue.Empty:
                    break
                if generation == self.ios_generation:
                    self._ios_handle_event(event, info)
            with self.ios_frame_lock:
                frame, self.ios_frame = self.ios_frame, None
            if self.ios_stream_active:
                if frame is not None:
                    height, width = frame.shape[:2]
                    self.ios_draw_frame(Image.frombuffer("RGB", (width, height), frame, "raw", "BGRX", 0, 1))

            self.ios_update_fps(time.perf_counter())
        finally:
            if self.ios_stream_active:
                interval = 1000 / self.ios_connection_fps
                elapsed = (time.perf_counter() - started) * 1000
                delay = max(1, round(interval - elapsed))
            else:
                delay = 40
            self.root.after(delay, self.ios_render_loop)

    # ---------- Блюр екрана ----------
    def toggle_blur(self):
        if not self.blur_on and not self.mirror_running():
            messagebox.showinfo(APP_NAME,
                                "Блюр працює тільки під час трансляції екрана з телефона.\n"
                                "Спочатку натисни «ПОЧАТИ ПОКАЗ».")
            return
        self.blur_on = not self.blur_on
        # Оновлюємо кнопку на вкладці «Графіка»
        if hasattr(self, "blur_btn"):
            key = "blur_btn_r" if self.blur_on else "blur_btn_n"
            self.blur_btn.configure(image=self.imgs[key])
        # Оновлюємо всі тумблери
        for widget, prefix in self.blur_toggles:
            pkey = prefix + ("_on" if self.blur_on else "_off")
            self.photo(pkey, self.toggle_pil(self.blur_on))
            widget.configure(image=self.imgs[pkey])
        for lbl in self.blur_labels:
            lbl.configure(text=self.t("blur_on") if self.blur_on else self.t("blur_off"))
        self.refresh_sidebar()
        self.apply_blur()
        self.set_status("BLUR ON" if self.blur_on else "BLUR OFF", self.accent)

    def find_phone_window(self):
        if self.active_page != "devices" or self.root.state() in ("withdrawn", "iconic"):
            return None
        if self.android_external and self.mirror_running():
            hwnd = self.android_embed.locate(self.proc.pid, f"{APP_NAME} — ")
            rect = ctypes.wintypes.RECT()
            if hwnd and self.android_embed.user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top
        return self.android_embed.rect()

    def frosted_image(self, w, h):
        key = f"frost_{w}_{h}"
        if key in self.imgs:
            return self.imgs[key]
        base = Image.new("RGB", (max(w, 8), max(h, 8)), (208, 215, 223))
        d = ImageDraw.Draw(base)
        import random
        rnd = random.Random(42)
        # Плотные непрозрачные «мазки», чтобы ничего не просвечивало
        for _ in range(max(30, (w * h) // 2200)):
            x = rnd.randint(0, w)
            y = rnd.randint(0, h)
            rw = rnd.randint(60, 320)
            rh = rnd.randint(40, 180)
            tone = rnd.randint(185, 238)
            d.rounded_rectangle((x - rw, y - rh, x + rw, y + rh), radius=24,
                                fill=(tone, tone + 4, min(255, tone + 10)))
        base = base.filter(ImageFilter.GaussianBlur(16))
        self.imgs[key] = ImageTk.PhotoImage(base)
        return self.imgs[key]

    def apply_blur(self):
        # Блюр працює тільки під час активної трансляції з телефона
        if not self.blur_on or not self.mirror_running() or self.active_page != "devices" or self.root.state() in ("withdrawn", "iconic"):
            if self.blur_overlay is not None:
                self.blur_overlay.destroy()
                self.blur_overlay = None
            return
        rect = self.find_phone_window()
        if rect is None:
            return
        x, y, w, h = rect
        if self.blur_overlay is None:
            self.blur_overlay = tk.Toplevel(self.root)
            self.blur_overlay.overrideredirect(True)
            self.blur_overlay.attributes("-topmost", True)
            self.blur_overlay.attributes("-alpha", 1.0)
            self.blur_lbl = tk.Label(self.blur_overlay, bd=0)
            self.blur_lbl.pack(fill="both", expand=True)
            self.make_overlay_clickthrough(self.blur_overlay)
            self._blur_size = None
        self.blur_lbl.configure(image=self.frosted_image(w, h))
        self._blur_size = (w, h)
        self.blur_overlay.geometry(f"{w}x{h}+{x}+{y}")
        self.blur_overlay.lift()

    def make_overlay_clickthrough(self, win):
        """Накладка не блокує мишу — можна рухати вікно, і блюр їде разом з ним."""
        try:
            u = ctypes.windll.user32
            GA_ROOT = 2
            targets = [win.winfo_id()]
            root = u.GetAncestor(targets[0], GA_ROOT)
            if root:
                targets.append(root)
            for hwnd in targets:
                style = u.GetWindowLongW(hwnd, -20)  # GWL_EXSTYLE
                style |= 0x00000020  # WS_EX_TRANSPARENT — кліки проходять наскрізь
                style |= 0x08000000  # WS_EX_NOACTIVATE — не краде фокус
                u.SetWindowLongW(hwnd, -20, style)
        except Exception:  # noqa: BLE001
            pass

    def blur_follow_loop(self):
        """Поки блюр увімкнено — накладка стежить за позицією вікна (150 мс)."""
        try:
            if self.blur_on and self.mirror_running() and getattr(self, "blur_overlay", None) is not None:
                rect = self.find_phone_window()
                if rect is None:
                    self.blur_overlay.destroy()
                    self.blur_overlay = None
                    self.root.after(150, self.blur_follow_loop)
                    return
                x, y, w, h = rect
                if (w, h) != getattr(self, "_blur_size", None):
                    self._blur_size = (w, h)
                    self.blur_lbl.configure(image=self.frosted_image(w, h))
                self.blur_overlay.geometry(f"{w}x{h}+{x}+{y}")
                self.blur_overlay.lift()
        except Exception:  # noqa: BLE001
            pass
        try:
            self.root.after(150, self.blur_follow_loop)
        except Exception:  # noqa: BLE001
            pass

    # ---------- Трей ----------
    def setup_tray(self):
        try:
            image = Image.open(ICO).convert("RGBA")
        except Exception:  # noqa: BLE001
            image = Image.new("RGBA", (64, 64), self.accent + (255,))
        menu = pystray.Menu(
            pystray.MenuItem("Show window", self.tray_show, default=True),
            pystray.MenuItem("Quit completely", self.tray_quit),
        )
        self.icon = pystray.Icon(APP_NAME, image, f"{APP_NAME} — Android / iOS Mirror", menu)
        threading.Thread(target=self.icon.run, daemon=True).start()

    def tray_show(self, *_):
        self.root.after(0, self.show_window)

    def tray_quit(self, *_):
        self.root.after(0, self.quit_app)

    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self.update_android_host()

    def hide_to_tray(self):
        self.root.withdraw()
        self.update_android_host()
        self.set_status("TRAY", self.accent)

    def quit_app(self):
        if self.blur_overlay is not None:
            self.blur_overlay.destroy()
            self.blur_overlay = None
        if self.mirror_running():
            self.stop_mirror()
        if self.ios_receiver is not None:
            self.ios_stop_receiver()
        self.ios_set_timer(False)
        if self.icon is not None:
            try:
                self.icon.stop()
            except Exception:  # noqa: BLE001
                pass
        if self.after_id:
            self.root.after_cancel(self.after_id)
        self.root.destroy()

    # ---------- Утиліти ----------
    def make_log(self, p, x, y, w, h):
        page = None
        for name, frame in getattr(self, "pages", {}).items():
            if frame is p:
                page = name
                break
        bg = self.page_crop(page, x, y, w, h) if page else Image.new("RGBA", (w, h), rgba(BG))
        lg = GlassLog(p, self, bg, x, y, w, h)
        self.logs.append(lg)
        self.log = lg
        return lg

    def log_line(self, text):
        for lg in getattr(self, "logs", []):
            try:
                lg.configure(state="normal")
                lg.insert("end", text.rstrip() + "\n")
                lg.see("end")
                lg.configure(state="disabled")
            except Exception:  # noqa: BLE001
                pass

    def update_log_line(self, text):
        self.update_log.configure(state="normal")
        self.update_log.insert("end", text.rstrip() + "\n")
        self.update_log.see("end")
        self.update_log.configure(state="disabled")

    def clear_log(self):
        for lg in getattr(self, "logs", []):
            try:
                lg.configure(state="normal")
                lg.delete("1.0", "end")
                lg.configure(state="disabled")
            except Exception:  # noqa: BLE001
                pass

    def set_status(self, text, color=None):
        self._status_text = str(text)
        self._status_color = tuple(color or self.accent)
        self._render_statusbar()

    def check_binaries(self):
        ok = os.path.isfile(SCRCPY) and os.path.isfile(ADB)
        self._bin_text = f"scrcpy {SCRCPY_VERSION} • adb OK" if ok else "MISSING BINARIES"
        self._bin_color = MUTED if ok else DANGER
        self._render_statusbar()
        return ok

    def check_binaries_verbose(self):
        if self.adb_busy:
            return
        self.adb_busy = True
        self.clear_log()
        self.set_status("CHECKING BINARIES...", self.accent)
        def work():
            results = []
            for name, path, args in (("adb", ADB, ["version"]), ("scrcpy", SCRCPY, ["--version"])):
                if not os.path.isfile(path):
                    results.append(f"  [X] {name}: not found")
                else:
                    code, out = run_cmd([path] + args, timeout=10)
                    results.append(f"  [{'OK' if code == 0 else 'X'}] {name}: {out.splitlines()[0] if out else '-'}")
            return results
        def finish(results):
            for result in results:
                self.log_line(result)
            self.log_line("")
            self.set_status("READY", self.accent)
        self.run_adb_task(work, finish)

    def refresh_devices(self):
        if not self.check_binaries() or not hasattr(self, "tree"):
            return
        if self.adb_busy:
            return
        self.adb_busy = True
        self.set_status("SCANNING DEVICES...", self.accent)
        def work():
            return run_cmd([ADB, "devices", "-l"], timeout=15)
        self.run_adb_task(work, self.finish_refresh_devices)

    def finish_refresh_devices(self, result):
        code, out = result
        if code != 0:
            self.log_line("[adb] " + out)
            self.set_status("ADB ERROR", DANGER)
            return
        devices = []
        for line in out.splitlines():
            line = line.strip()
            if not line or line.lower().startswith(("daemon", "*", "list of devices attached")):
                continue
            parts = line.split()
            if len(parts) < 2:
                continue
            serial, state = parts[:2]
            model = ""
            for p in parts[2:]:
                if p.startswith("model:"):
                    model = p.split(":", 1)[1]
                    break
            devices.append((serial, state, model))
        self.populate_devices(devices)

    def populate_devices(self, devices, selected=None):
        if selected is None:
            selected = self.selected_serial()
        self.devices = list(devices)
        self.tree.delete(*self.tree.get_children())
        for serial, state, model in self.devices:
            label = f"{model} ({serial})" if model else serial
            disp = {"device": "READY", "unauthorized": "ALLOW USB DEBUG", "offline": "OFFLINE"}.get(state, state)
            iid = self.tree.insert("", "end", values=(label, disp), tags=(serial,))
            if serial == selected:
                self.tree.selection_set(iid)
        count = sum(1 for _, s, _ in self.devices if s == "device")
        if hasattr(self, "dev_combo"):
            labels = [f"{m} ({s})" if m else s for s, _st, m in self.devices]
            self.dev_combo.configure(values=labels)
            if self.dev_combo.get() not in labels:
                self.dev_combo.set("")
        if count == 0:
            self.dev_hint.configure(text=self.t("empty"))
            self.set_status("NO DEVICES", DANGER)
        else:
            self.dev_hint.configure(text=self.t("found", n=count))
            self.set_status(f"DEVICES: {count}", self.accent)

    def run_adb_task(self, work, callback):
        def worker():
            try:
                result = work()
                self.log_queue.put(("adb_result", callback, result))
            except Exception as error:
                self.log_queue.put(("adb_error", str(error)))
        threading.Thread(target=worker, daemon=True).start()

    def on_select_device(self, _e=None):
        sel = self.selected_serial()
        if sel:
            self.set_status("SELECTED: " + sel, self.accent)
            self._sync_dev_combo(sel)

    def _sync_dev_combo(self, serial):
        """Підставляємо модель пристрою у комбібокс при виборі в дереві."""
        if not hasattr(self, "dev_combo"):
            return
        for s, _st, model in self.devices:
            if s == serial:
                lbl = f"{model} ({serial})" if model else serial
                if self.dev_combo.get() != lbl:
                    self.dev_combo.set(lbl)
                return

    def on_dev_combo(self, _e=None):
        """Вибір моделі у комбібоксі — виділяє пристрій у дереві."""
        label = self.dev_combo.get()
        if not label or not hasattr(self, "tree"):
            return
        for i, (serial, _state, model) in enumerate(self.devices):
            lbl = f"{model} ({serial})" if model else serial
            if lbl == label:
                children = self.tree.get_children()
                if i < len(children):
                    self.tree.selection_set(children[i])
                    self.tree.focus(children[i])
                    self.tree.see(children[i])
                self.set_status("SELECTED: " + serial, self.accent)
                return

    def selected_serial(self):
        cur = self.tree.selection()
        if not cur:
            return None
        item = self.tree.item(cur[0])
        tags = item.get("tags", ())
        if tags:
            return tags[0]
        val = item["values"][0]
        for serial, _state, model in self.devices:
            if val == serial or val.startswith(f"{model} ({serial})"):
                return serial
        return val

    def wifi_connect(self):
        if self.adb_busy or not self.check_binaries():
            return
        address = self.ip_var.get().strip()
        if ":" not in address:
            messagebox.showerror(APP_NAME, self.t("ip_tip"))
            return
        serial = self.selected_serial()
        self.adb_busy = True
        self.set_status("CONNECTING WI-FI...", self.accent)

        def work():
            messages = []
            if serial and "." not in serial and ":" not in serial:
                _, out = run_cmd([ADB, "-s", serial, "tcpip", "5555"], timeout=20)
                messages.append(out)
            code, out = run_cmd([ADB, "connect", address], timeout=20)
            messages.append(out)
            return code, messages

        def finish(result):
            code, messages = result
            for message in messages:
                self.log_line(message)
            self.refresh_devices()
            if code == 0 and any("connected" in message.lower() for message in messages):
                self.set_status("WIFI OK", (22, 163, 74))

        self.run_adb_task(work, finish)

    def wifi_disconnect(self):
        if self.adb_busy or not self.check_binaries():
            return
        self.adb_busy = True
        self.set_status("DISCONNECTING WI-FI...", self.accent)
        def finish(result):
            code, out = result
            self.log_line("[adb] " + (out or "disconnected"))
            self.refresh_devices()
        self.run_adb_task(lambda: run_cmd([ADB, "disconnect"], timeout=15), finish)

    # ---------- Зеркало ----------
    def mirror_running(self):
        return self.proc is not None and self.proc.poll() is None

    def toggle_mirror(self):
        self.stop_mirror() if self.mirror_running() else self.start_mirror()

    def build_command(self, serial, embedded=True):
        cmd = [SCRCPY, "-s", serial]
        res_map = {"NATIVE": "0", "720p": "720", "1080p": "1080", "1440p": "1440"}
        q_map = {"LOW": "2M", "MEDIUM": "4M", "HIGH": "8M", "MAX": "16M"}
        cmd += ["--max-size=" + res_map.get(self.res_var.get(), "1080"),
                "--max-fps=" + self.fps_var.get(),
                "--video-bit-rate=" + q_map.get(self.quality_var.get(), "8M"),
                "--window-title=" + f"{APP_NAME} — {serial}"]
        if embedded:
            cmd += ["--window-borderless", "--no-window-aspect-ratio-lock",
                    "--window-width=506", "--window-height=452"]
        elif self.top_var.get():
            cmd.append("--always-on-top")
        if self.touch_var.get():
            cmd.append("--show-touches")
        if not self.ctrl_var.get():
            cmd.append("--no-control")
        if not self.sound_var.get():
            cmd.append("--no-audio")
        return cmd

    def start_mirror(self):
        if self.mode.get() == "cast":
            self.cast_start_receiver()
            return
        if not self.check_binaries():
            messagebox.showerror(APP_NAME, "scrcpy/adb missing")
            return
        if self.mirror_running():
            return
        serial = self.selected_serial()
        ready = [device for device, state, _model in self.devices if state == "device"]
        if self.mode.get() == "wifi":
            address = self.ip_var.get().strip()
            if address in ready:
                serial = address
            elif not serial:
                wireless = [device for device in ready if ":" in device]
                serial = wireless[0] if len(wireless) == 1 else address
        elif not serial and len(ready) == 1:
            serial = ready[0]
        if not serial:
            messagebox.showwarning(APP_NAME, self.t("empty"))
            return
        self.android_serial = serial
        self.android_retry_used = False
        self.clear_log()
        self.launch_android(serial, embedded=True)

    def launch_android(self, serial, embedded):
        self.android_external = not embedded
        self.android_attached_at = 0.0
        self.inject_reported = False
        cmd = self.build_command(serial, embedded=embedded)
        self.log_line("▶ START: " + " ".join(cmd[1:]))
        try:
            # Device discovery and scrcpy must use the same adb executable/server.
            environment = dict(os.environ, ADB=ADB)
            self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                         text=True, encoding="utf-8", errors="replace", bufsize=1,
                                         creationflags=subprocess.CREATE_NO_WINDOW, env=environment)
        except OSError as error:
            messagebox.showerror(APP_NAME, str(error))
            self.proc = None
            return
        threading.Thread(target=self.read_output, args=(self.proc,), daemon=True).start()
        self.android_deadline = time.monotonic() + 30
        self.android_topmost = bool(self.root.attributes("-topmost"))
        if embedded and self.top_var.get():
            self.root.attributes("-topmost", True)
        self.nav_go("home", "devices")
        self.sync_start_buttons()
        self.set_status("ANDROID CONNECTING...", self.accent)
        if embedded:
            self.root.after(100, lambda proc=self.proc: self.poll_android_window(proc))

    def update_android_host(self):
        visible = (self.mirror_running() and not self.android_external and self.active_page == "devices"
                   and self.root.state() not in ("withdrawn", "iconic"))
        if visible:
            background = self.page_bg_hex("devices", 800, 36)
            self.android_panel.configure(bg=background)
            self.android_header.configure(text=self.t("android_screen"), bg=background, fg=hx(INK))
            self.android_wait_lbl.configure(text=self.t("android_connecting"))
            pw, ph = self.preview_size()
            self.android_panel.place(x=TAB_X + 536, y=TAB_Y + 4, width=pw+34, height=ph+86)
            self.android_header.place_configure(width=pw)
            self.android_host.place_configure(width=pw, height=ph)
            self.android_panel.lift()
            self.android_panel.update_idletasks()
            if self.android_embed.valid():
                self.android_wait_lbl.place_forget()
                self.android_embed.resize()
                if self.blur_on:
                    self.apply_blur()
            else:
                self.android_wait_lbl.place(relx=.5, rely=.5, anchor="center")
        else:
            # Hiding the native parent also hides its child. Do not send SDL a hide event.
            self.android_panel.place_forget()
            if self.blur_overlay is not None:
                self.blur_overlay.destroy()
                self.blur_overlay = None

    def poll_android_window(self, proc):
        if self.proc is not proc or not self.mirror_running() or self.android_external:
            return
        hwnd = self.android_embed.locate(proc.pid, f"{APP_NAME} — ")
        if hwnd is None and time.monotonic() < self.android_deadline:
            self.root.after(100, lambda: self.poll_android_window(proc))
            return
        try:
            if hwnd is None:
                raise RuntimeError("scrcpy display did not become ready")
            self.android_embed.attach(hwnd, proc.pid)
            self.android_attached_at = time.monotonic()
            self.update_android_host()
            self.set_status("MIRRORING", (22, 163, 74))
        except (OSError, RuntimeError) as error:
            self.log_line("[scrcpy] " + str(error))
            # Restore a usable renderer in place rather than disconnecting the phone.
            if self.android_embed.detach() or self.android_embed.locate(proc.pid, f"{APP_NAME} — "):
                self.android_external = True
                self.android_retry_used = True
                self.clear_android_host()
                self.set_status("MIRRORING · COMPATIBILITY MODE", self.accent)
                return
            self.retry_android_external()

    def retry_android_external(self):
        if self.android_retry_used or self.android_serial is None:
            self.stop_mirror()
            self.set_status("ANDROID ERROR", DANGER)
            return
        self.android_retry_used = True
        self.log_line("[scrcpy] retrying in compatibility mode")
        serial = self.android_serial
        self.stop_mirror()
        self.launch_android(serial, embedded=False)

    def clear_android_host(self):
        self.android_embed.clear()
        self.android_panel.place_forget()
        if self.android_topmost is not None:
            self.root.attributes("-topmost", self.android_topmost)
            self.android_topmost = None
        if self.blur_overlay is not None:
            self.blur_overlay.destroy()
            self.blur_overlay = None

    def read_output(self, proc):
        tail = []
        log_file = None
        try:
            log_path = APPEARANCE_CONFIG.parent / "android-session.log"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_file = log_path.open("a", encoding="utf-8")
            log_file.write(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} scrcpy PID {proc.pid} ---\n")
        except OSError:
            pass
        try:
            for line in proc.stdout:
                line = line.rstrip()
                if not line:
                    continue
                tail.append(line)
                tail = tail[-12:]
                if log_file is not None:
                    try:
                        log_file.write(line + "\n")
                        log_file.flush()
                    except OSError:
                        log_file.close()
                        log_file = None
                self.log_queue.put(("android_log", proc, line))
                low = line.lower()
                if "inject_events" in low or "usb debugging (security settings)" in low:
                    self.log_queue.put(("inject_error", proc))
        except (OSError, ValueError) as error:
            tail.append(str(error))
        finally:
            code = proc.wait()
            if log_file is not None:
                try:
                    log_file.write(f"Exit code: {code}\n")
                except OSError:
                    pass
                finally:
                    log_file.close()
            self.log_queue.put(("proc_exited", proc, code, tail))

    def pump_log(self):
        try:
            while True:
                msg = self.log_queue.get_nowait()
                if isinstance(msg, tuple) and msg[0] == "proc_exited":
                    if self.proc is msg[1]:
                        code, tail = msg[2], msg[3]
                        early = (self.android_attached_at and time.monotonic() - self.android_attached_at < 6)
                        self.proc = None
                        self.clear_android_host()
                        self.sync_start_buttons()
                        if early and not self.android_external and not self.android_retry_used:
                            self.retry_android_external()
                        elif code:
                            self.set_status("ANDROID ERROR", DANGER)
                            self.log_line(f"■ scrcpy exit code: {code}")
                            messagebox.showerror(APP_NAME, "\n".join(tail[-6:]) or f"scrcpy exited: {code}")
                        else:
                            self.set_status("STOPPED", self.accent)
                            self.log_line("■ Session finished.")
                elif isinstance(msg, tuple) and msg[0] == "android_log":
                    if self.proc is msg[1]:
                        self.log_line(msg[2])
                elif isinstance(msg, tuple) and msg[0] == "inject_error":
                    if self.proc is msg[1] and not self.inject_reported:
                        self.inject_reported = True
                        self.show_inject_help()
                elif isinstance(msg, tuple) and msg[0] == "cast_result":
                    self.finish_cast_receiver(msg[1])
                elif isinstance(msg, tuple) and msg[0] == "adb_result":
                    self.adb_busy = False
                    msg[1](msg[2])
                elif isinstance(msg, tuple) and msg[0] == "adb_error":
                    self.adb_busy = False
                    self.log_line(msg[1])
                    self.set_status("ADB ERROR", DANGER)
                elif isinstance(msg, tuple) and msg[0] == "update_release":
                    self.handle_release(msg[1])
                elif isinstance(msg, tuple) and msg[0] == "update_check_error":
                    self.update_check_error(msg[1])
                elif isinstance(msg, tuple) and msg[0] == "update_ready":
                    self.update_ready(msg[1])
                elif isinstance(msg, tuple) and msg[0] == "update_error":
                    self.update_busy = False
                    messagebox.showerror(APP_NAME, str(msg[1]))
                else:
                    self.log_line(msg)
        except queue.Empty:
            pass
        self.after_id = self.root.after(120, self.pump_log)

    def show_inject_help(self):
        ans = messagebox.askyesno(APP_NAME, self.t("help_text"))
        if ans:
            if self.ctrl_var.get():
                self.flip_toggle(self.ctrl_var, "ctrl")
            self.stop_mirror()
            self.root.after(400, self.start_mirror)

    def stop_mirror(self):
        if self.proc is not None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=5)
            except Exception:  # noqa: BLE001
                try:
                    self.proc.kill()
                except Exception:  # noqa: BLE001
                    pass
        self.proc = None
        self.clear_android_host()
        self.sync_start_buttons()
        self.set_status("READY", self.accent)

    # ---------- Оновлення ----------
    def open_releases(self):
        import webbrowser
        cfg = self.load_update_config()
        webbrowser.open(f"https://github.com/{cfg.get('owner','')}/{cfg.get('repo','CastScreen')}/releases")

    def load_update_config(self):
        cfg = {"owner": "", "repo": "CastScreen"}
        try:
            if os.path.isfile(UPDATE_CONFIG):
                with open(UPDATE_CONFIG, "r", encoding="utf-8") as f:
                    cfg.update(json.load(f))
        except Exception:  # noqa: BLE001
            pass
        return cfg

    def check_updates(self):
        if self.update_busy:
            return
        self.nav_go("update", "update")
        cfg = self.load_update_config()
        owner, repo = cfg.get("owner", ""), cfg.get("repo", "CastScreen")
        if not owner:
            messagebox.showinfo(APP_NAME, self.t("no_owner"))
            return
        self.update_busy = True
        self.set_status("CHECKING...", self.accent)
        threading.Thread(target=self.fetch_release, args=(owner, repo), daemon=True).start()

    def fetch_release(self, owner, repo):
        try:
            data = update_service.latest_release(owner, repo)
            self.log_queue.put(("update_release", data))
        except Exception as error:
            self.log_queue.put(("update_check_error", str(error)))

    def update_check_error(self, error):
        self.update_busy = False
        self.set_status("UPDATE ERROR", DANGER)
        messagebox.showerror(APP_NAME, error)

    def handle_release(self, data):
        tag = data.get("tag_name", "")
        self.show_latest_release(tag)
        self.update_busy = False
        self.set_status("READY", self.accent)
        if ver_tuple(tag) <= ver_tuple(APP_VERSION):
            messagebox.showinfo(APP_NAME, self.t("up_to_date", v=APP_VERSION))
        else:
            self.pending_version = tag
            if messagebox.askyesno(APP_NAME, self.t("new_version", v=tag, c=APP_VERSION)):
                self.start_update_download(data)

    def show_latest_release(self, tag):
        self._ensure_page("update")
        self.latest_lbl.configure(text=f"{self.t('latest')}: {tag}")

    def start_update_download(self, release):
        tag = release["tag_name"]
        asset = next((a for a in release.get("assets", []) if a["name"].lower().endswith(".zip")), None)
        if asset is None:
            messagebox.showerror(APP_NAME, "No ZIP asset")
            return
        self.update_busy = True
        self.set_status("DOWNLOADING...", self.accent)
        self._ensure_page("update")
        self.update_log_line("⬇ " + asset["name"])
        threading.Thread(target=self.download_worker, args=(asset["browser_download_url"], tag), daemon=True).start()

    def download_worker(self, url, tag):
        try:
            directory = update_service.download_release(url, tag)
            self.log_queue.put(("update_ready", directory))
        except Exception as error:
            self.log_queue.put(("update_error", str(error)))

    def update_ready(self, app_dir):
        self.update_busy = False
        if not messagebox.askyesno(APP_NAME, self.t("update_ready_q")):
            threading.Thread(target=update_service.cleanup_download, args=(Path(app_dir).parent,), daemon=True).start()
            self.set_status("UPDATE CANCELED", self.accent)
            return
        tag = self.pending_version
        try:
            subprocess.Popen([str(Path(app_dir) / "CastScreen.exe"), "--apply-update", ROOT, tag, str(os.getpid())],
                             cwd=app_dir, creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NO_WINDOW)
        except OSError as error:
            self.update_check_error(str(error))
            return
        self.quit_app()

    def show_help(self):
        win = tk.Toplevel(self.root)
        win.title(self.t("help_title"))
        win.geometry("680x600")
        win.resizable(False, False)
        bgc = mix(self.accent, (255, 255, 255), 0.93) if self.design == "glass" else BG
        win.configure(bg=hx(bgc))
        title = tk.Label(win, text=self.t("help_title"), fg=hx(INK), bg=hx(bgc),
                         font=("Segoe UI Semibold", 15), anchor="w")
        title.place(x=20, y=14)
        bg = Image.new("RGBA", (648, 478), tuple(bgc) + (255,))
        box = GlassLog(win, self, bg, 16, 56, 648, 478, radius=14, font=("Segoe UI", 10))
        box.configure(state="normal")
        box.insert("1.0", self.t("help_text"))
        box.configure(state="disabled")
        close = self.text_btn("help_ok", "OK", 120, 36, win.destroy, None, win,
                              bg=hx(bgc), font_size=11)
        close.place(x=544, y=548)
        try:
            win.transient(self.root)
            win.grab_set()
            win.focus_set()
        except Exception:  # noqa: BLE001
            pass

_SINGLE_MUTEX = None


def acquire_single_instance():
    """Тільки одне вікно: якщо CastScreen вже запущений — показуємо його
    (навіть якщо воно приховане в трей) і виходимо."""
    global _SINGLE_MUTEX
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
        k32.CreateMutexW.restype = ctypes.c_void_p
        handle = k32.CreateMutexW(None, False, "CastScreen_2_SingleInstance_Mutex")
        if ctypes.get_last_error() != 183:  # ERROR_ALREADY_EXISTS — вікна ще немає
            _SINGLE_MUTEX = (k32, handle)   # тримає м'ютекс живим до кінця процесу
            return True
    except Exception:  # noqa: BLE001
        return True
    # Друга копія — виводимо на передній план уже відкрите вікно
    try:
        u = ctypes.windll.user32
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        u.GetWindowTextLengthW.argtypes = [ctypes.c_void_p]
        u.GetWindowTextLengthW.restype = ctypes.c_int
        u.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
        u.GetWindowTextW.restype = ctypes.c_int
        u.IsWindowVisible.argtypes = [ctypes.c_void_p]
        u.IsWindowVisible.restype = ctypes.c_bool
        u.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.wintypes.RECT)]
        u.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p,
                                               ctypes.POINTER(ctypes.wintypes.DWORD)]
        u.GetWindowThreadProcessId.restype = ctypes.wintypes.DWORD
        u.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
        u.SetForegroundWindow.argtypes = [ctypes.c_void_p]
        u.BringWindowToTop.argtypes = [ctypes.c_void_p]
        u.SwitchToThisWindow.argtypes = [ctypes.c_void_p, ctypes.c_bool]
        u.keybd_event.argtypes = [ctypes.c_ubyte, ctypes.c_ubyte, ctypes.wintypes.DWORD,
                                  ctypes.c_void_p]
        k32.OpenProcess.argtypes = [ctypes.wintypes.DWORD, ctypes.c_bool, ctypes.wintypes.DWORD]
        k32.OpenProcess.restype = ctypes.c_void_p
        k32.QueryFullProcessImageNameW.argtypes = [ctypes.c_void_p, ctypes.wintypes.DWORD,
                                                   ctypes.c_wchar_p,
                                                   ctypes.POINTER(ctypes.wintypes.DWORD)]
        k32.QueryFullProcessImageNameW.restype = ctypes.c_bool
        k32.CloseHandle.argtypes = [ctypes.c_void_p]

        def same_exe(pid):
            if not pid or pid == os.getpid():
                return False
            hp = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
            if not hp:
                return False
            try:
                buf = ctypes.create_unicode_buffer(1024)
                size = ctypes.wintypes.DWORD(1024)
                if not k32.QueryFullProcessImageNameW(hp, 0, buf, ctypes.byref(size)):
                    return False
                return os.path.normcase(buf.value) == os.path.normcase(sys.executable)
            finally:
                k32.CloseHandle(hp)

        found = []
        EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

        def cb(hwnd, _lparam):
            n = u.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                u.GetWindowTextW(hwnd, buf, n + 1)
                if buf.value.startswith("CastScreen"):
                    pid = ctypes.wintypes.DWORD()
                    u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                    rect = ctypes.wintypes.RECT()
                    u.GetWindowRect(hwnd, ctypes.byref(rect))
                    big = rect.right - rect.left > 200 and rect.bottom - rect.top > 200
                    if big and same_exe(pid.value):
                        found.append((bool(u.IsWindowVisible(hwnd)), hwnd))
            return True

        u.EnumWindows(EnumProc(cb), 0)
        found.sort(key=lambda item: not item[0])  # спершу видимі, потім приховані в треї
        if found:
            h = found[0][1]
            # Alt знімає блокування Windows на вивід чужого вікна на передній план
            u.keybd_event(0x12, 0, 0, 0)
            u.ShowWindow(h, 9)               # SW_RESTORE — показує навіть приховане в трей
            u.SetForegroundWindow(h)
            u.BringWindowToTop(h)
            u.keybd_event(0x12, 0, 2, 0)
            u.SwitchToThisWindow(h, True)
    except Exception:  # noqa: BLE001
        pass
    return False


def main():
    if len(sys.argv) == 5 and sys.argv[1] == "--apply-update":
        update_service.run_installer(ROOT, sys.argv[2], sys.argv[3], sys.argv[4])
        return
    if not acquire_single_instance():
        return
    root = tk.Tk()
    App(root)
    if len(sys.argv) == 3 and sys.argv[1] == "--cleanup-update":
        threading.Thread(target=update_service.cleanup_download, args=(sys.argv[2],), daemon=True).start()
    root.mainloop()


if __name__ == "__main__":
    main()
