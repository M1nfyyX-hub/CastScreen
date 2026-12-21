# -*- coding: utf-8 -*-
"""
CastScreen 1.1 — зеркало экрана Android на ПК.
Показ + управление, USB/Wi-Fi, без водяного знака.
Сворачивание в трей, подсказка при INJECT_EVENTS, обновление с GitHub.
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
from PIL import Image, ImageDraw

APP_NAME = "CastScreen"
APP_VERSION = "1.1"
SCRCPY_VERSION = "5.1"

# ---------- Цвета ----------
BG = "#0f141b"
CARD = "#171e27"
CARD_2 = "#1d2733"
LINE = "#2a3646"
TEXT = "#e8eef5"
MUTED = "#8fa0b3"
ACCENT = "#2dd4bf"
ACCENT_DARK = "#1f9d8c"
RED = "#f87171"
GREEN = "#34d399"

FONT = ("Segoe UI", 10)
FONT_SMALL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI Semibold", 11)
FONT_TITLE = ("Segoe UI Semibold", 18)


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

        root.title(f"{APP_NAME} — зеркало экрана Android")
        root.geometry("1040x700")
        root.minsize(940, 640)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

        self.build_style()
        self.build_ui()
        self.setup_tray()
        self.check_binaries()
        self.refresh_devices()
        self.pump_log()

    # ---------- Стиль ----------
    def build_style(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=TEXT, font=FONT, bordercolor=LINE)
        s.configure("TFrame", background=BG)
        s.configure("Card.TFrame", background=CARD)
        s.configure("TLabel", background=BG, foreground=TEXT)
        s.configure("Card.TLabel", background=CARD, foreground=TEXT)
        s.configure("Muted.TLabel", background=CARD, foreground=MUTED, font=FONT_SMALL)
        s.configure("Title.TLabel", background=BG, foreground=TEXT, font=FONT_TITLE)
        s.configure("Sub.TLabel", background=BG, foreground=MUTED, font=FONT_SMALL)
        s.configure("H.TLabel", background=CARD, foreground=ACCENT, font=FONT_BOLD)
        s.configure("Status.TLabel", background=BG, foreground=MUTED, font=FONT_SMALL)
        s.configure("Ok.TLabel", background=BG, foreground=GREEN, font=FONT_SMALL)
        s.configure("Bad.TLabel", background=BG, foreground=RED, font=FONT_SMALL)

        s.configure("TLabelframe", background=CARD, bordercolor=LINE, relief="flat")
        s.configure("TLabelframe.Label", background=CARD, foreground=ACCENT,
                    font=("Segoe UI Semibold", 10))
        s.configure("TButton", background=CARD_2, foreground=TEXT, borderwidth=0,
                    padding=(12, 7), font=FONT)
        s.map("TButton", background=[("active", "#2b3a4d"), ("disabled", "#161d26")],
              foreground=[("disabled", "#5d6b7a")])
        s.configure("Accent.TButton", background=ACCENT, foreground="#07231f",
                    borderwidth=0, padding=(14, 10), font=FONT_BOLD)
        s.map("Accent.TButton", background=[("active", ACCENT_DARK), ("disabled", "#1c3b38")])
        s.configure("Danger.TButton", background="#7f2d2d", foreground="#ffe8e8",
                    borderwidth=0, padding=(14, 10), font=FONT_BOLD)
        s.map("Danger.TButton", background=[("active", "#9b3838")])
        s.configure("TCheckbutton", background=CARD, foreground=TEXT, font=FONT)
        s.map("TCheckbutton", background=[("active", CARD)])
        s.configure("TRadiobutton", background=CARD, foreground=TEXT, font=FONT)
        s.map("TRadiobutton", background=[("active", CARD)])
        s.configure("TEntry", fieldbackground=CARD_2, foreground=TEXT,
                    insertcolor=TEXT, bordercolor=LINE, padding=6)
        s.configure("TCombobox", fieldbackground=CARD_2, foreground=TEXT,
                    background=CARD_2, bordercolor=LINE, padding=5)
        s.configure("Treeview", background=CARD_2, fieldbackground=CARD_2,
                    foreground=TEXT, bordercolor=LINE, rowheight=30, font=FONT_SMALL)
        s.configure("Treeview.Heading", background=CARD, foreground=MUTED,
                    font=FONT_SMALL, borderwidth=0)
        s.map("Treeview", background=[("selected", "#254a48")],
              foreground=[("selected", TEXT)])

        self.root.option_add("*TCombobox*Listbox.background", CARD_2)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#07231f")

    # ---------- Интерфейс ----------
    def build_ui(self):
        main = ttk.Frame(self.root, padding=18)
        main.pack(fill="both", expand=True)

        head = ttk.Frame(main)
        head.pack(fill="x", pady=(0, 14))
        ttk.Label(head, text="Зеркало экрана Android", style="Title.TLabel").pack(side="left")
        ttk.Label(head, text=f"  •  {APP_NAME} v{APP_VERSION}  •  scrcpy {SCRCPY_VERSION}  •  без водяного знака",
                  style="Sub.TLabel").pack(side="left", pady=(6, 0))
        ttk.Label(head, text="USB / Wi‑Fi", style="H.TLabel").pack(side="right", pady=(6, 0))

        body = ttk.Frame(main)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=0, minsize=350)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        left = ttk.Frame(body, style="Card.TFrame", padding=14)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        right = ttk.Frame(body, style="Card.TFrame", padding=14)
        right.grid(row=0, column=1, sticky="nsew")
        left.columnconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)
        right.rowconfigure(3, weight=1)

        # 1. Устройства
        dev_box = ttk.LabelFrame(left, text="1. Устройство", padding=10)
        dev_box.pack(fill="both", expand=True, pady=(0, 10))
        btn_row = ttk.Frame(dev_box)
        btn_row.pack(fill="x", pady=(0, 8))
        ttk.Button(btn_row, text="⟳  Обновить", command=self.refresh_devices).pack(side="left", fill="x", expand=True)
        ttk.Button(btn_row, text="?  Инструкция", command=self.show_help).pack(side="left", fill="x", expand=True, padx=(6, 0))
        self.tree = ttk.Treeview(dev_box, columns=("dev", "state"), show="headings", height=7)
        self.tree.heading("dev", text="Устройство")
        self.tree.heading("state", text="Состояние")
        self.tree.column("dev", width=210, anchor="w")
        self.tree.column("state", width=100, anchor="center")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_select_device)
        self.dev_hint = ttk.Label(dev_box, text="Подключите телефон по USB и нажмите «Обновить»",
                                  style="Muted.TLabel", wraplength=320)
        self.dev_hint.pack(fill="x", pady=(8, 0))

        # 2. Подключение
        net_box = ttk.LabelFrame(left, text="2. Подключение", padding=10)
        net_box.pack(fill="x", pady=(0, 10))
        net_box.columnconfigure(1, weight=1)
        self.mode = tk.StringVar(value="usb")
        ttk.Radiobutton(net_box, text="USB-кабель", variable=self.mode, value="usb",
                        command=self.on_mode_change).grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Radiobutton(net_box, text="Wi‑Fi (беспроводно)", variable=self.mode, value="wifi",
                        command=self.on_mode_change).grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 8))
        ttk.Label(net_box, text="Адрес телефона:", style="Muted.TLabel").grid(row=2, column=0, sticky="w")
        self.ip_var = tk.StringVar(value="192.168.1.100:5555")
        self.ip_entry = ttk.Entry(net_box, textvariable=self.ip_var)
        self.ip_entry.grid(row=2, column=1, sticky="ew", padx=(6, 0))
        net_btns = ttk.Frame(net_box)
        net_btns.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        ttk.Button(net_btns, text="Подключить Wi‑Fi", command=self.wifi_connect).pack(side="left", fill="x", expand=True)
        ttk.Button(net_btns, text="Отключить", command=self.wifi_disconnect).pack(side="left", fill="x", expand=True, padx=(6, 0))

        # 3. Сервис
        tools_box = ttk.LabelFrame(left, text="3. Сервис", padding=10)
        tools_box.pack(fill="x")
        ttk.Button(tools_box, text="⬆  Проверить обновления", command=self.check_updates).pack(fill="x", pady=(0, 6))
        ttk.Button(tools_box, text="Проверить ADB и scrcpy", command=self.check_binaries_verbose).pack(fill="x", pady=(0, 6))
        ttk.Button(tools_box, text="Скрыть в трей", command=self.hide_to_tray).pack(fill="x")

        # Настройки
        settings = ttk.LabelFrame(right, text="Настройки показа", padding=12)
        settings.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        settings.columnconfigure(1, weight=1)
        settings.columnconfigure(3, weight=1)
        ttk.Label(settings, text="Разрешение:").grid(row=0, column=0, sticky="w", pady=4)
        self.res_var = tk.StringVar(value="Как на телефоне")
        ttk.Combobox(settings, textvariable=self.res_var, state="readonly", width=18,
                     values=["Как на телефоне", "720p", "1080p", "1440p"]).grid(row=0, column=1, sticky="w", padx=(8, 0), pady=4)
        ttk.Label(settings, text="Кадры/сек:").grid(row=0, column=2, sticky="w", padx=(16, 0), pady=4)
        self.fps_var = tk.StringVar(value="60")
        ttk.Combobox(settings, textvariable=self.fps_var, state="readonly", width=8,
                     values=["30", "60", "90", "120"]).grid(row=0, column=3, sticky="w", padx=(8, 0), pady=4)
        ttk.Label(settings, text="Качество:").grid(row=1, column=0, sticky="w", pady=4)
        self.quality_var = tk.StringVar(value="Высокое")
        ttk.Combobox(settings, textvariable=self.quality_var, state="readonly", width=18,
                     values=["Низкое", "Среднее", "Высокое", "Максимум"]).grid(row=1, column=1, sticky="w", padx=(8, 0), pady=4)
        opts = ttk.Frame(settings)
        opts.grid(row=2, column=0, columnspan=4, sticky="ew", pady=(8, 0))
        self.ctrl_var = tk.BooleanVar(value=True)
        self.sound_var = tk.BooleanVar(value=True)
        self.top_var = tk.BooleanVar(value=False)
        self.touch_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(opts, text="Управление с ПК", variable=self.ctrl_var).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(opts, text="Звук", variable=self.sound_var).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(opts, text="Поверх окон", variable=self.top_var).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(opts, text="Показывать касания", variable=self.touch_var).pack(side="left")
        ttk.Label(settings, text="Игра вылетает? Сними галочку «Управление с ПК» — останется только показ.",
                  style="Muted.TLabel").grid(row=3, column=0, columnspan=4, sticky="w", pady=(6, 0))

        action = ttk.Frame(right)
        action.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.start_btn = ttk.Button(action, text="▶  Начать показ", style="Accent.TButton",
                                    command=self.toggle_mirror)
        self.start_btn.pack(fill="x", ipady=6)
        self.hint = ttk.Label(right, text="Выбери устройство слева и нажми «Начать показ»", style="Muted.TLabel")
        self.hint.grid(row=2, column=0, sticky="w", pady=(0, 8))

        log_box = ttk.LabelFrame(right, text="Журнал", padding=8)
        log_box.grid(row=3, column=0, sticky="nsew")
        log_box.columnconfigure(0, weight=1)
        log_box.rowconfigure(0, weight=1)
        self.log = scrolledtext.ScrolledText(log_box, height=9, wrap="word", bg=CARD_2, fg=MUTED,
                                             font=("Consolas", 9), insertbackground=TEXT,
                                             relief="flat", borderwidth=0, padx=8, pady=6)
        self.log.configure(state="disabled")
        self.log.grid(row=0, column=0, sticky="nsew")
        ttk.Button(log_box, text="Очистить", command=self.clear_log).grid(row=1, column=0, sticky="e", pady=(6, 0))

        bar = ttk.Frame(main)
        bar.pack(fill="x", pady=(10, 0))
        self.status = ttk.Label(bar, text="Готово", style="Status.TLabel")
        self.status.pack(side="left")
        self.bin_status = ttk.Label(bar, text="", style="Status.TLabel")
        self.bin_status.pack(side="right")
        self.ip_entry.configure(state="disabled")

    # ---------- Трей ----------
    def setup_tray(self):
        try:
            image = Image.open(ICO).convert("RGBA")
        except Exception:  # noqa: BLE001
            image = Image.new("RGBA", (64, 64), (45, 212, 191, 255))
            d = ImageDraw.Draw(image)
            d.rectangle((12, 16, 52, 44), outline=(255, 255, 255, 255), width=3)
        menu = pystray.Menu(
            pystray.MenuItem("Показать окно", self.tray_show, default=True),
            pystray.MenuItem("Выйти полностью", self.tray_quit),
        )
        self.icon = pystray.Icon(APP_NAME, image, f"{APP_NAME} — зеркало экрана", menu)
        self.tray_thread = threading.Thread(target=self.icon.run, daemon=True)
        self.tray_thread.start()

    def tray_show(self, _icon=None, _item=None):
        self.root.after(0, self.show_window)

    def tray_quit(self, _icon=None, _item=None):
        self.root.after(0, self.quit_app)

    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def hide_to_tray(self):
        self.root.withdraw()
        self.set_status("Окно скрыто в трей — иконка в правом нижнем углу", ok=True)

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

    # ---------- Лог/статус ----------
    def log_line(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text.rstrip() + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def clear_log(self):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

    def set_status(self, text, ok=True):
        self.status.configure(text=text, style="Ok.TLabel" if ok else "Bad.TLabel")

    def check_binaries(self):
        ok = os.path.isfile(SCRCPY) and os.path.isfile(ADB)
        self.bin_status.configure(text=f"scrcpy {SCRCPY_VERSION} • adb ✓" if ok else "Отсутствуют бинарники!",
                                  style="Status.TLabel" if ok else "Bad.TLabel")
        return ok

    def check_binaries_verbose(self):
        self.clear_log()
        self.log_line("Проверка компонентов...")
        for name, path, args in (("adb", ADB, ["version"]), ("scrcpy", SCRCPY, ["--version"])):
            if not os.path.isfile(path):
                self.log_line(f"  [X] {name}: файл не найден — {path}")
            else:
                code, out = run_cmd([path] + args, timeout=10)
                self.log_line(f"  [{'OK' if code == 0 else 'X'}] {name}: {out.splitlines()[0] if out else 'без вывода'}")
        self.log_line("")

    # ---------- Устройства ----------
    def refresh_devices(self):
        if not self.check_binaries():
            return
        code, out = run_cmd([ADB, "devices", "-l"], timeout=15)
        self.devices = []
        if code != 0:
            self.log_line("[adb] " + out)
            self.set_status("Не удалось получить список устройств", ok=False)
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
            disp = {"device": "готово", "unauthorized": "разрешить отладку", "offline": "офлайн"}.get(state, state)
            self.tree.insert("", "end", values=(label, disp), tags=(serial,))
        count = sum(1 for _, s, _ in self.devices if s == "device")
        if count == 0:
            self.dev_hint.configure(text="Телефон не найден. Включи отладку по USB и нажми «Обновить».")
            self.set_status("Устройств не найдено", ok=False)
        else:
            self.dev_hint.configure(text=f"Найдено устройств: {count}. Выбери нужное в списке.")
            self.set_status(f"Устройств готово: {count}", ok=True)

    def on_select_device(self, _event=None):
        sel = self.selected_serial()
        if sel:
            self.hint.configure(text=f"Выбрано: {sel}. Можно начинать показ.")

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

    def on_mode_change(self):
        self.ip_entry.configure(state="normal" if self.mode.get() == "wifi" else "disabled")

    def wifi_connect(self):
        if not self.check_binaries():
            return
        address = self.ip_var.get().strip()
        if not address or ":" not in address:
            messagebox.showerror(APP_NAME, "Введи адрес телефона, например 192.168.1.100:5555")
            return
        serial = self.selected_serial()
        if serial and "." not in serial and ":" not in serial:
            self.log_line(f"[adb] Переключаю {serial} в TCP/IP...")
            code, out = run_cmd([ADB, "-s", serial, "tcpip", "5555"], timeout=20)
            self.log_line(out or ("готово" if code == 0 else "ошибка"))
        self.log_line(f"[adb] Подключаюсь к {address} ...")
        code, out = run_cmd([ADB, "connect", address], timeout=20)
        self.log_line(out or ("готово" if code == 0 else "ошибка"))
        self.refresh_devices()
        if code == 0 and ("connected" in out.lower() or "already" in out.lower()):
            self.set_status(f"Wi‑Fi подключён: {address}", ok=True)
        else:
            self.set_status("Не удалось подключиться по Wi‑Fi", ok=False)

    def wifi_disconnect(self):
        if not self.check_binaries():
            return
        code, out = run_cmd([ADB, "disconnect"], timeout=15)
        self.log_line("[adb] " + (out or "отключено"))
        self.refresh_devices()
        self.set_status("Wi‑Fi отключён", ok=True)

    # ---------- Показ ----------
    def mirror_running(self):
        return self.proc is not None and self.proc.poll() is None

    def toggle_mirror(self):
        self.stop_mirror() if self.mirror_running() else self.start_mirror()

    def build_command(self, serial):
        cmd = [SCRCPY, "-s", serial]
        res_map = {"Как на телефоне": "0", "720p": "720", "1080p": "1080", "1440p": "1440"}
        q_map = {"Низкое": "2M", "Среднее": "4M", "Высокое": "8M", "Максимум": "16M"}
        cmd += ["--max-size=" + res_map.get(self.res_var.get(), "0"),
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
            messagebox.showerror(APP_NAME, "Не найдены scrcpy/adb. Проверь папку vendor.")
            return
        if self.mirror_running():
            return
        serial = self.selected_serial()
        if self.mode.get() == "wifi" and not serial:
            serial = self.ip_var.get().strip()
        if not serial:
            messagebox.showwarning(APP_NAME, "Выбери устройство в списке или подключи телефон по USB.")
            return
        self.inject_reported = False
        cmd = self.build_command(serial)
        self.clear_log()
        self.log_line("▶ Запуск показа: " + " ".join(cmd[1:]))
        try:
            self.proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace", bufsize=1,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except Exception as e:  # noqa: BLE001
            messagebox.showerror(APP_NAME, "Не удалось запустить scrcpy:\n" + str(e))
            self.proc = None
            return
        self.reader = threading.Thread(target=self.read_output, args=(self.proc,), daemon=True)
        self.reader.start()
        self.start_btn.configure(text="■  Остановить показ", style="Danger.TButton")
        self.set_status("Идёт показ — окно телефона должно появиться на экране", ok=True)
        self.hint.configure(text="ЛКМ — тап, протяжка — свайп, колесо — прокрутка, Ctrl+H — «Домой».")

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
                        self.start_btn.configure(text="▶  Начать показ", style="Accent.TButton")
                        self.set_status("Показ остановлен", ok=True)
                        self.log_line("■ Показ завершён.")
                elif msg == "__INJECT_ERROR__":
                    self.show_inject_help()
                elif isinstance(msg, tuple) and msg[0] == "update_ready":
                    self.update_ready(msg[1])
                elif isinstance(msg, tuple) and msg[0] == "update_error":
                    self.update_busy = False
                    messagebox.showerror(APP_NAME, "Не удалось скачать обновление:\n" + msg[1])
                else:
                    self.log_line(msg)
        except queue.Empty:
            pass
        self.after_id = self.root.after(120, self.pump_log)

    def show_inject_help(self):
        self.log_line("[!] INJECT_EVENTS: устройство запрещает ввод с ПК.")
        ans = messagebox.askyesno(
            APP_NAME,
            "Телефон не даёт программы управлять им (ошибка INJECT_EVENTS).\n\n"
            "На Xiaomi/Redmi включи:\n"
            "  Параметры разработчика → Отладка по USB (настройки безопасности),\n"
            "потом перезагрузи телефон.\n\n"
            "Некоторые игры вылетают при таком вводе — тогда просто сними\n"
            "галочку «Управление с ПК» (останется только показ экрана).\n\n"
            "Отключить управление и перезапустить показ сейчас?",
        )
        if ans:
            self.ctrl_var.set(False)
            self.stop_mirror()
            self.root.after(400, self.start_mirror)

    def stop_mirror(self):
        if self.proc is not None:
            self.log_line("Остановка показа...")
            try:
                self.proc.terminate()
                self.proc.wait(timeout=5)
            except Exception:  # noqa: BLE001
                try:
                    self.proc.kill()
                except Exception:  # noqa: BLE001
                    pass
        self.proc = None
        self.start_btn.configure(text="▶  Начать показ", style="Accent.TButton")
        self.set_status("Готово", ok=True)

    # ---------- Обновления с GitHub ----------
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
            messagebox.showinfo(APP_NAME,
                                "Автообновление ещё не настроено: не указан владелец репозитория.\n"
                                "Открой update_config.json рядом с exe и заполни поле owner.")
            return
        self.update_busy = True
        self.set_status("Проверяю обновления на GitHub...", ok=True)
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
                    APP_NAME, f"У тебя актуальная версия {APP_VERSION}."))
            else:
                def ask_and_download():
                    ans = messagebox.askyesno(
                        APP_NAME,
                        f"Доступна новая версия {tag}.\nТекущая: {APP_VERSION}.\n\nСкачать и установить?",
                    )
                    if ans:
                        self.start_update_download(data)
                self.root.after(0, ask_and_download)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                msg = "Релиз не найден. Проверь owner/repo в update_config.json."
            else:
                msg = f"GitHub вернул ошибку {e.code}"
            self.root.after(0, lambda: messagebox.showerror(APP_NAME, msg))
        except Exception as e:  # noqa: BLE001
            self.root.after(0, lambda: messagebox.showerror(APP_NAME, "Нет связи с GitHub:\n" + str(e)))
        finally:
            self.root.after(0, lambda: setattr(self, "update_busy", False))

    def start_update_download(self, release):
        assets = release.get("assets", [])
        asset = next((a for a in assets if a["name"].lower().endswith(".zip")), None)
        if asset is None:
            messagebox.showerror(APP_NAME, "В релизе нет ZIP-архива с программой.")
            return
        self.update_busy = True
        self.set_status("Скачиваю обновление...", ok=True)
        self.log_line(f"⬇ Обновление: {asset['name']}")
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
                raise RuntimeError("В архиве нет CastScreen.exe")
            self.log_queue.put(("update_ready", app_dir))
        except Exception as e:  # noqa: BLE001
            self.log_queue.put(("update_error", str(e)))

    def update_ready(self, app_dir):
        self.update_busy = False
        ans = messagebox.askyesno(APP_NAME, "Обновление скачано. Перезапустить программу сейчас?")
        bat = os.path.join(tempfile.gettempdir(), "castscreen_update.bat")
        dst = ROOT
        lines = [
            "@echo off",
            "chcp 65001 >nul",
            "ping -n 4 127.0.0.1 >nul",
            f'if exist "{os.path.join(dst, "_internal")}" rmdir /S /Q "{os.path.join(dst, "_internal")}"',
            f'xcopy /E /Y /I /Q "{app_dir}\\*" "{dst}\\" >nul',
            f'start "" "{os.path.join(dst, "CastScreen.exe")}"',
            f'rmdir /S /Q "{app_dir}"',
            'del "%~f0"',
        ]
        with open(bat, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        if ans:
            subprocess.Popen(["cmd", "/c", bat],
                             creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NO_WINDOW)
            if self.icon is not None:
                try:
                    self.icon.stop()
                except Exception:  # noqa: BLE001
                    pass
            self.root.destroy()
        else:
            self.set_status("Обновление скачано в temp — перезапусти программу, когда будешь готов", ok=True)

    # ---------- Инструкция ----------
    def show_help(self):
        win = tk.Toplevel(self.root)
        win.title("Как пользоваться")
        win.geometry("640x560")
        win.configure(bg=BG)
        win.transient(self.root)
        frame = ttk.Frame(win, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Подготовка и подсказки", style="Title.TLabel").pack(anchor="w", pady=(0, 12))
        text = (
            "1. Включи «Режим разработчика»\n"
            "   Настройки → О телефоне → 7 раз нажми «Номер сборки».\n\n"
            "2. Включи «Отладку по USB»\n"
            "   Настройки → Система → Для разработчиков → Отладка по USB.\n\n"
            "3. Подключи телефон кабелем, подтверди «Разрешить отладку по USB?».\n"
            "4. Нажми «Обновить», выбери устройство, нажми «Начать показ».\n\n"
            "Wi‑Fi: сначала подключи кабель, выбери устройство, введи IP телефона\n"
            "(Настройки → О телефоне → IP-адрес) и нажми «Подключить Wi‑Fi».\n\n"
            "УПРАВЛЕНИЕ:\n"
            "   ЛКМ — тап • зажать и тянуть — свайп • колесо — прокрутка\n"
            "   Ctrl+H — «Домой» • Ctrl+J — список задач • клавиатура — ввод текста.\n\n"
            "ЕСЛИ ИГРА ВЫЛЕТАЕТ ИЛИ ОШИБКА INJECT_EVENTS:\n"
            "   Это значит, что телефон/игра запрещают ввод с ПК.\n"
            "   Вариант 1: на Xiaomi/Redmi включи «Отладка по USB (настройки\n"
            "   безопасности)» в параметрах разработчика и перезагрузи телефон.\n"
            "   Вариант 2: сними галочку «Управление с ПК» — будет только показ.\n\n"
            "ТРЕЙ:\n"
            "   Крестик на окне сворачивает программу в иконку у часов.\n"
            "   Щёлкни по иконке, чтобы вернуть окно, правый клик → «Выйти полностью».\n\n"
            "ОБНОВЛЕНИЯ:\n"
            "   Кнопка «Проверить обновления» скачивает новую версию с GitHub.\n\n"
            "Водяного знака нет: используется свободная утилита scrcpy."
        )
        box = scrolledtext.ScrolledText(frame, wrap="word", bg=CARD_2, fg=TEXT,
                                        font=FONT, relief="flat", padx=12, pady=10)
        box.pack(fill="both", expand=True)
        box.insert("1.0", text)
        box.configure(state="disabled")
        ttk.Button(frame, text="Понятно", command=win.destroy).pack(pady=(12, 0))


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
