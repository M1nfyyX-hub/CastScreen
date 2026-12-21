# -*- coding: utf-8 -*-
"""
CastScreen 1.3 — светлый стиль «вайрфрейм»: белые карточки, тонкие рамки,
иконки у всех элементов. Зеркало Android + управление, без водяного знака.
"""

import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
import urllib.error
import urllib.request
from tkinter import ttk, messagebox, scrolledtext

import pystray
from PIL import Image, ImageDraw, ImageFont, ImageTk

APP_NAME = "CastScreen"
APP_VERSION = "1.4"
SCRCPY_VERSION = "5.1"

W, H = 1120, 740

# Палитра вайрфрейма
BG = (244, 246, 248)
GRID = (231, 234, 238)
WHITE = (255, 255, 255)
BORDER = (203, 209, 217)
TEXT_HEX = "#1a1d21"
MUTED_HEX = "#6b7280"
INK = (26, 29, 33)
MUTED = (107, 114, 128)
ACCENT = (37, 99, 235)
ACCENT_PALE = (235, 242, 255)
DANGER = (220, 38, 38)
GREEN = (16, 185, 129)

F_TITLE = ("Segoe UI Semibold", 26)
F_BOLD = ("Segoe UI Semibold", 11)
F_NORMAL = ("Segoe UI", 10)
F_SMALL = ("Segoe UI", 9)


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


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def run_cmd(args, timeout=20):
    try:
        p = subprocess.run(
            args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        return p.returncode, p.stdout.strip()
    except FileNotFoundError:
        return 1, "Файл не найден: " + args[0]
    except subprocess.TimeoutExpired:
        return 1, "Превышено время ожидания"
    except Exception as e:  # noqa: BLE001
        return 1, "Ошибка: " + str(e)


def ver_tuple(s):
    digits = "".join(ch if ch.isdigit() or ch == "." else "" for ch in str(s))
    parts = [p for p in digits.split(".") if p]
    try:
        return tuple(int(p) for p in parts)
    except ValueError:
        return (0,)


# ---------- Простые линейные иконки ----------
def icon(d, kind, x, y, color, size=18):
    """Рисует иконку с центром в (x, y)."""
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
    elif kind == "service":
        d.ellipse((x - 7, y - 7, x + 3, y + 3), outline=c, width=w)
        d.line((x + 2, y + 2, x + 8, y + 8), fill=c, width=w)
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
    """Маленька підказка при наведенні на елемент."""

    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip = None
        self.after_id = None
        widget.bind("<Enter>", self.schedule, add="+")
        widget.bind("<Leave>", self.hide, add="+")
        widget.bind("<Motion>", self.on_motion, add="+")
        widget.bind("<Button-1>", self.hide, add="+")

    def schedule(self, _event=None):
        if self.tip is None and self.after_id is None:
            self.after_id = self.widget.after(350, self.show)

    def on_motion(self, _event=None):
        if self.tip is not None:
            self.hide()
            self.schedule()

    def show(self):
        self.after_id = None
        if self.tip is not None:
            return
        x = self.widget.winfo_pointerx() + 16
        y = self.widget.winfo_pointery() + 20
        self.tip = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        tk.Label(tw, text=self.text, bg=hx(INK), fg="#ffffff",
                 font=("Segoe UI", 9), padx=9, pady=5).pack()
        tw.attributes("-topmost", True)

    def hide(self, _event=None):
        if self.after_id is not None:
            self.widget.after_cancel(self.after_id)
            self.after_id = None
        if self.tip is not None:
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
        self.imgs = {}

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

        self.build_background()
        self.build_ui()
        self.setup_tray()
        self.check_binaries()
        self.refresh_devices()
        self.pump_log()

    # ---------- Фон і картки ----------
    def card(self, d, box):
        x0, y0, x1, y1 = box
        d.rounded_rectangle((x0, y0 + 2, x1, y1 + 2), radius=8, fill=(222, 226, 232))
        d.rounded_rectangle(box, radius=8, fill=WHITE, outline=BORDER, width=1)

    def header(self, d, x, y, kind, text):
        icon(d, kind, x + 8, y + 8, ACCENT, 16)
        d.text((x + 22, y), text, font=font(12, True), fill=INK)
        d.line((x + 22, y + 18, x + 210, y + 18), fill=(232, 235, 239), width=1)

    def build_background(self):
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        for x in range(0, W, 40):
            d.line((x, 0, x, H), fill=GRID, width=1)
        for y in range(0, H, 40):
            d.line((0, y, W, y), fill=GRID, width=1)

        # Картки
        for box in [(20, 150, 380, 386), (20, 402, 380, 596), (20, 612, 380, 724),
                    (396, 150, 1100, 246), (396, 262, 1100, 412),
                    (396, 428, 1100, 548), (396, 564, 1100, 724)]:
            self.card(d, box)

        # Шапка
        f = font(26, True)
        d.text((28, 16), "CAST", font=f, fill=INK)
        d.text((28 + d.textlength("CAST", font=f), 16), "SCREEN", font=f, fill=ACCENT)
        d.text((30, 54), "ANDROID MIRROR  /  CONTROL  /  NO WATERMARK", font=font(11), fill=MUTED)
        d.line((28, 132, 1092, 132), fill=BORDER, width=1)
        self.chip(d, 830, 30, f"v{APP_VERSION}", ACCENT)
        self.chip(d, 896, 30, "SCRCPY 5.1", INK)
        self.chip(d, 998, 30, "NO WATERMARK", GREEN)

        # Заголовки карток
        self.header(d, 36, 162, "phone", "DEVICES")
        self.header(d, 36, 414, "plug", "CONNECTION")
        self.header(d, 36, 624, "service", "SERVICE")
        self.header(d, 412, 276, "sliders", "OUTPUT QUALITY")
        self.header(d, 412, 442, "control", "CONTROL & AUDIO")
        self.header(d, 412, 578, "list", "ACTIVITY LOG")

        # Внутрішні панелі
        d.rounded_rectangle((36, 190, 364, 330), radius=4, fill=(250, 251, 252), outline=BORDER, width=1)
        d.line((36, 216, 364, 216), fill=(226, 230, 235), width=1)
        for x in (412, 640, 868):
            d.rounded_rectangle((x, 306, x + 216, 396), radius=6,
                                fill=(249, 250, 252), outline=(220, 225, 231), width=1)
        d.rounded_rectangle((412, 610, 1084, 710), radius=4,
                            fill=(250, 251, 252), outline=BORDER, width=1)

        # Підписи
        d.text((36, 492), "ADDRESS", font=font(10, True), fill=MUTED)
        icon(d, "plug", 26, 501, MUTED, 14)
        for x, label, kind in [(412, "RESOLUTION", "monitor"), (640, "FRAME RATE", "gauge"),
                               (868, "BITRATE", "bar")]:
            icon(d, kind, x + 12, 324, MUTED, 14)
            d.text((x + 26, 316), label, font=font(10), fill=MUTED)
        for x, label, kind in [(412, "CONTROL", "control"), (592, "SOUND", "sound"),
                               (772, "ON TOP", "ontop"), (952, "TOUCHES", "touch")]:
            icon(d, kind, x, 474, INK, 15)
            d.text((x + 20, 466), label, font=font(10, True), fill=INK)

        self.bg_photo = ImageTk.PhotoImage(img)
        tk.Label(self.root, image=self.bg_photo, bd=0).place(x=0, y=0)

    def chip(self, d, x, y, text, color):
        f = font(10, True)
        w = int(d.textlength(text, font=f)) + 22
        d.rounded_rectangle((x, y, x + w, y + 24), radius=12, fill=WHITE, outline=color, width=1)
        d.text((x + 11, y + 6), text, font=f, fill=color)

    # ---------- Генерація елементів ----------
    def photo(self, key, pil):
        self.imgs[key] = ImageTk.PhotoImage(pil.convert("RGBA"))
        return self.imgs[key]

    def button_pil(self, text, w, h, icon_kind=None, dark=False, danger=False, hover=False):
        if danger:
            bg = (234, 218, 218) if hover else (250, 240, 240)
            fg = DANGER
            border = DANGER
        elif dark:
            bg = (48, 55, 66) if hover else (26, 29, 33)
            fg = WHITE
            border = (26, 29, 33)
        else:
            bg = (232, 236, 241) if hover else WHITE
            fg = INK
            border = BORDER
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=7, fill=bg, outline=border, width=1)
        tx = w // 2
        if icon_kind:
            icon(d, icon_kind, 16, h // 2, fg, 16)
            tw = d.textlength(text, font=font(11, True))
            tx = (w + 14) // 2
            d.text((tx, h // 2), text, font=font(11, True), fill=fg, anchor="lm")
        else:
            d.text((tx, h // 2), text, font=font(11, True), fill=fg, anchor="mm")
        return img

    def text_button(self, key, text, w, h, cmd, icon_kind=None, dark=False, danger=False, fs=11, tip=None):
        self.photo(key + "_n", self.button_pil(text, w, h, icon_kind, dark, danger, False))
        self.photo(key + "_h", self.button_pil(text, w, h, icon_kind, dark, danger, True))
        lbl = tk.Label(self.root, image=self.imgs[key + "_n"], bd=0, cursor="hand2")
        lbl.bind("<Enter>", lambda e: lbl.configure(image=self.imgs[key + "_h"]))
        lbl.bind("<Leave>", lambda e: lbl.configure(image=self.imgs[key + "_n"]))
        lbl.bind("<Button-1>", lambda e: cmd())
        if tip:
            ToolTip(lbl, tip)
        return lbl

    def icon_button(self, key, kind, cmd, tip=None):
        def make(hover):
            img = Image.new("RGBA", (44, 44), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((0, 0, 43, 43), radius=8,
                                fill=(232, 236, 241) if hover else WHITE, outline=BORDER, width=1)
            icon(d, kind, 22, 22, ACCENT, 18)
            return img
        self.photo(key + "_n", make(False))
        self.photo(key + "_h", make(True))
        lbl = tk.Label(self.root, image=self.imgs[key + "_n"], bd=0, cursor="hand2")
        lbl.bind("<Enter>", lambda e: lbl.configure(image=self.imgs[key + "_h"]))
        lbl.bind("<Leave>", lambda e: lbl.configure(image=self.imgs[key + "_n"]))
        lbl.bind("<Button-1>", lambda e: cmd())
        if tip:
            ToolTip(lbl, tip)
        return lbl

    def toggle_pil(self, on):
        img = Image.new("RGBA", (52, 26), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        if on:
            d.rounded_rectangle((0, 0, 51, 25), radius=12, fill=ACCENT_PALE, outline=ACCENT, width=1)
            d.ellipse((29, 4, 47, 22), fill=ACCENT)
        else:
            d.rounded_rectangle((0, 0, 51, 25), radius=12, fill=(245, 247, 249), outline=BORDER, width=1)
            d.ellipse((4, 4, 22, 22), fill=(160, 168, 178))
        return img

    def segmented_pil(self, active):
        img = Image.new("RGBA", (328, 34), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        for i, (label, kind, on) in enumerate([("USB CABLE", "plug", active == "usb"),
                                                ("WI-FI", "wifi", active == "wifi")]):
            x = i * 164
            bg = ACCENT_PALE if on else WHITE
            border = ACCENT if on else BORDER
            d.rounded_rectangle((x, 0, x + 158, 33), radius=7, fill=bg, outline=border, width=1)
            icon(d, kind, x + 18, 17, ACCENT if on else MUTED, 15)
            d.text((x + 34, 17), label, font=font(10, True),
                   fill=ACCENT if on else MUTED, anchor="lm")
        return img

    def start_pil(self, running):
        img = Image.new("RGBA", (704, 96), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        if running:
            d.rounded_rectangle((0, 0, 703, 95), radius=8, fill=(250, 240, 240), outline=DANGER, width=2)
            icon(d, "stop", 250, 38, DANGER, 22)
            d.text((274, 38), "STOP MIRRORING", font=font(23, True), fill=DANGER, anchor="lm")
            sub = "CLICK TO END SESSION"
        else:
            d.rounded_rectangle((0, 0, 703, 95), radius=8, fill=INK, outline=INK, width=1)
            icon(d, "play", 232, 38, WHITE, 22)
            d.text((256, 38), "START MIRRORING", font=font(23, True), fill=WHITE, anchor="lm")
            sub = "USB / WI-FI  •  CONTROL  •  NO WATERMARK"
        d.text((352, 72), sub, font=font(10), fill=MUTED if running else (190, 198, 208), anchor="mm")
        return img

    # ---------- UI ----------
    def build_ui(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("Treeview", background="#fafbfc", fieldbackground="#fafbfc",
                    foreground=TEXT_HEX, rowheight=27, font=F_SMALL, borderwidth=0)
        s.configure("Treeview.Heading", background="#eef1f5", foreground=TEXT_HEX,
                    font=F_SMALL, borderwidth=1)
        s.map("Treeview", background=[("selected", hx(ACCENT_PALE))], foreground=[("selected", TEXT_HEX)])
        s.configure("TCombobox", fieldbackground="#ffffff", foreground=TEXT_HEX,
                    background="#ffffff", bordercolor=hx(BORDER), arrowcolor=hx(INK))
        s.map("TCombobox", fieldbackground=[("readonly", "#ffffff")], foreground=[("readonly", TEXT_HEX)])
        self.root.option_add("*TCombobox*Listbox.background", "#ffffff")
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT_HEX)
        self.root.option_add("*TCombobox*Listbox.selectBackground", hx(ACCENT_PALE))
        self.root.option_add("*TCombobox*Listbox.selectForeground", TEXT_HEX)

        # Верхні іконки
        self.icon_button("refresh", "refresh", self.refresh_devices, "Оновити список пристроїв").place(x=28, y=92)
        self.icon_button("help", "help", self.show_help, "Інструкція / довідка").place(x=82, y=92)
        self.icon_button("update", "update", self.check_updates, "Перевірити оновлення на GitHub").place(x=136, y=92)
        self.icon_button("tray", "tray", self.hide_to_tray, "Сховати вікно в трей").place(x=190, y=92)
        self.icon_button("quit", "quit", self.quit_app, "Вийти з програми повністю").place(x=244, y=92)

        # Пристрої
        self.tree = ttk.Treeview(self.root, columns=("dev", "state"), show="headings", height=5)
        self.tree.heading("dev", text="DEVICE")
        self.tree.heading("state", text="STATE")
        self.tree.column("dev", width=210, anchor="w")
        self.tree.column("state", width=106, anchor="center")
        self.tree.place(x=36, y=190, width=328, height=140)
        self.tree.bind("<<TreeviewSelect>>", self.on_select_device)
        self.dev_hint = tk.Label(self.root, text="Підключи телефон по USB і натисни ⟳",
                                 fg=MUTED_HEX, bg="#fafbfc", font=F_SMALL, wraplength=320, justify="left")
        self.dev_hint.place(x=36, y=336, width=320)

        # Підключення
        self.photo("seg", self.segmented_pil("usb"))
        self.seg = tk.Label(self.root, image=self.imgs["seg"], bd=0, cursor="hand2")
        self.seg.place(x=36, y=444)
        self.seg.bind("<Button-1>", self.toggle_mode)
        ToolTip(self.seg, "Перемкнути підключення: USB-кабель / Wi-Fi")
        self.ip_entry = tk.Entry(self.root, textvariable=self.ip_var, bg="#fafbfc", fg=TEXT_HEX,
                                 insertbackground=hx(INK), bd=1, relief="solid", font=F_SMALL,
                                 disabledbackground="#fafbfc", disabledforeground=MUTED_HEX)
        self.ip_entry.place(x=110, y=488, width=250, height=26)
        self.ip_entry.configure(state="disabled")
        ToolTip(self.ip_entry, "IP-адреса телефону з портом, напр. 192.168.1.100:5555")
        self.text_button("connect", "CONNECT", 158, 32, self.wifi_connect, "plug",
                         tip="Підключити телефон по Wi-Fi").place(x=36, y=526)
        self.text_button("disconnect", "DISCONNECT", 158, 32, self.wifi_disconnect, "quit",
                         tip="Відключити Wi-Fi з'єднання").place(x=202, y=526)

        # Сервіс
        self.text_button("upd2", "UPDATE", 104, 30, self.check_updates, "update",
                         tip="Перевірити та встановити оновлення").place(x=36, y=656)
        self.text_button("adb", "ADB", 104, 30, self.check_binaries_verbose, "check",
                         tip="Перевірити ADB і scrcpy").place(x=148, y=656)
        self.text_button("tray2", "TO TRAY", 104, 30, self.hide_to_tray, "tray",
                         tip="Сховати вікно в трей").place(x=260, y=656)

        # Старт
        self.photo("start_n", self.start_pil(False))
        self.photo("start_r", self.start_pil(True))
        self.start_lbl = tk.Label(self.root, image=self.imgs["start_n"], bd=0, cursor="hand2")
        self.start_lbl.place(x=396, y=150)
        self.start_lbl.bind("<Button-1>", lambda e: self.toggle_mirror())
        ToolTip(self.start_lbl, "Почати показ екрана / зупинити показ")

        # Плитки
        self.res_lbl = self.stat_label("1080p", 412)
        self.fps_lbl = self.stat_label("60", 640)
        self.quality_lbl = self.stat_label("HIGH", 868)
        self.res_combo = ttk.Combobox(self.root, textvariable=self.res_var, state="readonly",
                                      values=["NATIVE", "720p", "1080p", "1440p"])
        self.res_combo.place(x=424, y=364, width=192)
        ToolTip(self.res_combo, "Роздільна здатність показу")
        self.fps_combo = ttk.Combobox(self.root, textvariable=self.fps_var, state="readonly",
                                      values=["30", "60", "90", "120"])
        self.fps_combo.place(x=652, y=364, width=192)
        ToolTip(self.fps_combo, "Частота кадрів (FPS)")
        self.q_combo = ttk.Combobox(self.root, textvariable=self.quality_var, state="readonly",
                                    values=["LOW", "MEDIUM", "HIGH", "MAX"])
        self.q_combo.place(x=880, y=364, width=192)
        ToolTip(self.q_combo, "Якість зображення (битрейт)")
        for var in (self.res_var, self.fps_var, self.quality_var):
            var.trace_add("write", lambda *a: self.update_stats())

        # Тумблери
        self.toggles = {}
        tips = {
            "ctrl": "Керувати телефоном з ПК (миша/клавіатура)",
            "sound": "Передавати звук телефону на ПК",
            "top": "Тримати вікно показу поверх інших",
            "touch": "Показувати фізичні дотики на екрані",
        }
        for key, var, x in [("ctrl", self.ctrl_var, 412), ("sound", self.sound_var, 592),
                            ("top", self.top_var, 772), ("touch", self.touch_var, 952)]:
            self.photo("tog_" + key, self.toggle_pil(var.get()))
            lbl = tk.Label(self.root, image=self.imgs["tog_" + key], bd=0, cursor="hand2")
            lbl.place(x=x, y=494)
            lbl.bind("<Button-1>", lambda e, v=var, k=key: self.flip_toggle(v, k))
            ToolTip(lbl, tips[key])
            self.toggles[key] = lbl

        # Лог
        self.log = scrolledtext.ScrolledText(self.root, height=5, wrap="word", bg="#fafbfc",
                                             fg=TEXT_HEX, font=("Consolas", 9), insertbackground=hx(INK),
                                             relief="flat", borderwidth=1, padx=8, pady=6)
        self.log.configure(state="disabled")
        self.log.place(x=412, y=610, width=672, height=100)
        self.text_button("clear", "CLEAR", 78, 24, self.clear_log, "clear", fs=9,
                         tip="Очистити журнал").place(x=1006, y=580)

        # Статус
        self.status = tk.Label(self.root, text="READY", fg=hx(ACCENT), bg=hx(BG),
                               font=F_SMALL, anchor="w")
        self.status.place(x=28, y=714, width=560)
        self.bin_status = tk.Label(self.root, text="", fg=MUTED_HEX, bg=hx(BG),
                                   font=F_SMALL, anchor="e")
        self.bin_status.place(x=760, y=714, width=332)
        self.update_stats()

    def stat_label(self, text, x):
        lbl = tk.Label(self.root, text=text, fg=TEXT_HEX, bg="#f9fafc",
                       font=("Segoe UI Semibold", 18))
        lbl.place(x=x + 14, y=338, width=188)
        return lbl

    def update_stats(self):
        self.res_lbl.configure(text=self.res_var.get())
        self.fps_lbl.configure(text=self.fps_var.get())
        self.quality_lbl.configure(text=self.quality_var.get())

    def flip_toggle(self, var, key):
        var.set(not var.get())
        self.photo("tog_" + key, self.toggle_pil(var.get()))
        self.toggles[key].configure(image=self.imgs["tog_" + key])

    def toggle_mode(self, _event=None):
        self.mode.set("wifi" if self.mode.get() == "usb" else "usb")
        self.imgs["seg"] = ImageTk.PhotoImage(self.segmented_pil(self.mode.get()).convert("RGBA"))
        self.seg.configure(image=self.imgs["seg"])
        self.ip_entry.configure(state="normal" if self.mode.get() == "wifi" else "disabled")

    # ---------- Трей ----------
    def setup_tray(self):
        try:
            image = Image.open(ICO).convert("RGBA")
        except Exception:  # noqa: BLE001
            image = Image.new("RGBA", (64, 64), ACCENT + (255,))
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
        self.set_status("HIDDEN TO TRAY", ACCENT)

    def quit_app(self):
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
        self.log.configure(state="normal")
        self.log.insert("end", text.rstrip() + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def clear_log(self):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

    def set_status(self, text, color=ACCENT):
        self.status.configure(text=text, fg=hx(color))

    def check_binaries(self):
        ok = os.path.isfile(SCRCPY) and os.path.isfile(ADB)
        self.bin_status.configure(text=f"scrcpy {SCRCPY_VERSION} • adb OK" if ok else "MISSING BINARIES",
                                  fg=MUTED_HEX if ok else hx(DANGER))
        return ok

    def check_binaries_verbose(self):
        self.clear_log()
        self.log_line("Checking components...")
        for name, path, args in (("adb", ADB, ["version"]), ("scrcpy", SCRCPY, ["--version"])):
            if not os.path.isfile(path):
                self.log_line(f"  [X] {name}: not found — {path}")
            else:
                code, out = run_cmd([path] + args, timeout=10)
                self.log_line(f"  [{'OK' if code == 0 else 'X'}] {name}: {out.splitlines()[0] if out else 'no output'}")
        self.log_line("")

    # ---------- Пристрої ----------
    def refresh_devices(self):
        if not self.check_binaries():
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
            self.dev_hint.configure(text="Телефон не знайдено. Увімкни USB debugging і натисни ⟳")
            self.set_status("NO DEVICES", DANGER)
        else:
            self.dev_hint.configure(text=f"Знайдено пристроїв: {count}. Обери потрібний у списку.")
            self.set_status(f"DEVICES READY: {count}", ACCENT)

    def on_select_device(self, _event=None):
        sel = self.selected_serial()
        if sel:
            self.set_status("SELECTED: " + sel, ACCENT)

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
            messagebox.showerror(APP_NAME, "Введи адресу телефону, напр. 192.168.1.100:5555")
            return
        serial = self.selected_serial()
        if serial and "." not in serial and ":" not in serial:
            self.log_line(f"[adb] Switching {serial} to TCP/IP...")
            code, out = run_cmd([ADB, "-s", serial, "tcpip", "5555"], timeout=20)
            self.log_line(out or ("done" if code == 0 else "error"))
        self.log_line(f"[adb] Connecting to {address} ...")
        code, out = run_cmd([ADB, "connect", address], timeout=20)
        self.log_line(out or ("done" if code == 0 else "error"))
        self.refresh_devices()
        if code == 0 and ("connected" in out.lower() or "already" in out.lower()):
            self.set_status("WIFI CONNECTED", GREEN)

    def wifi_disconnect(self):
        if not self.check_binaries():
            return
        code, out = run_cmd([ADB, "disconnect"], timeout=15)
        self.log_line("[adb] " + (out or "disconnected"))
        self.refresh_devices()
        self.set_status("WIFI DISCONNECTED", ACCENT)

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
            messagebox.showerror(APP_NAME, "Не знайдено scrcpy/adb. Перевір папку vendor.")
            return
        if self.mirror_running():
            return
        serial = self.selected_serial()
        if self.mode.get() == "wifi" and not serial:
            serial = self.ip_var.get().strip()
        if not serial:
            messagebox.showwarning(APP_NAME, "Обери пристрій у списку або підключи телефон по USB.")
            return
        self.inject_reported = False
        cmd = self.build_command(serial)
        self.clear_log()
        self.log_line("▶ START: " + " ".join(cmd[1:]))
        try:
            self.proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace", bufsize=1,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except Exception as e:  # noqa: BLE001
            messagebox.showerror(APP_NAME, "Не вдалося запустити scrcpy:\n" + str(e))
            self.proc = None
            return
        self.reader = threading.Thread(target=self.read_output, args=(self.proc,), daemon=True)
        self.reader.start()
        self.start_lbl.configure(image=self.imgs["start_r"])
        self.set_status("MIRRORING ACTIVE", GREEN)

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
                        self.start_lbl.configure(image=self.imgs["start_n"])
                        self.set_status("MIRROR STOPPED", ACCENT)
                        self.log_line("■ Session finished.")
                elif msg == "__INJECT_ERROR__":
                    self.show_inject_help()
                elif isinstance(msg, tuple) and msg[0] == "update_ready":
                    self.update_ready(msg[1])
                elif isinstance(msg, tuple) and msg[0] == "update_error":
                    self.update_busy = False
                    messagebox.showerror(APP_NAME, "Не вдалося скачати оновлення:\n" + msg[1])
                else:
                    self.log_line(msg)
        except queue.Empty:
            pass
        self.after_id = self.root.after(120, self.pump_log)

    def show_inject_help(self):
        self.log_line("[!] INJECT_EVENTS: пристрій забороняє ввод з ПК.")
        ans = messagebox.askyesno(
            APP_NAME,
            "Телефон не дає програмі керувати ним (помилка INJECT_EVENTS).\n\n"
            "На Xiaomi/Redmi увімкни:\n"
            "  Параметри розробника → USB debugging (Security Settings),\n"
            "потом перезавантаж телефон.\n\n"
            "Деякі ігри вилітають при такому вводі — тоді просто вимкни\n"
            "тумблер CONTROL — залишиться тільки показ.\n\n"
            "Вимкнути керування і перезапустити показ зараз?",
        )
        if ans:
            self.ctrl_var.set(False)
            self.flip_toggle(self.ctrl_var, "ctrl")
            self.stop_mirror()
            self.root.after(400, self.start_mirror)

    def stop_mirror(self):
        if self.proc is not None:
            self.log_line("Stopping session...")
            try:
                self.proc.terminate()
                self.proc.wait(timeout=5)
            except Exception:  # noqa: BLE001
                try:
                    self.proc.kill()
                except Exception:  # noqa: BLE001
                    pass
        self.proc = None
        self.start_lbl.configure(image=self.imgs["start_n"])
        self.set_status("READY", ACCENT)

    # ---------- Оновлення ----------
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
            messagebox.showinfo(APP_NAME, "Автооновлення не налаштоване: немає owner у update_config.json")
            return
        self.update_busy = True
        self.set_status("CHECKING GITHUB...", ACCENT)
        threading.Thread(target=self.fetch_release, args=(owner, repo), daemon=True).start()

    def fetch_release(self, owner, repo):
        url = f"https://api.github.com/repos/{owner}/{repo}/releases/latest"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": APP_NAME})
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.load(r)
            tag = data.get("tag_name", "")
            if ver_tuple(tag) <= ver_tuple(APP_VERSION):
                self.root.after(0, lambda: messagebox.showinfo(
                    APP_NAME, f"У тебе актуальна версія {APP_VERSION}."))
            else:
                def ask():
                    ans = messagebox.askyesno(
                        APP_NAME,
                        f"Доступна нова версія {tag}.\nПоточна: {APP_VERSION}.\n\nСкачати й встановити?",
                    )
                    if ans:
                        self.start_update_download(data)
                self.root.after(0, ask)
        except urllib.error.HTTPError as e:
            msg = "Реліз не знайдено." if e.code == 404 else f"GitHub error {e.code}"
            self.root.after(0, lambda: messagebox.showerror(APP_NAME, msg))
        except Exception as e:  # noqa: BLE001
            self.root.after(0, lambda: messagebox.showerror(APP_NAME, "Немає зв'язку з GitHub:\n" + str(e)))
        finally:
            self.root.after(0, lambda: setattr(self, "update_busy", False))

    def start_update_download(self, release):
        asset = next((a for a in release.get("assets", []) if a["name"].lower().endswith(".zip")), None)
        if asset is None:
            messagebox.showerror(APP_NAME, "У релізі немає ZIP-архіва.")
            return
        self.update_busy = True
        self.set_status("DOWNLOADING UPDATE...", ACCENT)
        self.log_line("⬇ Downloading " + asset["name"])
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
                raise RuntimeError("В архіві немає CastScreen.exe")
            self.log_queue.put(("update_ready", app_dir))
        except Exception as e:  # noqa: BLE001
            self.log_queue.put(("update_error", str(e)))

    def update_ready(self, app_dir):
        self.update_busy = False
        ans = messagebox.askyesno(APP_NAME, "Оновлення завантажено. Перезапустити зараз?")
        bat = os.path.join(tempfile.gettempdir(), "castscreen_update.bat")
        dst = ROOT
        internal = os.path.join(dst, "_internal")
        lines = [
            "@echo off", "chcp 65001 >nul", "ping -n 4 127.0.0.1 >nul",
            f'if exist "{internal}" rmdir /S /Q "{internal}"',
            f'xcopy /E /Y /I /Q "{app_dir}\\*" "{dst}\\" >nul',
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
            self.set_status("UPDATE DOWNLOADED — RESTART LATER", ACCENT)

    # ---------- Довідка ----------
    def show_help(self):
        win = tk.Toplevel(self.root)
        win.title("Інструкція")
        win.geometry("650x540")
        win.configure(bg=hx(BG))
        win.transient(self.root)
        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="CastScreen — коротка інструкція",
                  font=("Segoe UI Semibold", 15), foreground=TEXT_HEX).pack(anchor="w", pady=(0, 10))
        text = (
            "1. Увімкни «Режим розробника»: Налаштування → Про телефон → 7 разів «Номер збірки».\n"
            "2. Увімкни «USB debugging» у параметрах розробника.\n"
            "3. Підключи кабель, підтвердь «Дозволити USB debugging».\n"
            "4. Натисни кнопку ⟳ — пристрій з'явиться у списку.\n"
            "5. Вибери пристрій і натисни START MIRRORING.\n\n"
            "WI-FI: спершу підключи кабелем, обери пристрій, перемкни WI-FI,\n"
            "введи IP телефону і натисни CONNECT.\n\n"
            "КЕРУВАННЯ: ЛКМ — тап • тягнути — свайп • колесо — прокрутка.\n"
            "Тумблер CONTROL вимикає керування.\n\n"
            "ЯКЩО ГРА ВИЛІТАЄ / INJECT_EVENTS:\n"
            "На Xiaomi/Redmi увімкни «USB debugging (Security Settings)» і\n"
            "перезавантаж телефон. Або вимкни тумблер CONTROL.\n\n"
            "ТРЕЙ: кнопка ▣ або ✕ ховає програму в іконку біля годинника.\n"
            "Клік по іконці — повернути вікно, права кнопка — вийти.\n\n"
            "ОНОВЛЕННЯ: кнопка ⬆ / UPDATE перевіряє GitHub і ставить нову версію.\n\n"
            "Водяного знака немає — використовується вільний scrcpy."
        )
        box = scrolledtext.ScrolledText(frame, wrap="word", bg="#fafbfc", fg=TEXT_HEX,
                                        font=F_NORMAL, relief="flat", padx=12, pady=10)
        box.pack(fill="both", expand=True)
        box.insert("1.0", text)
        box.configure(state="disabled")
        ttk.Button(frame, text="Зрозуміло", command=win.destroy).pack(pady=(12, 0))


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
