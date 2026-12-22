"""The small window above her: bubbles, hearts, Zzz and snacks."""
import ctypes

from .settings import CLASS_NAME
from .win32 import (
    CreateCompatibleDC, CreateWindowEx, DefWindowProc, DeleteObject, GetModuleHandle,
    RegisterClass, SelectObject, ShowWindow, WNDCLASS, WNDPROC, WS_EX_LAYERED,
    WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW, WS_EX_TOPMOST, WS_EX_TRANSPARENT, WS_POPUP,
    make_bitmap, put_picture, show_bitmap)


class Overlay:
    """A small picture above her that the mouse goes straight through."""

    def __init__(self, owner, on_top):
        self.wndproc = WNDPROC(lambda *a: DefWindowProc(*a))        # keep a reference
        instance = GetModuleHandle(None)
        wc = WNDCLASS(lpfnWndProc=self.wndproc, hInstance=instance,
                      lpszClassName=CLASS_NAME + "Bubble")
        RegisterClass(ctypes.byref(wc))
        style = (WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE
                 | (WS_EX_TOPMOST if on_top else 0))
        self.hwnd = CreateWindowEx(style, CLASS_NAME + "Bubble", None, WS_POPUP, 0, 0, 1, 1,
                                   owner, None, instance, None)
        if not self.hwnd:
            raise ctypes.WinError(ctypes.get_last_error())
        self.dc = CreateCompatibleDC(None)
        self.bitmap, self.size = None, None
        self.key = self.place = None
        self.visible = False

    def show(self, key, make, x, y):
        """make() is only called when key (what the picture shows) has changed."""
        if key != self.key:
            im = make().convert("RGBa")
            if im.size != self.size:
                bitmap, self.bits = make_bitmap(*im.size)
                SelectObject(self.dc, bitmap)
                if self.bitmap:
                    DeleteObject(self.bitmap)
                self.bitmap, self.size = bitmap, im.size
            put_picture(self.bits, im)
            self.key, self.place = key, None
        if self.place != (x, y) and show_bitmap(self.hwnd, self.dc, x, y, *self.size):
            self.place = (x, y)
        if not self.visible:
            ShowWindow(self.hwnd, 4)
            self.visible = True

    def hide(self):
        if self.visible:
            ShowWindow(self.hwnd, 0)
            self.visible = False
