# -*- coding: utf-8 -*-
"""
CastScreen 1.5 — вкладки, багатомовність, теми оформлення.
Головне вікно: шапка + вкладки Devices / Graphics / Settings / Update.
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
APP_VERSION = "1.7"
SCRCPY_VERSION = "5.1"

W, H = 1360, 720
TAB_X, TAB_Y, TAB_W, TAB_H = 256, 146, 1080, 546
SIDE_X, SIDE_Y, SIDE_W, SIDE_H = 20, 146, 220, 546

# ---------- Мови ----------
LANGS = {"uk": "Українська", "ru": "Русский", "en": "English"}

T = {
    "uk": {
        "sub": "ДЗЕРКАЛО ANDROID / КЕРУВАННЯ / БЕЗ ВОДЯНОГО ЗНАКА",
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
        "settings_lang": "МОВА ІНТЕРФЕЙСУ", "settings_theme": "КОЛІР ІНТЕРФЕЙСУ",
        "settings_update": "ОНОВЛЕННЯ", "update_card": "ПЕРЕВІРКА ОНОВЛЕНЬ",
        "refresh_tip": "Оновити список пристроїв", "help_tip": "Інструкція / довідка",
        "update_tip": "Перевірити оновлення на GitHub", "tray_tip": "Сховати вікно в трей",
        "quit_tip": "Вийти з програми",
        "blur_on": "БЛЮР: УВІМКН.", "blur_off": "БЛЮР: ВИМКН.",
        "blur_tip": "Розмити / повернути екран (демо-режим)",
        "blur_label": "ДЕМО-РЕЖИМ · ЕКРАН РОЗМИТИЙ",
        "connect_tip": "Підключити по Wi-Fi",
        "disconnect_tip": "Відключити Wi-Fi", "adb_tip": "Перевірити ADB і scrcpy",
        "clear_tip": "Очистити журнал", "start_tip": "Почати / зупинити показ",
        "seg_tip": "Перемкнути USB / Wi-Fi", "ip_tip": "IP-адреса телефону з портом",
        "res_tip": "Роздільна здатність", "fps_tip": "Частота кадрів", "q_tip": "Якість (бітрейт)",
        "ctrl_tip": "Керувати телефоном з ПК", "sound_tip": "Передавати звук на ПК",
        "top_tip": "Поверх усіх вікон", "touch_tip": "Показувати дотики",
        "empty": "Підключи телефон по USB і натисни ⟳",
        "found": "Знайдено пристроїв: {n}. Обери потрібний.",
        "usb": "USB-КАБЕЛЬ", "wifi": "WI-FI", "address": "АДРЕСА",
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
            "1. Увімкни «Режим розробника»: 7 разів натисни «Номер збірки».\n"
            "2. Увімкни «Отладку по USB» у параметрах розробника.\n"
            "3. Підключи кабель і підтвердь дозвіл.\n"
            "4. На вкладці «Пристрої» обери телефон.\n"
            "5. На вкладці «Графіка» натисни «ПОЧАТИ ПОКАЗ».\n\n"
            "Керування: ЛКМ — тап, тягнути — свайп, колесо — прокрутка.\n"
            "Тумблер CONTROL вимикає керування.\n\n"
            "Якщо гра вилітає / INJECT_EVENTS: вимкни CONTROL або на Xiaomi\n"
            "увімкни «Отладка по USB (настройки безопасности)».\n\n"
            "Мову та колір змінюй на вкладці «Налаштування».\n"
            "Оновлення — на вкладці «Оновлення».\n"
        ),
    },
    "ru": {
        "sub": "ЗЕРКАЛО ANDROID / УПРАВЛЕНИЕ / БЕЗ ВОДЯНОГО ЗНАКА",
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
        "settings_lang": "ЯЗЫК ИНТЕРФЕЙСА", "settings_theme": "ЦВЕТ ИНТЕРФЕЙСА",
        "settings_update": "ОБНОВЛЕНИЕ", "update_card": "ПРОВЕРКА ОБНОВЛЕНИЙ",
        "refresh_tip": "Обновить список устройств", "help_tip": "Инструкция / справка",
        "update_tip": "Проверить обновление на GitHub", "tray_tip": "Свернуть в трей",
        "quit_tip": "Выйти из программы",
        "blur_on": "БЛЮР: ВКЛ", "blur_off": "БЛЮР: ВЫКЛ",
        "blur_tip": "Размыть / вернуть экран (демо-режим)",
        "blur_label": "ДЕМО-РЕЖИМ · ЭКРАН РАЗМЫТ",
        "connect_tip": "Подключить по Wi-Fi",
        "disconnect_tip": "Отключить Wi-Fi", "adb_tip": "Проверить ADB и scrcpy",
        "clear_tip": "Очистить журнал", "start_tip": "Начать / остановить показ",
        "seg_tip": "Переключить USB / Wi-Fi", "ip_tip": "IP-адрес телефона с портом",
        "res_tip": "Разрешение", "fps_tip": "Частота кадров", "q_tip": "Качество (битрейт)",
        "ctrl_tip": "Управлять телефоном с ПК", "sound_tip": "Передавать звук на ПК",
        "top_tip": "Поверх всех окон", "touch_tip": "Показывать касания",
        "empty": "Подключи телефон по USB и нажми ⟳",
        "found": "Найдено устройств: {n}. Выбери нужное.",
        "usb": "USB-КАБЕЛЬ", "wifi": "WI-FI", "address": "АДРЕС",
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
            "1. Включи «Режим разработчика»: 7 раз нажми «Номер сборки».\n"
            "2. Включи «Отладку по USB» в параметрах разработчика.\n"
            "3. Подключи кабель и подтверди разрешение.\n"
            "4. Вкладка «Устройства» — выбери телефон.\n"
            "5. Вкладка «Графика» — нажми «НАЧАТЬ ПОКАЗ».\n\n"
            "Управление: ЛКМ — тап, тянуть — свайп, колесо — прокрутка.\n"
            "Тумблер CONTROL выключает управление.\n\n"
            "Если игра вылетает / INJECT_EVENTS: выключи CONTROL или на Xiaomi\n"
            "включи «Отладка по USB (настройки безопасности)».\n\n"
            "Язык и цвет меняются во вкладке «Настройки».\n"
            "Обновление — во вкладке «Обновление».\n"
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
        "settings_lang": "INTERFACE LANGUAGE", "settings_theme": "INTERFACE COLOR",
        "settings_update": "UPDATE", "update_card": "CHECK FOR UPDATES",
        "refresh_tip": "Refresh device list", "help_tip": "Help / instructions",
        "update_tip": "Check GitHub for updates", "tray_tip": "Hide window to tray",
        "quit_tip": "Quit application",
        "blur_on": "BLUR: ON", "blur_off": "BLUR: OFF",
        "blur_tip": "Blur / unblur the phone screen (demo mode)",
        "blur_label": "DEMO MODE · SCREEN BLURRED",
        "connect_tip": "Connect over Wi-Fi",
        "disconnect_tip": "Disconnect Wi-Fi", "adb_tip": "Check ADB and scrcpy",
        "clear_tip": "Clear log", "start_tip": "Start / stop mirroring",
        "seg_tip": "Switch USB / Wi-Fi", "ip_tip": "Phone IP address with port",
        "res_tip": "Resolution", "fps_tip": "Frame rate", "q_tip": "Quality (bitrate)",
        "ctrl_tip": "Control phone from PC", "sound_tip": "Forward phone audio to PC",
        "top_tip": "Always on top", "touch_tip": "Show physical touches",
        "empty": "Connect phone via USB and press ⟳",
        "found": "Devices found: {n}. Choose one.",
        "usb": "USB CABLE", "wifi": "WI-FI", "address": "ADDRESS",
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
            "1. Enable Developer options: tap Build number 7 times.\n"
            "2. Enable USB debugging in Developer options.\n"
            "3. Connect the cable and allow USB debugging.\n"
            "4. Devices tab — choose your phone.\n"
            "5. Graphics tab — press START MIRRORING.\n\n"
            "Control: left click — tap, drag — swipe, wheel — scroll.\n"
            "CONTROL toggle disables phone control.\n\n"
            "If a game crashes / INJECT_EVENTS: turn off CONTROL or on Xiaomi\n"
            "enable 'USB debugging (Security Settings)'.\n\n"
            "Language and color are in Settings tab.\n"
            "Updates are in Update tab.\n"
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

        self.mode = tk.StringVar(value="usb")
        self.ctrl_var = tk.BooleanVar(value=True)
        self.sound_var = tk.BooleanVar(value=True)
        self.top_var = tk.BooleanVar(value=False)
        self.touch_var = tk.BooleanVar(value=False)
        self.res_var = tk.StringVar(value="1080p")
        self.fps_var = tk.StringVar(value="60")
        self.quality_var = tk.StringVar(value="HIGH")
        self.ip_var = tk.StringVar(value="192.168.1.100:5555")

        root.title(f"{APP_NAME} {APP_VERSION} — Android Mirror")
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
        self.pump_log()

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
        d.rounded_rectangle((x0, y0 + 2, x1, y1 + 2), radius=8, fill=(222, 226, 232))
        d.rounded_rectangle(box, radius=8, fill=WHITE, outline=BORDER, width=1)

    def page_header(self, d, x, y, kind, text):
        icon(d, kind, x + 8, y + 8, self.accent, 16)
        d.text((x + 22, y), text, font=font(12, True), fill=INK)
        d.line((x + 22, y + 18, x + 210, y + 18), fill=(232, 235, 239), width=1)

    def build_root_background(self):
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        for x in range(0, W, 40):
            d.line((x, 0, x, H), fill=GRID, width=1)
        for y in range(0, H, 40):
            d.line((0, y, W, y), fill=GRID, width=1)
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

    def build_statusbar(self):
        if hasattr(self, "status"):
            self.status.destroy()
            self.bin_status.destroy()
        self.status = tk.Label(self.root, text="READY", fg=hx(self.accent), bg=hx(BG),
                               font=("Segoe UI", 9), anchor="w")
        self.status.place(x=28, y=692, width=560)
        self.bin_status = tk.Label(self.root, text="", fg=hx(MUTED), bg=hx(BG),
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
        img = Image.new("RGBA", (328, 34), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        pale = tuple(int(self.accent[i] * 0.15 + 255 * 0.85) for i in range(3))
        for i, (label, kind, on) in enumerate([(self.t("usb"), "plug", active == "usb"),
                                                (self.t("wifi"), "wifi", active == "wifi")]):
            x = i * 164
            d.rounded_rectangle((x, 0, x + 158, 33), radius=7,
                                fill=pale if on else WHITE, outline=self.accent if on else BORDER, width=1)
            icon(d, kind, x + 18, 17, self.accent if on else MUTED, 15)
            d.text((x + 34, 17), label, font=font(10, True),
                   fill=self.accent if on else MUTED, anchor="lm")
        return img

    def start_pil(self, running):
        img = Image.new("RGBA", (1040, 60), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        if running:
            d.rounded_rectangle((0, 0, 1039, 59), radius=8, fill=(250, 240, 240), outline=DANGER, width=2)
            icon(d, "stop", 430, 30, DANGER, 20)
            d.text((456, 30), self.t("stop"), font=font(19, True), fill=DANGER, anchor="lm")
        else:
            d.rounded_rectangle((0, 0, 1039, 59), radius=8, fill=self.accent, outline=self.accent, width=1)
            icon(d, "play", 408, 30, WHITE, 20)
            d.text((434, 30), self.t("start"), font=font(19, True), fill=WHITE, anchor="lm")
        return img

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
        img = Image.new("RGBA", (204, 36), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((0, 0, 203, 35), radius=7,
                            fill=(44, 49, 59) if active else (31, 35, 43))
        if active:
            d.rounded_rectangle((0, 6, 3, 29), radius=1, fill=self.accent)
        col = self.accent if active else (126, 135, 150)
        icon(d, kind, 20, 18, col, 15)
        d.text((38, 18), text, font=font(10, True),
               fill=(245, 248, 252) if active else (162, 170, 183), anchor="lm")
        if badge:
            d.rounded_rectangle((152, 9, 198, 27), radius=9,
                                fill=(32, 58, 40), outline=(76, 150, 92), width=1)
            d.text((175, 18), self.t("beta"), font=font(8, True),
                   fill=(110, 200, 130), anchor="mm")
        return img

    def build_sidebar(self):
        self.sidebar = tk.Frame(self.root, bg="#1f232b")
        self.sidebar.place(x=SIDE_X, y=SIDE_Y, width=SIDE_W, height=SIDE_H)
        groups = [
            (self.t("group_main"), [
                ("home", "nav_home", "home", "devices", None, False),
                ("update", "nav_update", "update", "update", None, False),
            ]),
            (self.t("group_monitor"), [
                ("graphics", "nav_graphics", "sliders", "graphics", None, False),
                ("control", "nav_control", "control", "graphics", None, False),
                ("sound", "nav_sound", "sound", "graphics", None, False),
            ]),
            (self.t("group_tune"), [
                ("connect", "nav_connect", "plug", "settings", None, False),
                ("lang", "nav_lang", "globe", "settings", None, False),
                ("theme", "nav_theme", "palette", "settings", None, False),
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
            tk.Label(self.sidebar, text=group_title, bg="#1f232b", fg="#798290",
                     font=("Segoe UI", 9, "bold")).place(x=12, y=y)
            y += 24
            for key, label_key, kind, page, action, badge in items:
                idx = len(self.nav_items)
                self.photo(f"nav_{idx}", self.sidebar_item_pil(self.t(label_key), kind, False, badge))
                lbl = tk.Label(self.sidebar, image=self.imgs[f"nav_{idx}"], bd=0, cursor="hand2")
                lbl.place(x=8, y=y)
                focus_map = {"home": "home", "graphics": "quality", "control": "control",
                             "sound": "sound", "connect": "connect", "lang": "lang",
                             "theme": "theme"}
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
                  "lang": "LANGUAGE", "theme": "THEME", "quality": "QUALITY", "home": "DEVICES"}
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
        self.focus_refs = {}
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
        for name in ("devices", "graphics", "settings", "update"):
            f = ttk.Frame(self.content)
            f.place(x=0, y=0, width=TAB_W, height=TAB_H)
            self.pages[name] = f
            self.draw_page_bg(name, f)
        self.build_devices_page()
        self.build_graphics_page()
        self.build_settings_page()
        self.build_update_page()
        self.active_page = old if old in self.pages else "devices"
        self.build_sidebar()
        self.show_page(self.active_page)
        self.build_statusbar()

    def page_canvas_bg(self, name, master):
        img = Image.new("RGB", (TAB_W, TAB_H), BG)
        d = ImageDraw.Draw(img)
        for x in range(0, TAB_W, 40):
            d.line((x, 0, x, TAB_H), fill=GRID, width=1)
        for y in range(0, TAB_H, 40):
            d.line((0, y, TAB_W, y), fill=GRID, width=1)
        if name == "devices":
            self.card(d, (0, 0, 520, TAB_H - 2))
            self.card(d, (536, 0, TAB_W - 2, TAB_H - 2))
            self.page_header(d, 16, 14, "phone", self.t("devices"))
            self.page_header(d, 552, 14, "plug", self.t("connection"))
            d.rounded_rectangle((16, 50, 504, 300), radius=4, fill=(250, 251, 252), outline=BORDER, width=1)
            d.line((16, 76, 504, 76), fill=(226, 230, 235), width=1)
            d.text((552, 158), self.t("address"), font=font(10, True), fill=MUTED)
        elif name == "graphics":
            self.card(d, (0, 0, TAB_W - 2, 250))
            self.card(d, (0, 266, TAB_W - 2, 420))
            self.card(d, (0, 436, TAB_W - 2, TAB_H - 2))
            self.page_header(d, 16, 14, "sliders", self.t("quality"))
            self.page_header(d, 16, 280, "control", self.t("control_audio"))
            self.page_header(d, 16, 450, "play", self.t("start_card"))
            for x in (16, 368, 720):
                d.rounded_rectangle((x, 70, x + 336, 220), radius=6,
                                    fill=(249, 250, 252), outline=(220, 225, 231), width=1)
            for x, label, kind in [(16, self.t("resolution"), "monitor"),
                                   (368, self.t("frame_rate"), "gauge"),
                                   (720, self.t("bitrate"), "bar")]:
                icon(d, kind, x + 14, 94, MUTED, 14)
                d.text((x + 30, 86), label, font=font(10), fill=MUTED)
            for x, label, kind in [(16, self.t("control"), "control"), (284, self.t("sound"), "sound"),
                                   (552, self.t("on_top"), "ontop"), (820, self.t("touches"), "touch")]:
                icon(d, kind, x, 346, self.accent, 15)
                d.text((x + 20, 338), label, font=font(10, True), fill=INK)
        elif name == "settings":
            self.card(d, (0, 0, 520, 250))
            self.card(d, (0, 266, 520, TAB_H - 2))
            self.card(d, (536, 0, TAB_W - 2, TAB_H - 2))
            self.page_header(d, 16, 14, "plug", self.t("connection"))
            self.page_header(d, 16, 280, "globe", self.t("settings_title"))
            self.page_header(d, 552, 14, "help", self.t("info_title"))
            d.text((16, 86), self.t("address"), font=font(10, True), fill=MUTED)
            d.text((16, 348), self.t("language"), font=font(11, True), fill=INK)
            d.text((16, 414), self.t("theme"), font=font(11, True), fill=INK)
        else:
            self.card(d, (0, 0, TAB_W - 2, TAB_H - 2))
            self.page_header(d, 16, 14, "update", self.t("update_card"))
            d.text((16, 70), f"{APP_NAME} {APP_VERSION}", font=font(20, True), fill=INK)
            d.text((16, 110), self.t("sub"), font=font(10), fill=MUTED)
        key = "pagebg_" + name
        self.imgs[key] = ImageTk.PhotoImage(img)
        lbl = tk.Label(master, image=self.imgs[key], bd=0)
        lbl.place(x=0, y=0)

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
        self.text_btn("connect", self.t("connect"), 220, 34, self.wifi_connect, "plug", p, self.t("connect_tip")).place(x=552, y=230)
        self.text_btn("disconnect", self.t("disconnect"), 220, 34, self.wifi_disconnect, "quit", p, self.t("disconnect_tip")).place(x=788, y=230)
        self.text_btn("adb2", "ADB", 150, 32, self.check_binaries_verbose, "check", p, self.t("adb_tip")).place(x=552, y=286)
        self.text_btn("tray2", "TRAY", 150, 32, self.hide_to_tray, "tray", p, self.t("tray_tip")).place(x=712, y=286)
        self.log = scrolledtext.ScrolledText(p, height=9, wrap="word", bg="#fafbfc", fg=hx(INK),
                                             font=("Consolas", 9), insertbackground=hx(INK),
                                             relief="flat", borderwidth=1, padx=8, pady=6)
        self.log.configure(state="disabled")
        self.log.place(x=552, y=334, width=506, height=180)
        self.text_btn("clear", "CLEAR", 80, 24, self.clear_log, "clear", p, self.t("clear_tip")).place(x=978, y=300)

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

        tips = {"ctrl": "ctrl_tip", "sound": "sound_tip", "top": "top_tip", "touch": "touch_tip"}
        self.toggles = {}
        for key, var, x in [("ctrl", self.ctrl_var, 16), ("sound", self.sound_var, 284),
                            ("top", self.top_var, 552), ("touch", self.touch_var, 820)]:
            self.photo("tog2_" + key, self.toggle_pil(var.get()))
            lbl = tk.Label(p, image=self.imgs["tog2_" + key], bd=0, cursor="hand2")
            lbl.place(x=x, y=372)
            lbl.bind("<Button-1>", lambda e, v=var, k=key: self.flip_toggle(v, k))
            ToolTip(lbl, self.t(tips[key]))
            self.toggles[key] = lbl
            self.focus_refs[key] = lbl

        self.photo("start_n", self.start_pil(False))
        self.photo("start_r", self.start_pil(True))
        self.start_lbl = tk.Label(p, image=self.imgs["start_n"], bd=0, cursor="hand2")
        self.start_lbl.place(x=20, y=444)
        self.start_lbl.bind("<Button-1>", lambda e: self.toggle_mirror())
        ToolTip(self.start_lbl, self.t("start_tip"))

        self.photo("blur_btn_n", self.blur_btn_pil(False))
        self.photo("blur_btn_r", self.blur_btn_pil(True))
        self.blur_btn = tk.Label(p, image=self.imgs["blur_btn_n" if not self.blur_on else "blur_btn_r"],
                                 bd=0, cursor="hand2")
        self.blur_btn.place(x=20, y=508)
        self.blur_btn.bind("<Button-1>", lambda e: self.toggle_blur())
        ToolTip(self.blur_btn, self.t("blur_tip"))
        self.blur_toggles.append((self.blur_btn, "blur_graph"))

    def stat_label(self, text, master, x):
        lbl = tk.Label(master, text=text, fg=hx(INK), bg="#f9fafc",
                       font=("Segoe UI Semibold", 18))
        lbl.place(x=x + 14, y=126, width=308)
        return lbl

    def build_settings_page(self):
        p = self.pages["settings"]

        # Ліва колонка, верхня картка — підключення
        self.photo("seg_settings", self.segmented_pil(self.mode.get()))
        seg2 = tk.Label(p, image=self.imgs["seg_settings"], bd=0, cursor="hand2")
        seg2.place(x=16, y=44)
        seg2.bind("<Button-1>", self.toggle_mode)
        ToolTip(seg2, self.t("seg_tip"))
        self.segs.append(seg2)

        ip2 = tk.Entry(p, textvariable=self.ip_var, bg="#fafbfc", fg=hx(INK),
                       insertbackground=hx(INK), bd=1, relief="solid",
                       font=("Segoe UI", 9), disabledbackground="#fafbfc",
                       disabledforeground=hx(MUTED))
        ip2.place(x=16, y=116, width=488, height=26)
        ip2.configure(state="disabled")
        ToolTip(ip2, self.t("ip_tip"))
        self.ip_entries.append(ip2)
        self.focus_refs["connect"] = ip2
        self.text_btn("connect_set", self.t("connect"), 230, 34, self.wifi_connect,
                      "plug", p, self.t("connect_tip")).place(x=16, y=164)
        self.text_btn("disconnect_set", self.t("disconnect"), 230, 34, self.wifi_disconnect,
                      "quit", p, self.t("disconnect_tip")).place(x=274, y=164)

        # Ліва колонка, нижня картка — налаштування
        self.lang_combo = ttk.Combobox(p, state="readonly", values=list(LANGS.values()), width=20)
        self.lang_combo.set(LANGS[self.lang])
        self.lang_combo.place(x=16, y=374, width=488)
        self.lang_combo.bind("<<ComboboxSelected>>", self.on_language)
        self.focus_refs["lang"] = self.lang_combo
        theme_vals = [THEMES[k][1][self.lang] for k in THEMES]
        self.theme_combo = ttk.Combobox(p, state="readonly", values=theme_vals, width=20)
        self.theme_combo.place(x=16, y=440, width=488)
        self.theme_combo.set(THEMES[self.theme][1][self.lang])
        self.theme_combo.bind("<<ComboboxSelected>>", self.on_theme)
        self.focus_refs["theme"] = self.theme_combo

        self.photo("tog_set_blur", self.toggle_pil(self.blur_on))
        blur_toggle = tk.Label(p, image=self.imgs["tog_set_blur"], bd=0, cursor="hand2")
        blur_toggle.place(x=16, y=486)
        blur_toggle.bind("<Button-1>", lambda e: self.toggle_blur())
        ToolTip(blur_toggle, self.t("blur_tip"))
        self.blur_toggles.append((blur_toggle, "blur_settings"))
        bl = tk.Label(p, text=self.t("blur_on") if self.blur_on else self.t("blur_off"),
                      fg=hx(INK), bg="#ffffff", font=("Segoe UI", 10, "bold"))
        bl.place(x=78, y=492)
        self.blur_labels.append(bl)

        # Права картка — інформація та оновлення
        self.text_btn("upd_settings", self.t("check_updates"), 488, 40,
                      self.check_updates, "update", p, self.t("update_tip")).place(x=552, y=80)
        self.ver_info = tk.Label(p, text=f"{self.t('current')}: {APP_VERSION}",
                                 fg=hx(INK), bg="#ffffff", font=("Segoe UI", 11))
        self.ver_info.place(x=552, y=140)
        self.text_btn("help_set", self.t("help_tip"), 488, 36,
                      self.show_help, "help", p).place(x=552, y=190)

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

    def update_stats(self):
        if hasattr(self, "res_lbl"):
            self.res_lbl.configure(text=self.res_var.get())
            self.fps_lbl.configure(text=self.fps_var.get())
            self.quality_lbl.configure(text=self.quality_var.get())

    def flip_toggle(self, var, key):
        var.set(not var.get())
        self.photo("tog2_" + key, self.toggle_pil(var.get()))
        self.toggles[key].configure(image=self.imgs["tog2_" + key])

    def toggle_mode(self, _e=None):
        self.mode.set("wifi" if self.mode.get() == "usb" else "usb")
        for i, seg in enumerate(self.segs):
            key = f"seg_all_{i}"
            self.imgs[key] = ImageTk.PhotoImage(self.segmented_pil(self.mode.get()).convert("RGBA"))
            seg.configure(image=self.imgs[key])
        for entry in self.ip_entries:
            entry.configure(state="normal" if self.mode.get() == "wifi" else "disabled")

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
            self.blur_text = tk.Label(self.blur_overlay, text=self.t("blur_label"),
                                      bg="#dfe4ea", fg=hx(INK),
                                      font=("Segoe UI Semibold", 16))
            self.blur_text.place(relx=0.5, rely=0.5, anchor="center")
        self.blur_lbl.configure(image=self.frosted_image(w, h))
        self.blur_overlay.geometry(f"{w}x{h}+{x}+{y}")
        self.blur_text.configure(text=self.t("blur_label"))
        self.blur_overlay.lift()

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
        self.icon = pystray.Icon(APP_NAME, image, f"{APP_NAME} — Android Mirror", menu)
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
        if self.icon is not None:
            try:
                self.icon.stop()
            except Exception:  # noqa: BLE001
                pass
        if self.after_id:
            self.root.after_cancel(self.after_id)
        self.root.destroy()

    # ---------- Утиліти ----------
    def log_line(self, text):
        if not hasattr(self, "log"):
            return
        self.log.configure(state="normal")
        self.log.insert("end", text.rstrip() + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def update_log_line(self, text):
        self.update_log.configure(state="normal")
        self.update_log.insert("end", text.rstrip() + "\n")
        self.update_log.see("end")
        self.update_log.configure(state="disabled")

    def clear_log(self):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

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
        self.start_lbl.configure(image=self.imgs["start_r"])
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
                        if hasattr(self, "start_lbl"):
                            self.start_lbl.configure(image=self.imgs["start_n"])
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
        if hasattr(self, "start_lbl"):
            self.start_lbl.configure(image=self.imgs["start_n"])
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
        bat = os.path.join(tempfile.gettempdir(), "castscreen_update.bat")
        dst = ROOT
        internal = os.path.join(dst, "_internal")
        ver = getattr(self, "pending_version", APP_VERSION)
        lines = [
            "@echo off", "chcp 65001 >nul", "ping -n 5 127.0.0.1 >nul",
            f'if exist "{dst}" rmdir /S /Q "{dst}"',
            f'md "{dst}"',
            f'xcopy /E /Y /I /Q "{app_dir}\\*" "{dst}\\" >nul',
            f'echo {ver}> "{dst}\\version.txt"',
            f'start "" "{os.path.join(dst, "CastScreen.exe")}"',
            f'rmdir /S /Q "{app_dir}"', 'del "%~f0"',
        ]
        with open(bat, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        if ans:
            subprocess.Popen(["cmd", "/c", bat],
                             creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NO_WINDOW)
            try:
                self.icon.stop()
            except Exception:  # noqa: BLE001
                pass
            self.root.destroy()
        else:
            self.set_status("UPDATE DOWNLOADED", self.accent)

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


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
