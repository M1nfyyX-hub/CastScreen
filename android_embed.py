"""Attach the scrcpy renderer to a native child window of the CastScreen UI."""
import ctypes
from ctypes import wintypes


class EmbeddedAndroidWindow:
    """Own one scrcpy window, matched by the exact process and CastScreen title."""

    def __init__(self, host):
        self.host = host
        self.hwnd = None
        self.pid = None
        self.original = None
        self.size = None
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
        u.IsWindowVisible.argtypes = [hwnd]
        u.IsWindowVisible.restype = wintypes.BOOL
        u.IsIconic.argtypes = [hwnd]
        u.IsIconic.restype = wintypes.BOOL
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

    def valid(self):
        return bool(self.hwnd and self.user32.IsWindow(self.hwnd)
                    and self.window_pid(self.hwnd) == self.pid)

    def attach(self, hwnd, pid):
        if self.window_pid(hwnd) != pid:
            raise RuntimeError("Renderer window belongs to a different process")
        u = self.user32
        parent = self.host.winfo_id()
        style = u.GetWindowLongW(hwnd, -16)
        exstyle = u.GetWindowLongW(hwnd, -20)
        original_rect = wintypes.RECT()
        if not u.GetWindowRect(hwnd, ctypes.byref(original_rect)):
            raise ctypes.WinError(ctypes.get_last_error())
        self.hwnd, self.pid = hwnd, pid
        self.original = (style, exstyle, original_rect)
        # Do not hide an initialized SDL renderer before changing its parent.
        # Hiding it asynchronously can race against SDL's first video frame.
        child_style = (style & ~0x80000000 & ~0x00C00000 & ~0x00040000) | 0x40000000 | 0x04000000
        try:
            u.SetWindowLongW(hwnd, -16, ctypes.c_long(child_style).value)
            u.SetWindowLongW(hwnd, -20, exstyle & ~0x00040000)
            u.SetParent(hwnd, parent)
            if u.GetParent(hwnd) != parent:
                raise RuntimeError("Windows could not embed the scrcpy display")
            self.size = None
            self.resize(frame_changed=True)
        except Exception:
            self.detach()
            raise

    def resize(self, frame_changed=False):
        if self.valid():
            width = max(1, self.host.winfo_width())
            height = max(1, self.host.winfo_height())
            if self.size == (width, height) and not frame_changed:
                return
            flags = 0x0014 | (0x0020 if frame_changed else 0)
            if not self.user32.SetWindowPos(self.hwnd, None, 0, 0, width, height, flags):
                raise ctypes.WinError(ctypes.get_last_error())
            self.size = width, height

    def set_visible(self, visible):
        if self.valid():
            self.user32.ShowWindowAsync(self.hwnd, 5 if visible else 0)

    def detach(self):
        """Restore the original top-level window without killing the Android stream."""
        if not self.valid() or self.original is None:
            self.clear()
            return False
        u = self.user32
        hwnd = self.hwnd
        style, exstyle, rect = self.original
        u.SetParent(hwnd, None)
        u.SetWindowLongW(hwnd, -16, style)
        u.SetWindowLongW(hwnd, -20, exstyle)
        if u.GetParent(hwnd):
            return False
        x, y = max(0, rect.left), max(0, rect.top)
        width = max(160, rect.right - rect.left)
        height = max(160, rect.bottom - rect.top)
        restored = bool(u.SetWindowPos(hwnd, None, x, y, width, height, 0x0034))
        u.ShowWindowAsync(hwnd, 5)
        self.clear()
        return restored

    def rect(self):
        if not self.valid():
            return None
        rect = wintypes.RECT()
        if self.user32.GetWindowRect(self.hwnd, ctypes.byref(rect)):
            return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top
        return None

    def clear(self):
        self.hwnd = None
        self.pid = None
        self.original = None
        self.size = None
