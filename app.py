# -*- coding: utf-8 -*-
"""
CastScreen 2.2 — Android + iOS дзеркалінг без водяного знака.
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

import pystray
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageTk

APP_NAME = "CastScreen"
APP_VERSION = "2.2"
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
        "blur_on": "БЛЮР: УВІМКН.", "blur_off": "БЛЮР: ВИМКН.",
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
ADB = os.path.join(ADB_DIR, "adb.exe")
ICO = os.path.join(ROOT, "castscreen.ico")
UPDATE_CONFIG = os.path.join(ROOT, "update_config.json")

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


def icon(d, kind, x, y, color, size=18):
    c = color
    w = 1 if size < 18 else 2
    if kind == "refresh":
        d.arc((x - 7, y - 7, x + 7, y + 7), 40, 330, fill=c, width=w)
        d.polygon([(x + 8, y - 5), (x + 4, y - 8), (x + 7, y - 1)], fill=c)
    elif kind == "help":
        d.ellipse((x - 8, y - 8, x + 8, y + 8), outline=c, width=w)
        d.text((x, y), "?", font=font(13, True), fill=c, anchor="mm")
    elif kind == "update":
        d.line((x, y + 8, x, y - 4), fill=c, width=w)
        d.polygon([(x, y - 9), (x - 5, y - 3), (x + 5, y - 3)], fill=c)
        d.line((x - 8, y + 8, x + 8, y + 8), fill=c, width=w)
    elif kind == "tray":
        d.rectangle((x - 8, y - 7, x + 8, y + 4), outline=c, width=w)
        d.line((x - 4, y + 1, x, y + 5, x + 4, y + 1), fill=c, width=w)
    elif kind == "quit":
        d.line((x - 6, y - 6, x + 6, y + 6), fill=c, width=w)
        d.line((x + 6, y - 6, x - 6, y + 6), fill=c, width=w)
    elif kind == "sound":
        d.polygon([(x - 8, y - 3), (x - 4, y - 3), (x + 1, y - 8),
                   (x + 1, y + 8), (x - 4, y + 3), (x - 8, y + 3)], fill=c)
        d.arc((x + 1, y - 5, x + 8, y + 5), 300, 60, fill=c, width=w)
    elif kind == "control":
        d.polygon([(x - 6, y - 8), (x + 6, y), (x, y + 1), (x + 3, y + 8)], fill=c)
    elif kind == "ontop":
        d.rectangle((x - 8, y - 6, x + 4, y + 4), outline=c, width=w)
        d.rectangle((x - 3, y - 2, x + 9, y + 8), outline=c, width=w)
    elif kind == "touch":
        d.ellipse((x - 5, y - 6, x + 5, y + 4), outline=c, width=w)
        d.line((x, y + 4, x, y + 9), fill=c, width=w)
        d.line((x - 4, y + 8, x + 4, y + 8), fill=c, width=w)
    elif kind == "phone":
        d.rounded_rectangle((x - 6, y - 9, x + 6, y + 9), radius=3, outline=c, width=w)
        d.line((x - 3, y - 6, x + 3, y - 6), fill=c, width=w)
        d.ellipse((x - 1, y + 6, x + 1, y + 8), fill=c)
    elif kind == "plug":
        d.line((x - 8, y, x + 3, y), fill=c, width=w)
        d.rectangle((x + 3, y - 4, x + 7, y + 4), outline=c, width=w)
        d.line((x + 7, y - 2, x + 9, y - 2), fill=c, width=w)
        d.line((x + 7, y + 2, x + 9, y + 2), fill=c, width=w)
    elif kind == "wifi":
        d.arc((x - 9, y - 5, x + 9, y + 9), 200, 340, fill=c, width=w)
        d.arc((x - 5, y - 1, x + 5, y + 7), 200, 340, fill=c, width=w)
        d.ellipse((x - 2, y + 4, x + 2, y + 8), fill=c)
    elif kind == "sliders":
        for dy in (-5, 0, 5):
            d.line((x - 8, y + dy, x + 8, y + dy), fill=c, width=w)
            d.ellipse((x + 2, y + dy - 3, x + 8, y + dy + 3), outline=c, width=w)
    elif kind == "list":
        for dy in (-5, 0, 5):
            d.ellipse((x - 7, y + dy - 2, x - 3, y + dy + 2), fill=c)
            d.line((x, y + dy, x + 8, y + dy), fill=c, width=w)
    elif kind == "clear":
        d.rectangle((x - 6, y - 4, x + 6, y + 8), outline=c, width=w)
        d.line((x - 8, y - 4, x + 8, y - 4), fill=c, width=w)
        d.line((x - 2, y - 7, x + 2, y - 7), fill=c, width=w)
    elif kind == "play":
        d.polygon([(x - 5, y - 8), (x + 8, y), (x - 5, y + 8)], fill=c)
    elif kind == "stop":
        d.rectangle((x - 7, y - 7, x + 7, y + 7), fill=c)
    elif kind == "check":
        d.line((x - 6, y, x - 1, y + 5, x + 7, y - 6), fill=c, width=2)
    elif kind in ("blur", "eye"):
        d.ellipse((x - 9, y - 5, x + 9, y + 5), outline=c, width=w)
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=c)
        if kind == "blur":
            d.line((x - 9, y + 6, x + 9, y - 6), fill=c, width=2)
    elif kind == "globe":
        d.ellipse((x - 8, y - 8, x + 8, y + 8), outline=c, width=w)
        d.line((x - 8, y, x + 8, y), fill=c, width=w)
        d.ellipse((x - 3, y - 8, x + 3, y + 8), outline=c, width=w)
    elif kind == "palette":
        d.ellipse((x - 8, y - 8, x + 2, y + 2), outline=c, width=w)
        d.ellipse((x + 1, y - 6, x + 9, y + 2), outline=c, width=w)
        d.ellipse((x - 3, y + 1, x + 5, y + 9), outline=c, width=w)
    elif kind == "monitor":
        d.rectangle((x - 8, y - 7, x + 8, y + 5), outline=c, width=w)
        d.line((x - 3, y + 5, x + 3, y + 5), fill=c, width=w)
        d.line((x, y + 5, x, y + 8), fill=c, width=w)
    elif kind == "gauge":
        d.arc((x - 8, y - 8, x + 8, y + 8), 150, 390, fill=c, width=w)
        d.line((x, y, x + 5, y - 5), fill=c, width=w)
    elif kind == "bar":
        for i, hh in enumerate((4, 7, 10, 13)):
            d.rectangle((x - 8 + i * 5, y + 6 - hh, x - 5 + i * 5, y + 6), fill=c)
    else:
        d.ellipse((x - 4, y - 4, x + 4, y + 4), outline=c, width=w)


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
        self.lang = "uk"
        self.theme = "blue"
        self.design = "glass"
        self.platform = "android"
        self.ios_receiver = None
        self.ios_settings_obj = None
        self.ios_frame = None
        self.ios_frame_lock = threading.Lock()
        self.ios_event_queue = queue.Queue()
        self.ios_status_kind = "off"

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
        root.resizable(False, False)
        root.configure(bg=hx(BG))
        root.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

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
    def card(self, d, box):
        x0, y0, x1, y1 = box
        if self.design == "matte":
            # Плоский «матовий» стиль — суцільна біла панель
            d.rounded_rectangle(box, radius=10, fill=(255, 255, 255, 255),
                                outline=(226, 230, 236, 255), width=1)
            return
        # Скляна тінь + напівпрозора біла панель
        d.rounded_rectangle((x0, y0 + 3, x1, y1 + 3), radius=10,
                            fill=(120, 135, 155, 70))
        d.rounded_rectangle(box, radius=10, fill=(255, 255, 255, 232),
                            outline=(255, 255, 255, 245), width=1)
        d.line((x0 + 14, y0 + 1, x1 - 14, y0 + 1), fill=(255, 255, 255, 255), width=1)

    def page_header(self, d, x, y, kind, text):
        icon(d, kind, x + 8, y + 8, self.accent, 16)
        d.text((x + 22, y), text, font=font(12, True), fill=INK)
        d.line((x + 22, y + 18, x + 210, y + 18), fill=(232, 235, 239), width=1)

    def glass_base(self, w, h):
        """Світлий градієнт з м'якими кольоровими плямами — стиль «скло» як на iPhone."""
        key = (w, h, self.accent)
        cache = getattr(self, "_glass_cache", None)
        if cache is None:
            cache = self._glass_cache = {}
        if key in cache:
            return cache[key].copy()
        img = Image.new("RGB", (w, h), (238, 242, 248))
        d = ImageDraw.Draw(img)
        top, bottom = (245, 248, 252), (228, 234, 243)
        for y in range(h):
            t = y / max(h - 1, 1)
            c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            d.line((0, y, w, y), fill=c)
        pastel = tuple(int(self.accent[i] * 0.25 + 255 * 0.75) for i in range(3))
        blobs = [
            (int(-w * 0.10), int(-h * 0.15), int(w * 0.42), int(h * 0.45), pastel),
            (int(w * 0.55), int(h * 0.50), int(w * 1.15), int(h * 1.25), (206, 226, 250)),
            (int(w * 0.28), int(h * 0.72), int(w * 0.78), int(h * 1.18), (226, 237, 252)),
        ]
        for x0, y0, x1, y1, col in blobs:
            d.ellipse((x0, y0, x1, y1), fill=col)
        img = img.filter(ImageFilter.GaussianBlur(max(30, max(w, h) // 14)))
        cache[key] = img
        return img.copy()

    def bg_color_at(self, x, y):
        """Колір фону в точці — щоб віджети з суцільним bg зливалися зі «склом»."""
        img = getattr(self, "root_bg_pil", None)
        if img is None:
            return hx(BG)
        try:
            px = img.getpixel((max(0, min(W - 1, x)), max(0, min(H - 1, y))))
            return "#%02x%02x%02x" % px
        except Exception:  # noqa: BLE001
            return hx(BG)

    def build_root_background(self):
        if self.design == "glass":
            img = self.glass_base(W, H)
        else:
            img = Image.new("RGB", (W, H), BG)
            db = ImageDraw.Draw(img)
            for x in range(0, W, 40):
                db.line((x, 0, x, H), fill=GRID, width=1)
            for y in range(0, H, 40):
                db.line((0, y, W, y), fill=GRID, width=1)
        d = ImageDraw.Draw(img)
        f = font(26, True)
        d.text((28, 12), "CAST", font=f, fill=INK)
        d.text((28 + d.textlength("CAST", font=f), 12), "SCREEN", font=f, fill=self.accent)
        d.text((30, 48), self.t("sub"), font=font(11), fill=MUTED)
        d.line((28, 132, 1092, 132), fill=BORDER, width=1)
        for x, text, col in [(1120, f"v{APP_VERSION}", self.accent),
                             (1200, f"SCRCPY {SCRCPY_VERSION}", INK),
                             (1300, "NO WATERMARK", (22, 163, 74))]:
            fw = font(10, True)
            w = int(d.textlength(text, font=fw)) + 22
            d.rounded_rectangle((x, 24, x + w, 48), radius=12, fill=WHITE, outline=col, width=1)
            d.text((x + 11, 30), text, font=fw, fill=col)
        self.root_bg_pil = img
        self.set_bg("root", img)

    def set_bg(self, key, pil):
        self.imgs[key] = ImageTk.PhotoImage(pil)
        if key == "root":
            if hasattr(self, "root_bg_lbl"):
                self.root_bg_lbl.destroy()
            self.root_bg_lbl = tk.Label(self.root, image=self.imgs[key], bd=0)
            self.root_bg_lbl.place(x=0, y=0)

    def build_toolbar(self):
        if hasattr(self, "toolbar"):
            for w in self.toolbar.values():
                w.destroy()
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
            btn = self.icon_btn("tool_" + key, kind, cmd, self.t(tipkey))
            btn.place(x=28 + i * 54, y=80)
            self.toolbar[key] = btn
            self.tips[key] = btn
        # Перемикач ANDROID | IOS (правий верхній кут)
        self.photo("plat", self.platform_pil(self.platform))
        self.plat_lbl = tk.Label(self.root, image=self.imgs["plat"], bd=0, cursor="hand2")
        self.plat_lbl.place(x=1144, y=78)
        self.plat_lbl.bind("<Button-1>", self.on_platform_click)
        ToolTip(self.plat_lbl, self.t("plat_tip"))
        self.toolbar["plat"] = self.plat_lbl

    def platform_pil(self, active):
        img = Image.new("RGBA", (196, 34), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        pale = tuple(int(self.accent[i] * 0.15 + 255 * 0.85) for i in range(3))
        for i, label in enumerate(("ANDROID", "IOS")):
            x = i * 100
            on = active == label.lower()
            d.rounded_rectangle((x, 0, x + 92, 33), radius=8,
                                fill=pale if on else WHITE,
                                outline=self.accent if on else BORDER, width=1)
            d.text((x + 46, 17), label, font=font(10, True),
                   fill=self.accent if on else MUTED, anchor="mm")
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
        if hasattr(self, "status"):
            self.status.destroy()
            self.bin_status.destroy()
        if self.design == "glass":
            sb_bg = self.bg_color_at(300, 700)
        else:
            sb_bg = hx(BG)
        self.status = tk.Label(self.root, text="READY", fg=hx(self.accent), bg=sb_bg,
                               font=("Segoe UI", 9), anchor="w")
        self.status.place(x=28, y=692, width=560)
        self.bin_status = tk.Label(self.root, text="", fg=hx(MUTED), bg=sb_bg,
                                   font=("Segoe UI", 9), anchor="e")
        self.bin_status.place(x=1000, y=692, width=340)

    def photo(self, key, pil):
        self.imgs[key] = ImageTk.PhotoImage(pil.convert("RGBA"))
        return self.imgs[key]

    def icon_btn(self, key, kind, cmd, tip=None, master=None):
        m = master or self.root
        def make(hover):
            img = Image.new("RGBA", (44, 44), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((0, 0, 43, 43), radius=8,
                                fill=(232, 236, 241) if hover else WHITE, outline=BORDER, width=1)
            icon(d, kind, 22, 22, self.accent, 18)
            return img
        self.photo(key + "_n", make(False))
        self.photo(key + "_h", make(True))
        lbl = tk.Label(m, image=self.imgs[key + "_n"], bd=0, cursor="hand2")
        lbl.bind("<Enter>", lambda e: lbl.configure(image=self.imgs[key + "_h"]))
        lbl.bind("<Leave>", lambda e: lbl.configure(image=self.imgs[key + "_n"]))
        lbl.bind("<Button-1>", lambda e: cmd())
        if tip:
            ToolTip(lbl, tip)
        return lbl

    def text_btn(self, key, text, w, h, cmd, kind=None, master=None, tip=None, dark=False):
        m = master or self.root
        def make(hover):
            img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            if dark:
                bg = (48, 55, 66) if hover else INK
                fg, border = WHITE, INK
            else:
                bg = (232, 236, 241) if hover else WHITE
                fg, border = INK, BORDER
            d.rounded_rectangle((0, 0, w - 1, h - 1), radius=7, fill=bg, outline=border, width=1)
            if kind:
                icon(d, kind, 16, h // 2, fg, 16)
                tw = d.textlength(text, font=font(11, True))
                d.text((w // 2 + 8, h // 2), text, font=font(11, True), fill=fg, anchor="lm")
            else:
                d.text((w // 2, h // 2), text, font=font(11, True), fill=fg, anchor="mm")
            return img
        self.photo(key + "_n", make(False))
        self.photo(key + "_h", make(True))
        lbl = tk.Label(m, image=self.imgs[key + "_n"], bd=0, cursor="hand2")
        lbl.bind("<Enter>", lambda e: lbl.configure(image=self.imgs[key + "_h"]))
        lbl.bind("<Leave>", lambda e: lbl.configure(image=self.imgs[key + "_n"]))
        lbl.bind("<Button-1>", lambda e: cmd())
        if tip:
            ToolTip(lbl, tip)
        return lbl

    def toggle_pil(self, on):
        img = Image.new("RGBA", (52, 26), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        pale = tuple(int(self.accent[i] * 0.15 + 255 * 0.85) for i in range(3))
        if on:
            d.rounded_rectangle((0, 0, 51, 25), radius=12, fill=pale, outline=self.accent, width=1)
            d.ellipse((29, 4, 47, 22), fill=self.accent)
        else:
            d.rounded_rectangle((0, 0, 51, 25), radius=12, fill=(245, 247, 249), outline=BORDER, width=1)
            d.ellipse((4, 4, 22, 22), fill=(160, 168, 178))
        return img

    def segmented_pil(self, active):
        img = Image.new("RGBA", (488, 34), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        pale = tuple(int(self.accent[i] * 0.15 + 255 * 0.85) for i in range(3))
        items = [(self.t("usb"), "plug", active == "usb"),
                 (self.t("wifi"), "wifi", active == "wifi"),
                 (self.t("cast"), "monitor", active == "cast")]
        for i, (label, kind, on) in enumerate(items):
            x = i * 162
            d.rounded_rectangle((x, 0, x + 156, 33), radius=7,
                                fill=pale if on else WHITE, outline=self.accent if on else BORDER, width=1)
            icon(d, kind, x + 16, 17, self.accent if on else MUTED, 14)
            d.text((x + 30, 17), label, font=font(9, True),
                   fill=self.accent if on else MUTED, anchor="lm")
        return img

    def start_pil(self, running, w=1040):
        img = Image.new("RGBA", (w, 60), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        f = font(19, True)
        text = self.t("stop") if running else self.t("start")
        tw = d.textlength(text, font=f)
        total = 26 + 6 + tw
        x0 = (w - total) / 2
        icx = int(x0 + 10)
        tx = x0 + 26
        if running:
            d.rounded_rectangle((0, 0, w - 1, 59), radius=8, fill=(250, 240, 240), outline=DANGER, width=2)
            icon(d, "stop", icx, 30, DANGER, 20)
            d.text((tx, 30), text, font=f, fill=DANGER, anchor="lm")
        else:
            d.rounded_rectangle((0, 0, w - 1, 59), radius=8, fill=self.accent, outline=self.accent, width=1)
            icon(d, "play", icx, 30, WHITE, 20)
            d.text((tx, 30), text, font=f, fill=WHITE, anchor="lm")
        return img

    def sync_start_buttons(self):
        """Синхронізує кнопки «ПОЧАТИ ПОКАЗ» на сторінках «Пристрої» і «Графіка»."""
        running = self.mirror_running()
        k1 = "start_r" if running else "start_n"
        k2 = "start2_r" if running else "start2_n"
        if hasattr(self, "start_lbl"):
            self.start_lbl.configure(image=self.imgs[k1])
        if hasattr(self, "start_lbl2"):
            self.start_lbl2.configure(image=self.imgs[k2])

    def blur_btn_pil(self, on):
        text = self.t("blur_on") if on else self.t("blur_off")
        img = Image.new("RGBA", (240, 36), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        col = self.accent if on else INK
        fill = tuple(int(self.accent[i] * 0.15 + 255 * 0.85) for i in range(3)) if on else WHITE
        d.rounded_rectangle((0, 0, 239, 35), radius=7, fill=fill, outline=col, width=1)
        icon(d, "blur", 20, 18, col, 16)
        d.text((36, 18), text, font=font(10, True), fill=col, anchor="lm")
        return img

    # ---------- Бічне меню ----------
    def sidebar_item_pil(self, text, kind, active, badge=False):
        # Легке «скло» як на iPhone (або плоский матовий стиль)
        w, h = 204, 36
        glass = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glass, "RGBA")
        pale = tuple(int(self.accent[i] * 0.12 + 255 * 0.88) for i in range(3))
        if self.design == "matte":
            base_col = pale + (255,) if active else (234, 238, 243, 255)
            for x in range(w):
                gd.line((x, 0, x, h), fill=base_col)
        else:
            for x in range(w):
                t = x / max(w - 1, 1)
                if active:
                    c0 = tuple(int(pale[i] + (self.accent[i] - pale[i]) * 0.08 * t)
                               for i in range(3))
                else:
                    c0 = (252 - int(8 * t), 253 - int(7 * t), 255 - int(4 * t))
                gd.line((x, 0, x, h), fill=c0 + (245 if active else 212,))
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=9, fill=255)
        glass.putalpha(mask)
        d = ImageDraw.Draw(glass, "RGBA")
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=9,
                            outline=(255, 255, 255, 235 if active else 150), width=1)
        if active:
            d.rounded_rectangle((0, 6, 3, 29), radius=1, fill=self.accent + (255,))
        col = self.accent + (255,) if active else (120, 128, 140, 255)
        icon(d, kind, 20, 18, col, 15)
        d.text((38, 18), text, font=font(10, True),
               fill=(self.accent + (255,)) if active else (74, 82, 94, 255), anchor="lm")
        if badge:
            d.rounded_rectangle((152, 9, 198, 27), radius=9,
                                fill=(22, 163, 74, 235), outline=(22, 163, 74, 255), width=1)
            d.text((175, 18), self.t("beta"), font=font(8, True),
                   fill=(255, 255, 255, 255), anchor="mm")
        return glass

    def build_sidebar(self):
        if self.design == "glass":
            sb_bg = self.bg_color_at(SIDE_X + SIDE_W // 2, SIDE_Y + SIDE_H // 2)
        else:
            sb_bg = "#e4e8ee"
        self.sidebar = tk.Frame(self.root, bg=sb_bg)
        self.sidebar.place(x=SIDE_X, y=SIDE_Y, width=SIDE_W, height=SIDE_H)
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
        self.nav_items = []
        y = 12
        for group_title, items in groups:
            tk.Label(self.sidebar, text=group_title, bg=sb_bg, fg="#798290",
                     font=("Segoe UI", 9, "bold")).place(x=12, y=y)
            y += 24
            for key, label_key, kind, page, action, badge in items:
                idx = len(self.nav_items)
                self.photo(f"nav_{idx}", self.sidebar_item_pil(self.t(label_key), kind, False, badge))
                lbl = tk.Label(self.sidebar, image=self.imgs[f"nav_{idx}"], bd=0, cursor="hand2")
                lbl.place(x=8, y=y)
                focus_map = {"home": "home", "graphics": "quality", "control": "control",
                             "sound": "sound", "connect": "connect", "lang": "lang",
                             "theme": "theme", "ios": "ios"}
                def make_cmd(k=key, p=page, a=action):
                    if a:
                        return lambda: [setattr(self, "active_nav_key", k), a()]
                    return lambda: self.nav_go(k, p, focus_map.get(k))
                lbl.bind("<Button-1>", lambda e, c=make_cmd(): c())
                self.nav_items.append({"key": key, "page": page, "action": action,
                                       "widget": lbl, "imgkey": f"nav_{idx}",
                                       "label": self.t(label_key), "kind": kind, "badge": badge})
                y += 40
            y += 12
        self.refresh_sidebar()

    def refresh_sidebar(self):
        if not hasattr(self, "nav_items"):
            return
        for item in self.nav_items:
            active = (item["action"] is None and item["key"] == self.active_nav_key) or \
                     (item["key"] == "blur" and self.blur_on)
            self.photo(item["imgkey"], self.sidebar_item_pil(
                item["label"], item["kind"], active, item["badge"]))
            item["widget"].configure(image=self.imgs[item["imgkey"]])

    def nav_go(self, key, page, focus=None):
        self.active_nav_key = key
        self.platform = "ios" if key == "ios" else "android"
        if hasattr(self, "plat_lbl"):
            self.photo("plat", self.platform_pil(self.platform))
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

    def show_page(self, name):
        self.active_page = name
        if name in self.pages:
            self.pages[name].tkraise()
        self.refresh_sidebar()

    # ---------- Вкладки ----------
    def rebuild(self):
        old = getattr(self, "active_page", "devices")
        if hasattr(self, "content"):
            self.content.destroy()
        if hasattr(self, "sidebar"):
            self.sidebar.destroy()
        self.segs = []
        self.ip_entries = []
        self.blur_toggles = []
        self.blur_labels = []
        self.toggles = {}
        self.logs = []
        self.focus_refs = {}
        self._page_bg_labels = {}
        self.cast_widgets = []
        self.conn_widgets = []
        self.cast_widgets_dev = []
        self.conn_widgets_dev = []
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("Treeview", background="#fafbfc", fieldbackground="#fafbfc",
                    foreground=hx(INK), rowheight=27, font=("Segoe UI", 9), borderwidth=0)
        s.configure("Treeview.Heading", background="#eef1f5", foreground=hx(INK),
                    font=("Segoe UI", 9), borderwidth=1)
        s.map("Treeview", background=[("selected", "#e8efff")], foreground=[("selected", hx(INK))])
        s.configure("TCombobox", fieldbackground="#ffffff", foreground=hx(INK),
                    background="#ffffff", bordercolor=hx(BORDER), arrowcolor=hx(INK))
        s.map("TCombobox", fieldbackground=[("readonly", "#ffffff")], foreground=[("readonly", hx(INK))])
        self.root.option_add("*TCombobox*Listbox.background", "#ffffff")
        self.root.option_add("*TCombobox*Listbox.foreground", hx(INK))

        self.content = ttk.Frame(self.root)
        self.content.place(x=TAB_X, y=TAB_Y, width=TAB_W, height=TAB_H)
        self.pages = {}
        for name in ("devices", "graphics", "control", "sound", "connect",
                     "lang", "theme", "update", "ios"):
            f = ttk.Frame(self.content)
            f.place(x=0, y=0, width=TAB_W, height=TAB_H)
            self.pages[name] = f
            self.draw_page_bg(name, f)
        self.build_devices_page()
        self.build_graphics_page()
        self.build_control_page()
        self.build_sound_page()
        self.build_connect_page()
        self.build_lang_page()
        self.build_theme_page()
        self.build_update_page()
        self.build_ios_page()
        self.active_page = old if old in self.pages else "devices"
        self.build_sidebar()
        self.show_page(self.active_page)
        self.build_statusbar()

    def page_canvas_bg(self, name, master):
        if self.design == "glass":
            base = self.glass_base(TAB_W, TAB_H)
        else:
            base = Image.new("RGB", (TAB_W, TAB_H), BG)
            db = ImageDraw.Draw(base)
            for x in range(0, TAB_W, 40):
                db.line((x, 0, x, TAB_H), fill=GRID, width=1)
            for y in range(0, TAB_H, 40):
                db.line((0, y, TAB_W, y), fill=GRID, width=1)
        img = base.convert("RGBA")
        d = ImageDraw.Draw(img, "RGBA")
        if name == "devices":
            self.card(d, (0, 0, 520, TAB_H - 2))
            self.card(d, (536, 0, TAB_W - 2, TAB_H - 2))
            self.page_header(d, 16, 14, "phone", self.t("devices"))
            self.page_header(d, 552, 14, "plug", self.t("connection"))
            d.rounded_rectangle((16, 50, 504, 300), radius=4, fill=(250, 251, 252), outline=BORDER, width=1)
            d.line((16, 76, 504, 76), fill=(226, 230, 235), width=1)
            m = self.mode.get()
            if m == "wifi":
                d.text((552, 158), self.t("address"), font=font(10, True), fill=MUTED)
            else:
                key = "cast_hint" if m == "cast" else "usb_hint"
                d.multiline_text((552, 112), wrap_text(self.t(key), 62),
                                 font=font(9), fill=MUTED, spacing=5)
        elif name == "graphics":
            self.card(d, (0, 0, TAB_W - 2, 300))
            self.card(d, (0, 316, TAB_W - 2, TAB_H - 2))
            self.page_header(d, 16, 14, "sliders", self.t("quality"))
            self.page_header(d, 16, 330, "play", self.t("start_card"))
            for x in (16, 368, 720):
                d.rounded_rectangle((x, 70, x + 336, 270), radius=6,
                                    fill=(249, 250, 252), outline=(220, 225, 231), width=1)
            for x, label, kind in [(16, self.t("resolution"), "monitor"),
                                   (368, self.t("frame_rate"), "gauge"),
                                   (720, self.t("bitrate"), "bar")]:
                icon(d, kind, x + 14, 94, MUTED, 14)
                d.text((x + 30, 86), label, font=font(10), fill=MUTED)
        elif name == "control":
            self.card(d, (0, 0, TAB_W - 2, TAB_H - 2))
            self.page_header(d, 16, 14, "control", self.t("control"))
            for x, label, kind, tip in [(16, self.t("control"), "control", "ctrl_tip"),
                                        (368, self.t("on_top"), "ontop", "top_tip"),
                                        (720, self.t("touches"), "touch", "touch_tip")]:
                d.rounded_rectangle((x, 70, x + 336, 300), radius=6,
                                    fill=(249, 250, 252), outline=(220, 225, 231), width=1)
                icon(d, kind, x + 14, 94, self.accent, 15)
                d.text((x + 34, 86), label, font=font(11, True), fill=INK)
                d.multiline_text((x + 14, 170), wrap_text(self.t(tip), 44),
                                 font=font(9), fill=MUTED, spacing=5)
            d.multiline_text((16, 340), wrap_text(self.t("help_control_note"), 110),
                             font=font(9), fill=MUTED, spacing=5)
        elif name == "sound":
            self.card(d, (0, 0, TAB_W - 2, TAB_H - 2))
            self.page_header(d, 16, 14, "sound", self.t("sound"))
            d.rounded_rectangle((16, 70, 552, 210), radius=6,
                                fill=(249, 250, 252), outline=(220, 225, 231), width=1)
            icon(d, "sound", 30, 94, self.accent, 15)
            d.text((50, 86), self.t("sound"), font=font(11, True), fill=INK)
            d.multiline_text((16, 240), wrap_text(self.t("sound_tip"), 100),
                             font=font(9), fill=MUTED, spacing=5)
            d.multiline_text((16, 320), wrap_text(self.t("ios_audio") + ": " + self.t("ios_audio_tip"), 100),
                             font=font(9), fill=MUTED, spacing=5)
        elif name == "connect":
            self.card(d, (0, 0, 520, TAB_H - 2))
            self.card(d, (536, 0, TAB_W - 2, TAB_H - 2))
            self.page_header(d, 16, 14, "plug", self.t("connection"))
            self.page_header(d, 552, 14, "check", "ADB LOG")
            m = self.mode.get()
            if m == "wifi":
                d.text((16, 158), self.t("address"), font=font(10, True), fill=MUTED)
                d.text((16, 330), self.t("find_wifi_tip"), font=font(8), fill=MUTED)
            elif m != "cast":
                d.multiline_text((16, 158), wrap_text(self.t("usb_hint"), 62),
                                 font=font(9), fill=MUTED, spacing=5)
        elif name == "lang":
            self.card(d, (0, 0, TAB_W - 2, TAB_H - 2))
            self.page_header(d, 16, 14, "globe", self.t("settings_lang"))
            d.text((16, 70), self.t("language"), font=font(11, True), fill=INK)
            d.multiline_text((16, 170), wrap_text(self.t("lang_note"), 90),
                             font=font(9), fill=MUTED, spacing=5)
        elif name == "theme":
            self.card(d, (0, 0, TAB_W - 2, TAB_H - 2))
            self.page_header(d, 16, 14, "palette", self.t("settings_theme"))
            d.text((16, 70), self.t("theme"), font=font(11, True), fill=INK)
            d.text((16, 170), self.t("design"), font=font(11, True), fill=INK)
            d.multiline_text((16, 360), wrap_text(self.t("design_tip"), 90),
                             font=font(9), fill=MUTED, spacing=5)
        elif name == "ios":
            self.card(d, (0, 0, 520, TAB_H - 2))
            self.card(d, (536, 0, TAB_W - 2, TAB_H - 2))
            self.page_header(d, 16, 14, "phone", self.t("ios_title"))
            self.page_header(d, 552, 14, "play", self.t("ios_screen"))
            d.multiline_text((16, 240), self.t("ios_steps"), font=font(9), fill=MUTED, spacing=6)
            if IOS_IMPORT_ERR:
                d.multiline_text((16, 470), wrap_text(self.t("ios_import_err"), 70),
                                 font=font(9, True), fill=DANGER, spacing=5)
        else:
            self.card(d, (0, 0, TAB_W - 2, TAB_H - 2))
            self.page_header(d, 16, 14, "update", self.t("update_card"))
            d.text((16, 70), f"{APP_NAME} {APP_VERSION}", font=font(20, True), fill=INK)
            d.text((16, 110), self.t("sub"), font=font(10), fill=MUTED)
        key = "pagebg_" + name
        self.imgs[key] = ImageTk.PhotoImage(img.convert("RGB"))
        labels = getattr(self, "_page_bg_labels", None)
        if labels is None:
            labels = self._page_bg_labels = {}
        old = labels.get(name)
        if old is not None:
            try:
                old.destroy()
            except Exception:  # noqa: BLE001
                pass
        lbl = tk.Label(master, image=self.imgs[key], bd=0)
        lbl.place(x=0, y=0)
        lbl.lower()          # фон завжди під віджетами
        labels[name] = lbl

    def draw_page_bg(self, name, master):
        self.page_canvas_bg(name, master)

    # ---------- Сторінки ----------
    def build_devices_page(self):
        p = self.pages["devices"]
        self.tree = ttk.Treeview(p, columns=("dev", "state"), show="headings", height=9)
        self.tree.heading("dev", text="DEVICE")
        self.tree.heading("state", text="STATE")
        self.tree.column("dev", width=330, anchor="w")
        self.tree.column("state", width=160, anchor="center")
        self.tree.place(x=16, y=50, width=488, height=250)
        self.tree.bind("<<TreeviewSelect>>", self.on_select_device)
        self.focus_refs["home"] = self.tree
        self.dev_hint = tk.Label(p, text=self.t("empty"), fg=hx(MUTED), bg="#fafbfc",
                                 font=("Segoe UI", 9), wraplength=480, justify="left")
        self.dev_hint.place(x=16, y=310, width=488)

        # Вибір моделі пристрою — посередині, між картками «Пристрої» і «Підключення»
        self.dev_combo = ttk.Combobox(p, state="readonly", font=("Segoe UI", 9))
        self.dev_combo.place(x=248, y=8, width=300, height=26)
        self.dev_combo.bind("<<ComboboxSelected>>", self.on_dev_combo)
        ToolTip(self.dev_combo, self.t("dev_combo_tip"))
        self.focus_refs["devcombo"] = self.dev_combo

        self.photo("seg", self.segmented_pil(self.mode.get()))
        self.seg = tk.Label(p, image=self.imgs["seg"], bd=0, cursor="hand2")
        self.seg.place(x=552, y=58)
        self.seg.bind("<Button-1>", self.toggle_mode)
        ToolTip(self.seg, self.t("seg_tip"))
        self.segs.append(self.seg)

        self.ip_entry = tk.Entry(p, textvariable=self.ip_var, bg="#fafbfc", fg=hx(INK),
                                 insertbackground=hx(INK), bd=1, relief="solid",
                                 font=("Segoe UI", 9), disabledbackground="#fafbfc",
                                 disabledforeground=hx(MUTED))
        self.ip_entry.place(x=552, y=185, width=470, height=26)
        self.ip_entry.configure(state="disabled")
        ToolTip(self.ip_entry, self.t("ip_tip"))
        self.ip_entries.append(self.ip_entry)
        dev_go = self.text_btn("connect", self.t("connect"), 220, 34, self.wifi_connect, "plug", p, self.t("connect_tip"))
        dev_no = self.text_btn("disconnect", self.t("disconnect"), 220, 34, self.wifi_disconnect, "quit", p, self.t("disconnect_tip"))
        # Звичайні елементи USB / Wi-Fi на сторінці «Пристрої» (ховаються в режимі CAST)
        self.conn_widgets_dev = [
            (self.ip_entry, dict(x=552, y=185, width=470, height=26)),
            (dev_go, dict(x=552, y=230)),
            (dev_no, dict(x=788, y=230)),
        ]
        # Блок «Транслювати» (CAST) на сторінці «Пристрої»
        dev_cast1 = self.text_btn("dev_cast_set", self.t("cast_settings"), 220, 34,
                                  self.cast_open_settings, "monitor", p, self.t("cast_settings_tip"))
        dev_cast2 = self.text_btn("dev_cast_rcv", self.t("cast_receiver"), 220, 34,
                                  self.cast_start_receiver, "play", p, self.t("cast_receiver_tip"))
        self.cast_widgets_dev = [
            (dev_cast1, dict(x=552, y=176)),
            (dev_cast2, dict(x=788, y=176)),
        ]
        self.update_conn_mode()
        self.text_btn("adb2", "ADB", 150, 32, self.check_binaries_verbose, "check", p, self.t("adb_tip")).place(x=552, y=286)
        self.text_btn("tray2", "TRAY", 150, 32, self.hide_to_tray, "tray", p, self.t("tray_tip")).place(x=712, y=286)
        self.make_log(p, 552, 334, 506, 180)
        self.text_btn("clear", "CLEAR", 80, 24, self.clear_log, "clear", p, self.t("clear_tip")).place(x=978, y=300)

        # Кнопка «ПОЧАТИ ПОКАЗ» у вільній зоні під списком пристроїв
        self.photo("start2_n", self.start_pil(False, 488))
        self.photo("start2_r", self.start_pil(True, 488))
        self.start_lbl2 = tk.Label(p, image=self.imgs["start2_r" if self.mirror_running() else "start2_n"],
                                   bd=0, cursor="hand2")
        self.start_lbl2.place(x=16, y=410)
        self.start_lbl2.bind("<Button-1>", lambda e: self.toggle_mirror())
        ToolTip(self.start_lbl2, self.t("start_tip"))

    def build_graphics_page(self):
        p = self.pages["graphics"]
        self.res_lbl = self.stat_label(self.res_var.get(), p, 16)
        self.fps_lbl = self.stat_label(self.fps_var.get(), p, 368)
        self.quality_lbl = self.stat_label(self.quality_var.get(), p, 720)
        self.res_combo = ttk.Combobox(p, textvariable=self.res_var, state="readonly",
                                      values=["NATIVE", "720p", "1080p", "1440p"])
        self.res_combo.place(x=30, y=180, width=308)
        ToolTip(self.res_combo, self.t("res_tip"))
        self.focus_refs["quality"] = self.res_combo
        self.fps_combo = ttk.Combobox(p, textvariable=self.fps_var, state="readonly",
                                      values=["30", "60", "90", "120"])
        self.fps_combo.place(x=382, y=180, width=308)
        ToolTip(self.fps_combo, self.t("fps_tip"))
        self.q_combo = ttk.Combobox(p, textvariable=self.quality_var, state="readonly",
                                    values=["LOW", "MEDIUM", "HIGH", "MAX"])
        self.q_combo.place(x=734, y=180, width=308)
        ToolTip(self.q_combo, self.t("q_tip"))
        for var in (self.res_var, self.fps_var, self.quality_var):
            var.trace_add("write", lambda *a: self.update_stats())

        self.photo("start_n", self.start_pil(False))
        self.photo("start_r", self.start_pil(True))
        self.start_lbl = tk.Label(p, image=self.imgs["start_n"], bd=0, cursor="hand2")
        self.start_lbl.place(x=20, y=380)
        self.start_lbl.bind("<Button-1>", lambda e: self.toggle_mirror())
        ToolTip(self.start_lbl, self.t("start_tip"))

        self.photo("blur_btn_n", self.blur_btn_pil(False))
        self.photo("blur_btn_r", self.blur_btn_pil(True))
        self.blur_btn = tk.Label(p, image=self.imgs["blur_btn_n" if not self.blur_on else "blur_btn_r"],
                                 bd=0, cursor="hand2")
        self.blur_btn.place(x=20, y=470)
        self.blur_btn.bind("<Button-1>", lambda e: self.toggle_blur())
        ToolTip(self.blur_btn, self.t("blur_tip"))
        self.blur_toggles.append((self.blur_btn, "blur_graph"))

    def stat_label(self, text, master, x):
        lbl = tk.Label(master, text=text, fg=hx(INK), bg="#f9fafc",
                       font=("Segoe UI Semibold", 18))
        lbl.place(x=x + 14, y=126, width=308)
        return lbl

    def build_control_page(self):
        p = self.pages["control"]
        self.toggles = {}
        tips = {"ctrl": "ctrl_tip", "top": "top_tip", "touch": "touch_tip"}
        for key, var, x in [("ctrl", self.ctrl_var, 30), ("top", self.top_var, 382),
                            ("touch", self.touch_var, 734)]:
            self.photo("tog2_" + key, self.toggle_pil(var.get()))
            lbl = tk.Label(p, image=self.imgs["tog2_" + key], bd=0, cursor="hand2")
            lbl.place(x=x, y=130)
            lbl.bind("<Button-1>", lambda e, v=var, k=key: self.flip_toggle(v, k))
            ToolTip(lbl, self.t(tips[key]))
            self.toggles[key] = lbl
            self.focus_refs[key] = lbl

    def build_sound_page(self):
        p = self.pages["sound"]
        self.photo("tog2_sound", self.toggle_pil(self.sound_var.get()))
        lbl = tk.Label(p, image=self.imgs["tog2_sound"], bd=0, cursor="hand2")
        lbl.place(x=30, y=130)
        lbl.bind("<Button-1>", lambda e: self.flip_toggle(self.sound_var, "sound"))
        ToolTip(lbl, self.t("sound_tip"))
        self.toggles["sound"] = lbl
        self.focus_refs["sound"] = lbl

    def build_connect_page(self):
        p = self.pages["connect"]

        self.photo("seg_conn", self.segmented_pil(self.mode.get()))
        seg = tk.Label(p, image=self.imgs["seg_conn"], bd=0, cursor="hand2")
        seg.place(x=16, y=58)
        seg.bind("<Button-1>", self.toggle_mode)
        ToolTip(seg, self.t("seg_tip"))
        self.segs.append(seg)

        ip3 = tk.Entry(p, textvariable=self.ip_var, bg="#fafbfc", fg=hx(INK),
                       insertbackground=hx(INK), bd=1, relief="solid",
                       font=("Segoe UI", 9), disabledbackground="#fafbfc",
                       disabledforeground=hx(MUTED))
        ToolTip(ip3, self.t("ip_tip"))
        self.ip_entries.append(ip3)
        self.focus_refs["connect"] = ip3

        conn_go = self.text_btn("conn_go", self.t("connect"), 236, 34, self.wifi_connect,
                                "plug", p, self.t("connect_tip"))
        conn_no = self.text_btn("conn_no", self.t("disconnect"), 236, 34, self.wifi_disconnect,
                                "quit", p, self.t("disconnect_tip"))
        conn_auto = self.text_btn("conn_auto", self.t("find_wifi"), 488, 34, self.wifi_auto,
                                  "wifi", p, self.t("find_wifi_tip"))
        self.text_btn("conn_adb", "ADB", 150, 32, self.check_binaries_verbose,
                      "check", p, self.t("adb_tip")).place(x=16, y=376)
        self.text_btn("conn_tray", "TRAY", 150, 32, self.hide_to_tray,
                      "tray", p, self.t("tray_tip")).place(x=182, y=376)

        # Звичайні елементи USB / Wi-Fi (ховаються в режимі CAST)
        self.conn_widgets = [
            (ip3, dict(x=16, y=180, width=488, height=26)),
            (conn_go, dict(x=16, y=224)),
            (conn_no, dict(x=268, y=224)),
            (conn_auto, dict(x=16, y=274)),
        ]

        # --- Режим CAST: підключення вбудованою функцією «Транслювати» (Miracast) ---
        cast_title = tk.Label(p, text=self.t("cast_title"), fg=hx(INK), bg="#fafbfc",
                              font=("Segoe UI", 10, "bold"))
        cast_steps = tk.Label(p, text=self.t("cast_steps"), fg=hx(MUTED), bg="#fafbfc",
                              font=("Segoe UI", 9), justify="left", anchor="nw",
                              wraplength=488)
        cast_set = self.text_btn("cast_set", self.t("cast_settings"), 236, 34,
                                 self.cast_open_settings, "monitor", p,
                                 self.t("cast_settings_tip"))
        cast_rcv = self.text_btn("cast_rcv", self.t("cast_receiver"), 236, 34,
                                 self.cast_start_receiver, "play", p,
                                 self.t("cast_receiver_tip"))
        cast_note = tk.Label(p, text=self.t("cast_note"), fg=hx(MUTED), bg="#fafbfc",
                             font=("Segoe UI", 8), justify="left", anchor="nw",
                             wraplength=488)
        self.cast_widgets = [
            (cast_title, dict(x=16, y=106)),
            (cast_steps, dict(x=16, y=134)),
            (cast_set, dict(x=16, y=300)),
            (cast_rcv, dict(x=268, y=300)),
            (cast_note, dict(x=16, y=346)),
        ]
        self.update_conn_mode()

        self.make_log(p, 552, 50, 506, 440)
        self.text_btn("conn_clear", "CLEAR", 80, 24, self.clear_log,
                      "clear", p, self.t("clear_tip")).place(x=978, y=8)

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
        """Запускаємо вбудований приймач бездротового дисплея (Miracast).
        Якщо пакет Microsoft.PPIProjection не встановлено — відкриваємо
        параметри Windows «Проєктування на цей ПК»."""
        aumid = self.cast_receiver_aumid()
        if aumid:
            try:
                os.startfile("shell:AppsFolder\\" + aumid)
                self.log_line("[cast] receiver started — on the phone open "
                              "Settings → Cast and pick this PC")
                self.set_status("CAST: RECEIVER ON", (22, 163, 74))
                return
            except Exception as e:  # noqa: BLE001
                self.log_line("[cast] launch failed: " + str(e))
        self.log_line("[cast] wireless display receiver is NOT installed on this PC")
        self.log_line("[cast] Settings → System → Projecting to this PC → "
                      "add optional feature «Wireless Display»")
        self.set_status("CAST: NEED WIRELESS DISPLAY", DANGER)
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

    def build_lang_page(self):
        p = self.pages["lang"]
        self.lang_combo = ttk.Combobox(p, state="readonly", values=list(LANGS.values()), width=20)
        self.lang_combo.set(LANGS[self.lang])
        self.lang_combo.place(x=16, y=100, width=488)
        self.lang_combo.bind("<<ComboboxSelected>>", self.on_language)
        self.focus_refs["lang"] = self.lang_combo

    def build_theme_page(self):
        p = self.pages["theme"]
        theme_vals = [THEMES[k][1][self.lang] for k in THEMES]
        self.theme_combo = ttk.Combobox(p, state="readonly", values=theme_vals, width=20)
        self.theme_combo.place(x=16, y=100, width=488)
        self.theme_combo.set(THEMES[self.theme][1][self.lang])
        self.theme_combo.bind("<<ComboboxSelected>>", self.on_theme)
        self.focus_refs["theme"] = self.theme_combo

        design_vals = [DESIGNS[k][self.lang] for k in DESIGNS]
        self.design_combo = ttk.Combobox(p, state="readonly", values=design_vals, width=20)
        self.design_combo.place(x=16, y=200, width=488)
        self.design_combo.set(DESIGNS[self.design][self.lang])
        self.design_combo.bind("<<ComboboxSelected>>", self.on_design)
        ToolTip(self.design_combo, self.t("design_tip"))

        self.photo("tog_theme_blur", self.toggle_pil(self.blur_on))
        blur_toggle = tk.Label(p, image=self.imgs["tog_theme_blur"], bd=0, cursor="hand2")
        blur_toggle.place(x=16, y=290)
        blur_toggle.bind("<Button-1>", lambda e: self.toggle_blur())
        ToolTip(blur_toggle, self.t("blur_tip"))
        self.blur_toggles.append((blur_toggle, "blur_theme"))
        bl = tk.Label(p, text=self.t("blur_on") if self.blur_on else self.t("blur_off"),
                      fg=hx(INK), bg="#fafbfc", font=("Segoe UI", 10, "bold"))
        bl.place(x=78, y=296)
        self.blur_labels.append(bl)

    def build_ios_page(self):
        p = self.pages["ios"]
        col = {"off": MUTED, "listen": self.accent, "conn": (22, 163, 74)}.get(
            self.ios_status_kind, DANGER)
        self.ios_status_lbl = tk.Label(p, text=self.t("ios_status_off"), fg=hx(col),
                                       bg="#fafbfc", font=("Segoe UI", 10, "bold"),
                                       anchor="w", justify="left", wraplength=470)
        self.ios_status_lbl.place(x=16, y=70, width=488, height=34)
        ToolTip(self.ios_status_lbl, self.t("ios_steps"))

        self.photo("ios_start", self.ios_btn_pil(self.ios_receiver is not None))
        self.ios_start_lbl = tk.Label(p, image=self.imgs["ios_start"], bd=0, cursor="hand2")
        self.ios_start_lbl.place(x=16, y=114)
        self.ios_start_lbl.bind("<Button-1>", lambda e: self.ios_toggle_receiver())
        ToolTip(self.ios_start_lbl, self.t("ios_start") + " / " + self.t("ios_stop"))

        self.photo("tog2_ios_audio", self.toggle_pil(self.ios_audio_var.get()))
        tog = tk.Label(p, image=self.imgs["tog2_ios_audio"], bd=0, cursor="hand2")
        tog.place(x=16, y=176)
        tog.bind("<Button-1>", lambda e: self.ios_audio_flip())
        ToolTip(tog, self.t("ios_audio_tip"))
        self.toggles["ios_audio"] = tog
        albl = tk.Label(p, text=self.t("ios_audio"), fg=hx(INK), bg="#fafbfc",
                        font=("Segoe UI", 10, "bold"))
        albl.place(x=78, y=181)

        self.ios_screen = tk.Label(p, text=self.t("ios_idle"), bg="#0b0d10", fg="#8b93a1",
                                   font=("Segoe UI", 10), wraplength=320, justify="center")
        self.ios_screen.place(x=552, y=50, width=506, height=480)
        self.ios_set_status(self.ios_status_kind)

    def build_update_page(self):
        p = self.pages["update"]
        self.text_btn("upd_main", self.t("check_updates"), 320, 44,
                      self.check_updates, "update", p, self.t("update_tip")).place(x=16, y=160)
        self.latest_lbl = tk.Label(p, text=f"{self.t('latest')}: —",
                                   fg=hx(INK), bg="#ffffff", font=("Segoe UI", 11))
        self.latest_lbl.place(x=16, y=230)
        self.update_log = scrolledtext.ScrolledText(p, height=8, wrap="word", bg="#fafbfc",
                                                    fg=hx(INK), font=("Consolas", 9),
                                                    relief="flat", borderwidth=1, padx=8, pady=6)
        self.update_log.configure(state="disabled")
        self.update_log.place(x=16, y=280, width=1040, height=180)
        self.text_btn("releases", self.t("releases"), 220, 34, self.open_releases,
                      "globe", p).place(x=16, y=480)

    # ---------- Мова / тема ----------
    def on_language(self, _e=None):
        val = self.lang_combo.get()
        for code, name in LANGS.items():
            if name == val:
                self.lang = code
                break
        self.build_root_background()
        self.build_toolbar()
        self.rebuild()
        self.refresh_devices()

    def on_theme(self, _e=None):
        val = self.theme_combo.get()
        for code, d in THEMES.items():
            if d[1][self.lang] == val:
                self.theme = code
                break
        self.build_root_background()
        self.build_toolbar()
        self.rebuild()
        self.refresh_devices()

    def on_design(self, _e=None):
        val = self.design_combo.get()
        for code, labels in DESIGNS.items():
            if labels[self.lang] == val:
                self.design = code
                break
        self.build_root_background()
        self.build_toolbar()
        self.rebuild()
        self.refresh_devices()

    def update_stats(self):
        if hasattr(self, "res_lbl"):
            self.res_lbl.configure(text=self.res_var.get())
            self.fps_lbl.configure(text=self.fps_var.get())
            self.quality_lbl.configure(text=self.quality_var.get())

    def flip_toggle(self, var, key):
        var.set(not var.get())
        self.photo("tog2_" + key, self.toggle_pil(var.get()))
        self.toggles[key].configure(image=self.imgs["tog2_" + key])

    SEG_MODES = ("usb", "wifi", "cast")

    def toggle_mode(self, _e=None):
        """Перемикач реагує на місце кліка: USB / Wi-Fi / CAST (а не по черзі)."""
        idx = None
        x = getattr(_e, "x", None)
        if isinstance(x, (int, float)):
            idx = int(x) // 162          # ширина одного сегмента в зображенні
        if idx is None or idx < 0:
            cur = self.mode.get()
            idx = ((self.SEG_MODES.index(cur) + 1) % len(self.SEG_MODES)
                   if cur in self.SEG_MODES else 0)
        elif idx >= len(self.SEG_MODES):
            idx = len(self.SEG_MODES) - 1
        self.mode.set(self.SEG_MODES[idx])
        self.update_segs()

    def update_segs(self):
        for i, seg in enumerate(self.segs):
            key = f"seg_all_{i}"
            self.imgs[key] = ImageTk.PhotoImage(self.segmented_pil(self.mode.get()).convert("RGBA"))
            seg.configure(image=self.imgs[key])
        for entry in self.ip_entries:
            entry.configure(state="normal" if self.mode.get() == "wifi" else "disabled")
        self.update_conn_mode()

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
        # Перемальовуємо фон сторінок — там підписи залежать від режиму
        pages = getattr(self, "pages", {})
        for name in ("devices", "connect"):
            if name in pages:
                try:
                    self.draw_page_bg(name, pages[name])
                except Exception:  # noqa: BLE001
                    pass

    def wifi_auto(self):
        """Wi-Fi підключення без введення IP: adb mdns services (+ автовмикання tcpip)."""
        if not self.check_binaries():
            return
        self.log_line("[mdns] scanning for wireless adb devices...")

        def scan():
            code, out = run_cmd([ADB, "mdns", "services"], timeout=15)
            if code != 0 and out:
                self.log_line("[mdns] " + out)
            found = []
            for line in (out or "").splitlines():
                if "._adb-tls-connect._tcp" in line:
                    for part in line.split():
                        if re.match(r"^\d{1,3}(\.\d{1,3}){3}:\d{1,5}$", part):
                            found.append(part)
            return found

        addrs = scan()
        if not addrs:
            serial = self.selected_serial()
            if serial and "." not in serial and ":" not in serial:
                self.log_line("[adb] enabling tcpip 5555 on " + serial)
                run_cmd([ADB, "-s", serial, "tcpip", "5555"], timeout=20)
                time.sleep(2)
                addrs = scan()
        if not addrs:
            self.log_line(self.t("find_wifi_none"))
            self.set_status("WI-FI: NOT FOUND", DANGER)
            return
        addr = addrs[0]
        self.ip_var.set(addr)
        self.mode.set("wifi")
        self.update_segs()
        code, out = run_cmd([ADB, "connect", addr], timeout=20)
        self.log_line(out or ("connected" if code == 0 else "error"))
        self.set_status("WI-FI: " + addr, self.accent)
        self.refresh_devices()

    # ---------- iOS / AirPlay ----------
    def ios_settings(self):
        if self.ios_settings_obj is None and IOSSettings is not None:
            try:
                self.ios_settings_obj = IOSSettings(default_name="CastScreen")
            except Exception:  # noqa: BLE001
                self.ios_settings_obj = None
        return self.ios_settings_obj

    def ios_toggle_receiver(self):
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
            st.save()
            self.ios_receiver = IOSReceiver(st, self.ios_on_frame, self.ios_on_event)
            self.ios_receiver.start()
            self.ios_set_status("listen")
            self.set_status("AIRPLAY STARTED", self.accent)
        except Exception as e:  # noqa: BLE001
            self.ios_receiver = None
            self.ios_set_status("error", str(e))
            messagebox.showerror(APP_NAME, str(e))

    def ios_stop_receiver(self):
        r = self.ios_receiver
        self.ios_receiver = None
        if r is not None:
            threading.Thread(target=self._ios_stop_worker, args=(r,), daemon=True).start()
        with self.ios_frame_lock:
            self.ios_frame = None
        self.ios_set_status("off")
        self.set_status("AIRPLAY STOPPED", MUTED)

    @staticmethod
    def _ios_stop_worker(r):
        try:
            r.stop()
        except Exception:  # noqa: BLE001
            pass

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
            self.photo("ios_start", self.ios_btn_pil(running))
            self.ios_start_lbl.configure(image=self.imgs["ios_start"])

    def ios_btn_pil(self, running):
        img = Image.new("RGBA", (488, 44), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        if running:
            fill, col, text = (250, 240, 240), DANGER, self.t("ios_stop")
            d.rounded_rectangle((0, 0, 487, 43), radius=8, fill=fill, outline=col, width=2)
            icon(d, "stop", 26, 22, col, 18)
        else:
            fill, col, text = self.accent, WHITE, self.t("ios_start")
            d.rounded_rectangle((0, 0, 487, 43), radius=8, fill=fill, outline=fill, width=1)
            icon(d, "play", 26, 22, col, 18)
        d.text((52, 22), text, font=font(14, True), fill=col, anchor="lm")
        return img

    def ios_on_frame(self, img, _w, _h):
        """Викликається з потоку декодера — лише зберігаємо останній кадр."""
        with self.ios_frame_lock:
            self.ios_frame = img

    def ios_on_event(self, event, info):
        self.ios_event_queue.put((event, info))

    def _ios_handle_event(self, event, info):
        if event == "listening":
            self.ios_set_status("listen", str(info.get("name", "")))
        elif event == "connecting":
            who = info.get("name") or info.get("model") or info.get("ip") or ""
            self.ios_set_status("conn", str(who))
            self.set_status("IOS CONNECTED", (22, 163, 74))
        elif event == "mirror_stopped":
            self.ios_set_status("listen")
            self.set_status("IOS MIRROR STOPPED", self.accent)
        elif event == "error":
            msg = str(info.get("message", "error"))
            self.ios_set_status("error", msg)
            self.set_status("IOS ERROR", DANGER)

    def ios_render_loop(self):
        """Головний потік: черга подій + малювання кадрів iPhone (~25 fps)."""
        try:
            while True:
                ev, info = self.ios_event_queue.get_nowait()
                self._ios_handle_event(ev, info)
            frame = None
            with self.ios_frame_lock:
                frame, self.ios_frame = self.ios_frame, None
            if frame is not None and getattr(self, "ios_screen", None) is not None:
                pil = Image.fromarray(frame[:, :, [2, 1, 0]])
                bw, bh = 506, 480
                scale = min(bw / pil.width, bh / pil.height)
                tw, th = max(1, int(pil.width * scale)), max(1, int(pil.height * scale))
                pil = pil.resize((tw, th), Image.LANCZOS)
                canvas = Image.new("RGB", (bw, bh), (11, 13, 16))
                canvas.paste(pil, ((bw - tw) // 2, (bh - th) // 2))
                self.imgs["ios_screen"] = ImageTk.PhotoImage(canvas)
                self.ios_screen.configure(image=self.imgs["ios_screen"], text="")
        except Exception:  # noqa: BLE001
            pass
        try:
            self.root.after(40, self.ios_render_loop)
        except Exception:  # noqa: BLE001
            pass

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
        """Шукаємо вікно scrcpy за назвою 'CastScreen — ...'."""
        try:
            u = ctypes.windll.user32
            found = []

            EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

            def cb(hwnd, _lparam):
                n = u.GetWindowTextLengthW(hwnd)
                if n:
                    buf = ctypes.create_unicode_buffer(n + 1)
                    u.GetWindowTextW(hwnd, buf, n + 1)
                    if buf.value.startswith(f"{APP_NAME} —"):
                        found.append(hwnd)
                return True

            u.EnumWindows(EnumProc(cb), 0)
            if not found:
                return None
            r = ctypes.wintypes.RECT()
            u.GetWindowRect(found[0], ctypes.byref(r))
            return (r.left, r.top, r.right - r.left, r.bottom - r.top)
        except Exception:  # noqa: BLE001
            return None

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
        if not self.blur_on or not self.mirror_running():
            if self.blur_overlay is not None:
                self.blur_overlay.destroy()
                self.blur_overlay = None
            return
        rect = self.find_phone_window()
        if rect is None:
            # Немає вікна телефона — блюруємо головне вікно програми
            self.root.update_idletasks()
            rect = (self.root.winfo_rootx(), self.root.winfo_rooty(),
                    self.root.winfo_width(), self.root.winfo_height())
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
                    self.root.update_idletasks()
                    rect = (self.root.winfo_rootx(), self.root.winfo_rooty(),
                            self.root.winfo_width(), self.root.winfo_height())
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

    def hide_to_tray(self):
        self.root.withdraw()
        self.set_status("TRAY", self.accent)

    def quit_app(self):
        if self.blur_overlay is not None:
            self.blur_overlay.destroy()
            self.blur_overlay = None
        if self.mirror_running():
            self.stop_mirror()
        if self.ios_receiver is not None:
            self.ios_stop_receiver()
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
        lg = scrolledtext.ScrolledText(p, height=9, wrap="word", bg="#fafbfc", fg=hx(INK),
                                       font=("Consolas", 9), insertbackground=hx(INK),
                                       relief="flat", borderwidth=1, padx=8, pady=6)
        lg.configure(state="disabled")
        lg.place(x=x, y=y, width=w, height=h)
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
        self.status.configure(text=text, fg=hx(color or self.accent))

    def check_binaries(self):
        ok = os.path.isfile(SCRCPY) and os.path.isfile(ADB)
        if hasattr(self, "bin_status"):
            self.bin_status.configure(text=f"scrcpy {SCRCPY_VERSION} • adb OK" if ok else "MISSING BINARIES",
                                      fg=hx(MUTED) if ok else hx(DANGER))
        return ok

    def check_binaries_verbose(self):
        self.clear_log()
        for name, path, args in (("adb", ADB, ["version"]), ("scrcpy", SCRCPY, ["--version"])):
            if not os.path.isfile(path):
                self.log_line(f"  [X] {name}: not found")
            else:
                code, out = run_cmd([path] + args, timeout=10)
                self.log_line(f"  [{'OK' if code == 0 else 'X'}] {name}: {out.splitlines()[0] if out else '-'}")
        self.log_line("")

    def refresh_devices(self):
        if not self.check_binaries() or not hasattr(self, "tree"):
            return
        code, out = run_cmd([ADB, "devices", "-l"], timeout=15)
        self.devices = []
        if code != 0:
            self.log_line("[adb] " + out)
            self.set_status("ADB ERROR", DANGER)
            return
        for line in out.splitlines()[1:]:
            line = line.strip()
            if not line or line.lower().startswith("daemon") or line.lower().startswith("*"):
                continue
            parts = line.split()
            serial = parts[0]
            state = parts[1] if len(parts) > 1 else "?"
            model = ""
            for p in parts[2:]:
                if p.startswith("model:"):
                    model = p.split(":", 1)[1]
                    break
            self.devices.append((serial, state, model))
        self.tree.delete(*self.tree.get_children())
        for serial, state, model in self.devices:
            label = f"{model} ({serial})" if model else serial
            disp = {"device": "READY", "unauthorized": "ALLOW USB DEBUG", "offline": "OFFLINE"}.get(state, state)
            self.tree.insert("", "end", values=(label, disp), tags=(serial,))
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
        if not self.check_binaries():
            return
        address = self.ip_var.get().strip()
        if ":" not in address:
            messagebox.showerror(APP_NAME, self.t("ip_tip"))
            return
        serial = self.selected_serial()
        if serial and "." not in serial and ":" not in serial:
            code, out = run_cmd([ADB, "-s", serial, "tcpip", "5555"], timeout=20)
            self.log_line(out or ("done" if code == 0 else "error"))
        code, out = run_cmd([ADB, "connect", address], timeout=20)
        self.log_line(out or ("done" if code == 0 else "error"))
        self.refresh_devices()
        if code == 0 and ("connected" in out.lower() or "already" in out.lower()):
            self.set_status("WIFI OK", (22, 163, 74))

    def wifi_disconnect(self):
        if not self.check_binaries():
            return
        code, out = run_cmd([ADB, "disconnect"], timeout=15)
        self.log_line("[adb] " + (out or "disconnected"))
        self.refresh_devices()

    # ---------- Зеркало ----------
    def mirror_running(self):
        return self.proc is not None and self.proc.poll() is None

    def toggle_mirror(self):
        self.stop_mirror() if self.mirror_running() else self.start_mirror()

    def build_command(self, serial):
        cmd = [SCRCPY, "-s", serial]
        res_map = {"NATIVE": "0", "720p": "720", "1080p": "1080", "1440p": "1440"}
        q_map = {"LOW": "2M", "MEDIUM": "4M", "HIGH": "8M", "MAX": "16M"}
        cmd += ["--max-size=" + res_map.get(self.res_var.get(), "1080"),
                "--max-fps=" + self.fps_var.get(),
                "--video-bit-rate=" + q_map.get(self.quality_var.get(), "8M"),
                "--window-title=" + f"{APP_NAME} — {serial}"]
        if self.top_var.get():
            cmd.append("--always-on-top")
        if self.touch_var.get():
            cmd.append("--show-touches")
        if not self.ctrl_var.get():
            cmd.append("--no-control")
        if not self.sound_var.get():
            cmd.append("--no-audio")
        return cmd

    def start_mirror(self):
        if not self.check_binaries():
            messagebox.showerror(APP_NAME, "scrcpy/adb missing")
            return
        if self.mirror_running():
            return
        serial = self.selected_serial()
        if self.mode.get() == "wifi" and not serial:
            serial = self.ip_var.get().strip()
        if not serial:
            messagebox.showwarning(APP_NAME, self.t("empty"))
            return
        self.inject_reported = False
        cmd = self.build_command(serial)
        self.clear_log()
        self.log_line("▶ START: " + " ".join(cmd[1:]))
        try:
            self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                         text=True, encoding="utf-8", errors="replace", bufsize=1,
                                         creationflags=subprocess.CREATE_NO_WINDOW)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror(APP_NAME, str(e))
            self.proc = None
            return
        threading.Thread(target=self.read_output, args=(self.proc,), daemon=True).start()
        self.sync_start_buttons()
        self.set_status("MIRRORING", (22, 163, 74))
        if self.blur_on:
            self.root.after(600, self.apply_blur)

    def read_output(self, proc):
        try:
            for line in proc.stdout:
                if not line:
                    continue
                low = line.lower()
                if (("inject_events" in low or "usb debugging (security settings)" in low)
                        and not self.inject_reported):
                    self.inject_reported = True
                    self.log_queue.put("__INJECT_ERROR__")
                self.log_queue.put(line.rstrip())
        except Exception:  # noqa: BLE001
            pass
        finally:
            self.log_queue.put("__PROC_EXITED__")

    def pump_log(self):
        try:
            while True:
                msg = self.log_queue.get_nowait()
                if msg == "__PROC_EXITED__":
                    if self.proc is not None:
                        self.proc = None
                        self.sync_start_buttons()
                        self.set_status("STOPPED", self.accent)
                        self.log_line("■ Session finished.")
                elif msg == "__INJECT_ERROR__":
                    self.show_inject_help()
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
            self.ctrl_var.set(False)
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
        if self.blur_on and self.blur_overlay is not None:
            self.blur_overlay.destroy()
            self.blur_overlay = None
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
        cfg = self.load_update_config()
        owner, repo = cfg.get("owner", ""), cfg.get("repo", "CastScreen")
        if not owner:
            messagebox.showinfo(APP_NAME, self.t("no_owner"))
            return
        self.update_busy = True
        self.set_status("CHECKING...", self.accent)
        threading.Thread(target=self.fetch_release, args=(owner, repo), daemon=True).start()

    def fetch_release(self, owner, repo):
        url = f"https://api.github.com/repos/{owner}/{repo}/releases/latest"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": APP_NAME})
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.load(r)
            tag = data.get("tag_name", "")
            self.root.after(0, lambda: self.latest_lbl.configure(text=f"{self.t('latest')}: {tag}"))
            if ver_tuple(tag) <= ver_tuple(APP_VERSION):
                self.root.after(0, lambda: messagebox.showinfo(APP_NAME, self.t("up_to_date", v=APP_VERSION)))
            else:
                self.pending_version = tag
                def ask():
                    ans = messagebox.askyesno(APP_NAME, self.t("new_version", v=tag, c=APP_VERSION))
                    if ans:
                        self.start_update_download(data)
                self.root.after(0, ask)
        except urllib.error.HTTPError as e:
            self.root.after(0, lambda: messagebox.showerror(APP_NAME, f"GitHub {e.code}"))
        except Exception as e:  # noqa: BLE001
            self.root.after(0, lambda: messagebox.showerror(APP_NAME, str(e)))
        finally:
            self.root.after(0, lambda: setattr(self, "update_busy", False))

    def start_update_download(self, release):
        asset = next((a for a in release.get("assets", []) if a["name"].lower().endswith(".zip")), None)
        if asset is None:
            messagebox.showerror(APP_NAME, "No ZIP asset")
            return
        self.update_busy = True
        self.set_status("DOWNLOADING...", self.accent)
        self.update_log_line("⬇ " + asset["name"])
        threading.Thread(target=self.download_worker, args=(asset["browser_download_url"],), daemon=True).start()

    def download_worker(self, url):
        try:
            tmp_root = os.path.join(tempfile.gettempdir(), "CastScreenUpdate")
            shutil.rmtree(tmp_root, ignore_errors=True)
            os.makedirs(tmp_root, exist_ok=True)
            zip_path = os.path.join(tmp_root, "update.zip")
            urllib.request.urlretrieve(url, zip_path)
            app_dir = os.path.join(tmp_root, "app")
            shutil.unpack_archive(zip_path, app_dir)
            if not os.path.isfile(os.path.join(app_dir, "CastScreen.exe")):
                raise RuntimeError("No CastScreen.exe in archive")
            self.log_queue.put(("update_ready", app_dir))
        except Exception as e:  # noqa: BLE001
            self.log_queue.put(("update_error", str(e)))

    def update_ready(self, app_dir):
        self.update_busy = False
        ans = messagebox.askyesno(APP_NAME, self.t("update_ready_q"))
        if not ans:
            self.set_status("UPDATE DOWNLOADED", self.accent)
            return
        bat = os.path.join(tempfile.gettempdir(), "castscreen_update.bat")
        vbs = os.path.join(tempfile.gettempdir(), "castscreen_shortcut.vbs")
        dst = ROOT
        ver = getattr(self, "pending_version", APP_VERSION)

        # VBScript: створює ярлики CastScreen.lnk на робочих столах після оновлення
        vbs_content = "\r\n".join([
            'Set ws = CreateObject("WScript.Shell")',
            'Set lnk = ws.CreateShortcut(WScript.Arguments(0))',
            'lnk.TargetPath = WScript.Arguments(1) & "\\CastScreen.exe"',
            'lnk.WorkingDirectory = WScript.Arguments(1)',
            'lnk.IconLocation = WScript.Arguments(1) & "\\castscreen.ico,0"',
            'lnk.Description = "CastScreen 2.2 - Android / iOS Mirror"',
            'lnk.Save',
        ]) + "\r\n"
        with open(vbs, "w", encoding="ascii", newline="") as f:
            f.write(vbs_content)

        exe = os.path.join(dst, "CastScreen.exe")
        lines = [
            "@echo off", "chcp 65001 >nul", "ping -n 5 127.0.0.1 >nul",
            f'if not exist "{dst}" md "{dst}"',
            f'xcopy /E /Y /I /Q "{app_dir}\\*" "{dst}\\" >nul',
            f'echo {ver}> "{dst}\\version.txt"',
            f'cscript //Nologo "{vbs}" "%USERPROFILE%\\Desktop\\CastScreen.lnk" "{dst}" >nul',
            f'cscript //Nologo "{vbs}" "%USERPROFILE%\\OneDrive\\Desktop\\CastScreen.lnk" "{dst}" >nul',
            f'del "{vbs}" >nul 2>&1',
            f'start "" "{exe}"',
            f'rmdir /S /Q "{app_dir}" >nul 2>&1',
            'del "%~f0" >nul 2>&1',
        ]
        with open(bat, "w", encoding="utf-8", newline="") as f:
            f.write("\r\n".join(lines) + "\r\n")
        subprocess.Popen(["cmd", "/c", bat],
                         creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NO_WINDOW)
        try:
            self.icon.stop()
        except Exception:  # noqa: BLE001
            pass
        self.root.destroy()

    def show_help(self):
        win = tk.Toplevel(self.root)
        win.title(self.t("help_title"))
        win.geometry("620x480")
        win.configure(bg=hx(BG))
        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=self.t("help_title"),
                  font=("Segoe UI Semibold", 14), foreground=hx(INK)).pack(anchor="w", pady=(0, 10))
        box = scrolledtext.ScrolledText(frame, wrap="word", bg="#fafbfc", fg=hx(INK),
                                        font=("Segoe UI", 10), relief="flat", padx=12, pady=10)
        box.pack(fill="both", expand=True)
        box.insert("1.0", self.t("help_text"))
        box.configure(state="disabled")
        ttk.Button(frame, text="OK", command=win.destroy).pack(pady=(12, 0))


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
    if not acquire_single_instance():
        return
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
