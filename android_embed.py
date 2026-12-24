"""Locate the standalone scrcpy window for the privacy overlay."""
import ctypes
from ctypes import wintypes


class AndroidWindow:
    """Find one scrcpy window, matched by the exact process and CastScreen title."""

    def __init__(self):
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        u = self.user32
        hwnd = wintypes.HWND
        self.enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, hwnd, wintypes.LPARAM)
        u.EnumWindows.argtypes = [self.enum_proc, wintypes.LPARAM]
        u.EnumWindows.restype = wintypes.BOOL
        u.GetWindowThreadProcessId.argtypes = [hwnd, ctypes.POINTER(wintypes.DWORD)]
        u.GetWindowThreadProcessId.restype = wintypes.DWORD
        u.GetWindowTextLengthW.argtypes = [hwnd]
        u.GetWindowTextLengthW.restype = ctypes.c_int
        u.GetWindowTextW.argtypes = [hwnd, wintypes.LPWSTR, ctypes.c_int]
        u.GetWindowTextW.restype = ctypes.c_int
        u.IsWindowVisible.argtypes = [hwnd]
        u.IsWindowVisible.restype = wintypes.BOOL
        u.IsIconic.argtypes = [hwnd]
        u.IsIconic.restype = wintypes.BOOL
        u.GetWindowRect.argtypes = [hwnd, ctypes.POINTER(wintypes.RECT)]
        u.GetWindowRect.restype = wintypes.BOOL

    def window_pid(self, hwnd):
        pid = wintypes.DWORD()
        self.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return pid.value

    def locate(self, pid, title_prefix, visible=True):
        matches = []
        u = self.user32

        @self.enum_proc
        def visit(hwnd, _):
            if self.window_pid(hwnd) == pid and (not visible or (u.IsWindowVisible(hwnd) and not u.IsIconic(hwnd))):
                size = u.GetWindowTextLengthW(hwnd)
                if size:
                    title = ctypes.create_unicode_buffer(size + 1)
                    u.GetWindowTextW(hwnd, title, size + 1)
                    if title.value.startswith(title_prefix):
                        matches.append(hwnd)
            return True

        u.EnumWindows(visit, 0)
        return matches[0] if len(matches) == 1 else None
