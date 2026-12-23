"""Attach the scrcpy renderer to a native child window of the CastScreen UI."""
import ctypes
from ctypes import wintypes


class EmbeddedAndroidWindow:
    """Own one scrcpy window, matched by the exact process and CastScreen title."""

    def __init__(self, host):
        self.host = host
        self.hwnd = None
        self.pid = None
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
        u.IsWindow.argtypes = [hwnd]
        u.IsWindow.restype = wintypes.BOOL
        u.GetWindowLongW.argtypes = [hwnd, ctypes.c_int]
        u.GetWindowLongW.restype = ctypes.c_long
        u.SetWindowLongW.argtypes = [hwnd, ctypes.c_int, ctypes.c_long]
        u.SetWindowLongW.restype = ctypes.c_long
        u.SetParent.argtypes = [hwnd, hwnd]
        u.SetParent.restype = hwnd
        u.GetParent.argtypes = [hwnd]
        u.GetParent.restype = hwnd
        u.SetWindowPos.argtypes = [hwnd, hwnd, ctypes.c_int, ctypes.c_int,
                                   ctypes.c_int, ctypes.c_int, wintypes.UINT]
        u.SetWindowPos.restype = wintypes.BOOL
        u.ShowWindowAsync.argtypes = [hwnd, ctypes.c_int]
        u.ShowWindowAsync.restype = wintypes.BOOL
        u.GetWindowRect.argtypes = [hwnd, ctypes.POINTER(wintypes.RECT)]
        u.GetWindowRect.restype = wintypes.BOOL

    def window_pid(self, hwnd):
        pid = wintypes.DWORD()
        self.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return pid.value

    def locate(self, pid, title_prefix):
        matches = []
        u = self.user32

        @self.enum_proc
        def visit(hwnd, _):
            if self.window_pid(hwnd) == pid:
                size = u.GetWindowTextLengthW(hwnd)
                if size:
                    title = ctypes.create_unicode_buffer(size + 1)
                    u.GetWindowTextW(hwnd, title, size + 1)
                    if title.value.startswith(title_prefix):
                        matches.append(hwnd)
            return True

        u.EnumWindows(visit, 0)
        return matches[0] if len(matches) == 1 else None

    def valid(self):
        return bool(self.hwnd and self.user32.IsWindow(self.hwnd)
                    and self.window_pid(self.hwnd) == self.pid)

    def attach(self, hwnd, pid):
        if self.window_pid(hwnd) != pid:
            raise RuntimeError("Renderer window belongs to a different process")
        u = self.user32
        parent = self.host.winfo_id()
        u.ShowWindowAsync(hwnd, 0)
        # SetParent does not convert top-level window styles automatically.
        style = u.GetWindowLongW(hwnd, -16)
        child_style = (style & ~0x80000000 & ~0x00C00000 & ~0x00040000) | 0x40000000 | 0x04000000
        u.SetWindowLongW(hwnd, -16, ctypes.c_long(child_style).value)
        exstyle = u.GetWindowLongW(hwnd, -20)
        u.SetWindowLongW(hwnd, -20, exstyle & ~0x00040000)
        u.SetParent(hwnd, parent)
        if u.GetParent(hwnd) != parent:
            raise RuntimeError("Windows could not embed the scrcpy display")
        self.hwnd, self.pid = hwnd, pid
        self.resize()

    def resize(self):
        if self.valid():
            width = max(1, self.host.winfo_width())
            height = max(1, self.host.winfo_height())
            # SWP_FRAMECHANGED | SWP_NOACTIVATE | SWP_NOZORDER
            if not self.user32.SetWindowPos(self.hwnd, None, 0, 0, width, height, 0x0034):
                raise ctypes.WinError(ctypes.get_last_error())

    def set_visible(self, visible):
        if self.valid():
            self.user32.ShowWindowAsync(self.hwnd, 5 if visible else 0)

    def rect(self):
        if not self.valid():
            return None
        rect = wintypes.RECT()
        if self.user32.GetWindowRect(self.hwnd, ctypes.byref(rect)):
            return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top
        return None

    def clear(self):
        self.set_visible(False)
        self.hwnd = None
        self.pid = None
