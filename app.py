# -*- coding: utf-8 -*-
"""
CastScreen 1.2 — тёмный дашборд: зеркало Android + управление.
Без водяного знака. Трей, подсказка INJECT_EVENTS, обновления с GitHub.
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
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageTk

APP_NAME = "CastScreen"
APP_VERSION = "1.2"
SCRCPY_VERSION = "5.1"

W, H = 1120, 740

# Палитра
BG_TOP = (10, 13, 20)
BG_BOT = (18, 23, 34)
CARD = "#161c28"
CARD_SOLID = (22, 28, 40)
BORDER = (42, 52, 70)
INNER = "#0b1018"
TILE = "#1b2331"

TEXT = "#eef3f8"
MUTED = "#8b9bb0"
ORANGE = (255, 122, 69)
PINK = (255, 77, 141)
TEAL = (46, 230, 168)
PURPLE = (160, 107, 255)
BLUE = (74, 168, 255)
RED = (255, 95, 109)
YELLOW = (255, 209, 102)


def hx(c):
    return "#%02x%02x%02x" % c


FONT = ("Segoe UI", 10)
FONT_SMALL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI Semibold", 11)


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


def pil_font(size, bold=False):
    path = r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf"
    try:
        return ImageFont.truetype(path, size)
    except Exception:  # noqa: BLE001
        return ImageFont.load_default()


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def round_rect(draw, box, radius, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def grad_rounded(w, h, c1, c2, radius=12):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for x in range(w):
        t = x / max(w - 1, 1)
        d.line([(x, 0), (x, h)], fill=lerp(c1, c2, t) + (255,))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
    img.putalpha(mask)
    return img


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


class App:
    def __init__(self, root):
        self.root = root
        self.proc = None
        self.reader = None
        self.log_queue = queue.Queue()
        self.devices = []
        self.after_id = None
        self.icon = None
        self.tray_thread = None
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
        root.configure(bg="#0e131c")
        root.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

        self.build_background()
        self.build_ui()
        self.setup_tray()
        self.check_binaries()
        self.refresh_devices()
        self.pump_log()

    # ---------- Фон ----------
    def build_background(self):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        d = ImageDraw.Draw(img)
        for y in range(H):
            t = y / max(H - 1, 1)
            d.line([(0, y), (W, y)], fill=lerp(BG_TOP, BG_BOT, t) + (255,))

        # М'які неонові плями
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.ellipse((-120, -140, 360, 260), fill=ORANGE + (46,))
        gd.ellipse((820, 420, 1250, 860), fill=TEAL + (34,))
        gd.ellipse((360, -180, 820, 180), fill=PURPLE + (26,))
        glow = glow.filter(ImageFilter.GaussianBlur(78))
        img = Image.alpha_composite(img, glow)
        d = ImageDraw.Draw(img)

        # Картки
        cards = [
            (20, 150, 380, 386, ORANGE),
            (20, 402, 380, 596, BLUE),
            (20, 612, 380, 724, PURPLE),
            (396, 150, 1100, 246, ORANGE),
            (396, 262, 1100, 412, TEAL),
            (396, 428, 1100, 548, PURPLE),
            (396, 564, 1100, 724, BLUE),
        ]
        for card in cards:
            box, accent = card[:4], card[4]
            round_rect(d, box, 16, fill=CARD_SOLID + (236,), outline=BORDER + (255,), width=1)
            d.rounded_rectangle((box[0] + 14, box[1] + 10, box[0] + 46, box[1] + 13),
                                radius=1, fill=accent + (255,))

        # Внутрішні панелі
        round_rect(d, (36, 190, 364, 330), 10, fill=(11, 16, 24) + (255,), outline=(34, 43, 58) + (255,))
        for x in (412, 640, 868):
            round_rect(d, (x, 306, x + 216, 396), 12, fill=(27, 35, 49) + (255,), outline=(40, 51, 68) + (255,))
            d.rounded_rectangle((x + 12, 306, x + 204, 309), radius=1, fill=TEAL + (255,))
        d.rounded_rectangle((640 + 12, 306, 640 + 204, 309), radius=1, fill=PURPLE + (255,))
        d.rounded_rectangle((868 + 12, 306, 868 + 204, 309), radius=1, fill=ORANGE + (255,))
        round_rect(d, (412, 610, 1084, 710), 10, fill=(11, 16, 24) + (255,), outline=(34, 43, 58) + (255,))

        # Заголовок
        f_title = pil_font(27, True)
        d.text((28, 18), "CAST", font=f_title, fill=TEXT)
        tw = d.textlength("CAST", font=f_title)
        d.text((28 + tw, 18), "SCREEN", font=f_title, fill=TEAL)
        d.text((30, 57), "ANDROID MIRROR  /  CONTROL  /  NO WATERMARK",
               font=pil_font(11), fill=MUTED)
        d.line((28, 134, 1092, 134), fill=(38, 48, 64) + (255,), width=1)

        #>Chips
        self.draw_chip(d, 830, 30, f"v{APP_VERSION}", TEAL)
        self.draw_chip(d, 896, 30, "SCRCPY 5.1", PURPLE)
        self.draw_chip(d, 998, 30, "NO WATERMARK", ORANGE)

        # Заголовки карток
        hf = pil_font(12, True)
        for text, x, y, color in [
            ("DEVICES", 36, 162, ORANGE),
            ("CONNECTION", 36, 414, BLUE),
            ("SERVICE", 36, 624, PURPLE),
            ("OUTPUT QUALITY", 412, 276, TEAL),
            ("CONTROL & AUDIO", 412, 442, PURPLE),
            ("ACTIVITY LOG", 412, 578, BLUE),
        ]:
            d.text((x, y), text, font=hf, fill=color)

        # Статичні підписи
        sf = pil_font(10)
        d.text((36, 492), "ADDRESS", font=sf, fill=MUTED)
        for x, label in [(412, "RESOLUTION"), (640, "FRAME RATE"), (868, "BITRATE")]:
            d.text((x + 14, 316), label, font=sf, fill=MUTED)
        for x, label in [(412, "CONTROL"), (592, "SOUND"), (772, "ON TOP"), (952, "TOUCHES")]:
            d.text((x, 474), label, font=pil_font(10, True), fill=TEXT)

        # Декоративні крапки в шапці
        for i, c in enumerate([ORANGE, YELLOW, TEAL, PURPLE, RED]):
            d.ellipse((312 + i * 16, 40, 320 + i * 16, 48), fill=c + (220,))

        self.bg_photo = ImageTk.PhotoImage(img.convert("RGB"))
        tk.Label(self.root, image=self.bg_photo, bd=0).place(x=0, y=0)

    def draw_chip(self, draw, x, y, text, color):
        f = pil_font(10, True)
        w = int(draw.textlength(text, font=f)) + 20
        round_rect(draw, (x, y, x + w, y + 24), 12, fill=(30, 38, 52) + (255,),
                   outline=color + (255,), width=1)
        draw.text((x + 10, y + 6), text, font=f, fill=color + (255,))

    # ---------- Генерація кнопок ----------
    def photo(self, key, pil_img):
        self.imgs[key] = ImageTk.PhotoImage(pil_img)
        return self.imgs[key]

    def icon_button(self, key, glyph, color, cmd=None):
        base = grad_rounded(46, 46, color, tuple(int(c * 0.62) for c in color), 23)
        d = ImageDraw.Draw(base)
        d.text((23, 22), glyph, font=pil_font(19, True), fill=(255, 255, 255), anchor="mm")
        self.photo(key + "_n", base)
        light = grad_rounded(46, 46, tuple(min(255, int(c * 1.18)) for c in color), color, 23)
        d2 = ImageDraw.Draw(light)
        d2.text((23, 22), glyph, font=pil_font(19, True), fill=(255, 255, 255), anchor="mm")
        self.photo(key + "_h", light)
        lbl = tk.Label(self.root, image=self.imgs[key + "_n"], bd=0, cursor="hand2")
        lbl.bind("<Enter>", lambda e: lbl.configure(image=self.imgs[key + "_h"]))
        lbl.bind("<Leave>", lambda e: lbl.configure(image=self.imgs[key + "_n"]))
        if cmd:
            lbl.bind("<Button-1>", lambda e: cmd())
        return lbl

    def text_button(self, key, text, w, h, c1, c2, cmd, font_size=11):
        base = grad_rounded(w, h, c1, c2, 10)
        d = ImageDraw.Draw(base)
        d.text((w // 2, h // 2), text, font=pil_font(font_size, True), fill=(255, 255, 255), anchor="mm")
        self.photo(key + "_n", base)
        light = grad_rounded(w, h, tuple(min(255, int(c * 1.15)) for c in c1),
                             tuple(min(255, int(c * 1.15)) for c in c2), 10)
        ImageDraw.Draw(light).text((w // 2, h // 2), text, font=pil_font(font_size, True),
                                   fill=(255, 255, 255), anchor="mm")
        self.photo(key + "_h", light)
        lbl = tk.Label(self.root, image=self.imgs[key + "_n"], bd=0, cursor="hand2")
        lbl.bind("<Enter>", lambda e: lbl.configure(image=self.imgs[key + "_h"]))
        lbl.bind("<Leave>", lambda e: lbl.configure(image=self.imgs[key + "_n"]))
        lbl.bind("<Button-1>", lambda e: cmd())
        return lbl

    def toggle_image(self, key, on):
        w, h = 52, 28
        color = TEAL if on else (54, 66, 84)
        img = grad_rounded(w, h, color, tuple(int(c * 0.8) for c in color), 14)
        d = ImageDraw.Draw(img)
        cx = 38 if on else 14
        d.ellipse((cx - 10, 4, cx + 10, 24), fill=(255, 255, 255, 255))
        self.photo(key, img)
        return self.imgs[key]

    def segmented_image(self, key, active):
        if active == "usb":
            first, second = ORANGE, (40, 50, 66)
        else:
            first, second = (40, 50, 66), ORANGE
        img = Image.new("RGBA", (328, 34), (0, 0, 0, 0))
        for i, (label, color) in enumerate([("USB CABLE", first), ("WI-FI", second)]):
            x = i * 164
            piece = grad_rounded(160, 34, color, tuple(int(c * 0.7) for c in color), 9)
            img.alpha_composite(piece, (x, 0))
            ImageDraw.Draw(img).text((x + 80, 17), label, font=pil_font(10, True),
                                     fill=(255, 255, 255), anchor="mm")
        self.photo(key, img)
        return self.imgs[key]

    # ---------- Інтерфейс ----------
    def build_ui(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("Treeview", background=INNER, fieldbackground=INNER, foreground=TEXT,
                    rowheight=27, font=FONT_SMALL, borderwidth=0)
        s.configure("Treeview.Heading", background="#1b2331", foreground=MUTED,
                    font=FONT_SMALL, borderwidth=0)
        s.map("Treeview", background=[("selected", "#254a48")], foreground=[("selected", TEXT)])
        s.configure("TEntry", fieldbackground=INNER, foreground=TEXT,
                    insertcolor=TEXT, bordercolor="#2a3446")
        s.configure("TCombobox", fieldbackground="#1b2331", foreground=TEXT,
                    background="#1b2331", bordercolor="#2a3446", arrowcolor=TEXT)
        s.map("TCombobox",
              fieldbackground=[("readonly", "#1b2331"), ("focus", "#1b2331"), ("disabled", "#1b2331")],
              foreground=[("readonly", TEXT), ("focus", TEXT), ("disabled", MUTED)])
        s.map("TEntry", fieldbackground=[("focus", INNER), ("disabled", INNER)],
              foreground=[("focus", TEXT), ("disabled", MUTED)])
        self.root.option_add("*TCombobox*Listbox.background", "#1b2331")
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", hx(TEAL))
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#08170f")

        # Верхні іконки
        self.icon_button("refresh", "⟳", TEAL, self.refresh_devices).place(x=28, y=92)
        self.icon_button("help", "?", PURPLE, self.show_help).place(x=84, y=92)
        self.icon_button("update", "⬆", ORANGE, self.check_updates).place(x=140, y=92)
        self.icon_button("tray", "▣", BLUE, self.hide_to_tray).place(x=196, y=92)
        self.icon_button("quit", "✕", RED, self.quit_app).place(x=252, y=92)

        # Пристрої
        self.tree = ttk.Treeview(self.root, columns=("dev", "state"), show="headings", height=5)
        self.tree.heading("dev", text="DEVICE")
        self.tree.heading("state", text="STATE")
        self.tree.column("dev", width=210, anchor="w")
        self.tree.column("state", width=106, anchor="center")
        self.tree.place(x=36, y=190, width=328, height=140)
        self.tree.bind("<<TreeviewSelect>>", self.on_select_device)
        self.dev_hint = tk.Label(self.root, text="Підключи телефон по USB і натисни ⟳",
                                 fg=MUTED, bg=INNER, font=FONT_SMALL, wraplength=320, justify="left")
        self.dev_hint.place(x=36, y=336, width=320)

        # Підключення
        self.seg = tk.Label(self.root, image=self.segmented_image("seg", "usb"), bd=0, cursor="hand2")
        self.seg.place(x=36, y=444)
        self.seg.bind("<Button-1>", self.toggle_mode)
        self.ip_entry = tk.Entry(self.root, textvariable=self.ip_var, bg=INNER, fg=TEXT,
                                 insertbackground=TEXT, bd=0, relief="flat", font=FONT_SMALL,
                                 disabledbackground=INNER, disabledforeground=MUTED)
        self.ip_entry.place(x=110, y=488, width=250)
        self.ip_entry.configure(state="disabled")
        self.text_button("connect", "CONNECT", 158, 32, TEAL, (20, 140, 110), self.wifi_connect).place(x=36, y=526)
        self.text_button("disconnect", "DISCONNECT", 158, 32, (70, 82, 104), (50, 60, 78), self.wifi_disconnect).place(x=202, y=526)

        # Сервіс
        self.text_button("upd2", "UPDATE", 104, 30, ORANGE, (170, 60, 50), self.check_updates, 10).place(x=36, y=656)
        self.text_button("adb", "CHECK ADB", 104, 30, PURPLE, (95, 60, 160), self.check_binaries_verbose, 10).place(x=148, y=656)
        self.text_button("tray2", "TO TRAY", 104, 30, BLUE, (40, 90, 150), self.hide_to_tray, 10).place(x=260, y=656)

        # Головна кнопка
        self.start_img_key = "start_n"
        self.make_start_button(False)
        self.start_lbl = tk.Label(self.root, image=self.imgs["start_n"], bd=0, cursor="hand2")
        self.start_lbl.place(x=396, y=150)
        self.start_lbl.bind("<Button-1>", lambda e: self.toggle_mirror())

        # Плитки якості
        self.res_lbl = self.stat_label("res", "1080p", 412)
        self.fps_lbl = self.stat_label("fps", "60", 640)
        self.quality_lbl = self.stat_label("quality", "HIGH", 868)
        self.res_combo = ttk.Combobox(self.root, textvariable=self.res_var, state="readonly", width=18,
                                      values=["NATIVE", "720p", "1080p", "1440p"])
        self.res_combo.place(x=424, y=366, width=192)
        self.fps_combo = ttk.Combobox(self.root, textvariable=self.fps_var, state="readonly", width=12,
                                      values=["30", "60", "90", "120"])
        self.fps_combo.place(x=652, y=366, width=192)
        self.q_combo = ttk.Combobox(self.root, textvariable=self.quality_var, state="readonly", width=12,
                                    values=["LOW", "MEDIUM", "HIGH", "MAX"])
        self.q_combo.place(x=880, y=366, width=192)
        for var, lbl, mapping in [
            (self.res_var, self.res_lbl, None),
            (self.fps_var, self.fps_lbl, None),
            (self.quality_var, self.quality_lbl, None),
        ]:
            var.trace_add("write", lambda *a: self.update_stats())

        # Тогли
        self.toggles = {}
        for key, var, x in [
            ("ctrl", self.ctrl_var, 412),
            ("sound", self.sound_var, 592),
            ("top", self.top_var, 772),
            ("touch", self.touch_var, 952),
        ]:
            lbl = tk.Label(self.root, image=self.toggle_image("tog_" + key, var.get()), bd=0, cursor="hand2")
            lbl.place(x=x, y=498)
            lbl.bind("<Button-1>", lambda e, v=var, k=key: self.flip_toggle(v, k))
            self.toggles[key] = lbl

        # Лог
        self.log = scrolledtext.ScrolledText(self.root, height=5, wrap="word", bg=INNER, fg="#9fb0c4",
                                             font=("Consolas", 9), insertbackground=TEXT,
                                             relief="flat", borderwidth=0, padx=8, pady=6)
        self.log.configure(state="disabled")
        self.log.place(x=412, y=610, width=672, height=100)
        self.text_button("clear", "CLEAR", 70, 22, (70, 82, 104), (50, 60, 78), self.clear_log, 9).place(x=1014, y=580)

        # Статус
        self.status = tk.Label(self.root, text="READY", fg=hx(TEAL), bg="#141925", font=FONT_SMALL, anchor="w")
        self.status.place(x=28, y=714, width=560)
        self.bin_status = tk.Label(self.root, text="", fg=MUTED, bg="#141925", font=FONT_SMALL, anchor="e")
        self.bin_status.place(x=760, y=714, width=332)

        self.update_stats()

    def stat_label(self, key, text, x):
        lbl = tk.Label(self.root, text=text, fg=TEXT, bg=TILE, font=("Segoe UI Semibold", 17))
        lbl.place(x=x + 14, y=340, width=188)
        return lbl

    def make_start_button(self, running):
        if running:
            c1, c2, text, sub = RED, (180, 50, 70), "■  STOP MIRRORING", "CLICK TO END SESSION"
            key = "start_r"
        else:
            c1, c2, text, sub = ORANGE, PINK, "▶  START MIRRORING", "USB / WI-FI  •  CONTROL  •  NO WATERMARK"
            key = "start_n"
        img = grad_rounded(704, 96, c1, c2, 16)
        d = ImageDraw.Draw(img)
        d.text((352, 38), text, font=pil_font(24, True), fill=(255, 255, 255), anchor="mm")
        d.text((352, 70), sub, font=pil_font(10), fill=(255, 255, 255, 190), anchor="mm")
        self.photo(key, img)
        self.start_img_key = key

    def update_stats(self):
        self.res_lbl.configure(text=self.res_var.get())
        self.fps_lbl.configure(text=self.fps_var.get())
        self.quality_lbl.configure(text=self.quality_var.get())

    def flip_toggle(self, var, key):
        var.set(not var.get())
        self.toggles[key].configure(image=self.toggle_image("tog_" + key, var.get()))

    def toggle_mode(self, _event=None):
        self.mode.set("wifi" if self.mode.get() == "usb" else "usb")
        self.seg.configure(image=self.segmented_image("seg", self.mode.get()))
        self.ip_entry.configure(state="normal" if self.mode.get() == "wifi" else "disabled")

    # ---------- Трей ----------
    def setup_tray(self):
        try:
            image = Image.open(ICO).convert("RGBA")
        except Exception:  # noqa: BLE001
            image = Image.new("RGBA", (64, 64), TEAL + (255,))
        menu = pystray.Menu(
            pystray.MenuItem("Show window", self.tray_show, default=True),
            pystray.MenuItem("Quit completely", self.tray_quit),
        )
        self.icon = pystray.Icon(APP_NAME, image, f"{APP_NAME} — Android Mirror", menu)
        self.tray_thread = threading.Thread(target=self.icon.run, daemon=True)
        self.tray_thread.start()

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
        self.set_status("HIDDEN TO TRAY", TEAL)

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

    # ---------- Загальне ----------
    def log_line(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text.rstrip() + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def clear_log(self):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

    def set_status(self, text, color=TEAL):
        self.status.configure(text=text, fg=hx(color) if isinstance(color, tuple) else color)

    def check_binaries(self):
        ok = os.path.isfile(SCRCPY) and os.path.isfile(ADB)
        self.bin_status.configure(text=f"scrcpy {SCRCPY_VERSION} • adb OK" if ok else "MISSING BINARIES",
                                  fg=MUTED if ok else hx(RED))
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
            self.set_status("ADB ERROR", RED)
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
            self.set_status("NO DEVICES", RED)
        else:
            self.dev_hint.configure(text=f"Знайдено пристроїв: {count}. Обери потрібний у списку.")
            self.set_status(f"DEVICES READY: {count}", TEAL)

    def on_select_device(self, _event=None):
        sel = self.selected_serial()
        if sel:
            self.set_status("SELECTED: " + sel, TEAL)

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
            self.set_status("WIFI CONNECTED", TEAL)

    def wifi_disconnect(self):
        if not self.check_binaries():
            return
        code, out = run_cmd([ADB, "disconnect"], timeout=15)
        self.log_line("[adb] " + (out or "disconnected"))
        self.refresh_devices()
        self.set_status("WIFI DISCONNECTED", TEAL)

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
        self.set_status("MIRRORING ACTIVE", TEAL)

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
                        self.set_status("MIRROR STOPPED", TEAL)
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
            "Деякі ігри вилітають при такому вводі — тоді просто зніми\n"
            "галочку CONTROL — залишиться тільки показ екрана.\n\n"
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
        self.set_status("READY", TEAL)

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
        self.set_status("CHECKING GITHUB...", YELLOW)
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
        self.set_status("DOWNLOADING UPDATE...", YELLOW)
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
            self.set_status("UPDATE DOWNLOADED — RESTART LATER", YELLOW)

    # ---------- Довідка ----------
    def show_help(self):
        win = tk.Toplevel(self.root)
        win.title("Інструкція")
        win.geometry("650x540")
        win.configure(bg="#111722")
        win.transient(self.root)
        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="CastScreen — коротка інструкція",
                  font=("Segoe UI Semibold", 15), foreground=TEXT).pack(anchor="w", pady=(0, 10))
        text = (
            "1. Увімкни «Режим розробника»: Налаштування → Про телефон → 7 разів «Номер збірки».\n"
            "2. Увімкни «USB debugging» у параметрах розробника.\n"
            "3. Підключи кабель, підтвердь «Дозволити USB debugging».\n"
            "4. Натисни кнопку ⟳ — пристрій з'явиться у списку.\n"
            "5. Вибери пристрій і натисни START MIRRORING.\n\n"
            "WI-FI: спершу підключи кабелем, обери пристрій, введи IP телефону\n"
            "(Налаштування → Про телефон → IP-адреса) і натисни CONNECT.\n\n"
            "КЕРУВАННЯ: ЛКМ — тап • тягнути — свайп • колесо — прокрутка\n"
            "Клавіатура — введення тексту.\n\n"
            "ЯКЩО ГРА ВИЛІТАЄ / INJECT_EVENTS:\n"
            "На Xiaomi/Redmi увімкни «USB debugging (Security Settings)» і\n"
            "перезавантаж телефон. Або вимкни toggle CONTROL — буде лише показ.\n\n"
            "ТРЕЙ: кнопка ✕ або ▣ ховає програму в іконку біля годинника.\n"
            "Клік по іконці — повернути вікно, права кнопка — вийти.\n\n"
            "ОНОВЛЕННЯ: кнопка ⬆ / UPDATE перевіряє GitHub і ставить нову версію.\n\n"
            "Водяного знака немає — використовується вільний scrcpy."
        )
        box = scrolledtext.ScrolledText(frame, wrap="word", bg=INNER, fg=TEXT,
                                        font=FONT, relief="flat", padx=12, pady=10)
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
