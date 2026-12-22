"""Her button on the Windows taskbar: the icon, and what "Pin to taskbar" starts."""
import ctypes
import os
import sys
import uuid
from ctypes import wintypes as w

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON = os.path.join(HERE, "kurumi.ico")
KEYS = uuid.UUID("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3").bytes_le
STORE = uuid.UUID("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99").bytes_le


class Key(ctypes.Structure):
    _fields_ = [("group", ctypes.c_char * 16), ("number", w.DWORD)]


class Value(ctypes.Structure):
    _fields_ = [("kind", w.USHORT), ("unused", w.USHORT * 3), ("text", w.LPCWSTR),
                ("more", ctypes.c_void_p)]


def set_icon(hwnd):
    user32 = ctypes.WinDLL("user32")
    load, send = user32.LoadImageW, user32.SendMessageW
    load.restype, load.argtypes = w.HANDLE, [w.HINSTANCE, w.LPCWSTR, w.UINT, ctypes.c_int,
                                             ctypes.c_int, w.UINT]
    send.restype, send.argtypes = ctypes.c_ssize_t, [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    for which, width in ((0, 49), (1, 11)):         # small and big, as Windows wants them
        size = user32.GetSystemMetrics(width)
        icon = load(None, ICON, 1, size, size, 0x10)
        if icon:
            send(hwnd, 0x80, which, icon)


def describe(hwnd, name, program):
    """Without this a pinned button would start an empty Python instead of her."""
    python = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    if not os.path.exists(python):
        python = sys.executable
    texts = {5: "Kurumi.DesktopPet", 2: f'"{python}" "{program}"', 4: name, 3: ICON + ",0"}
    get = ctypes.OleDLL("shell32").SHGetPropertyStoreForWindow
    get.argtypes = [w.HWND, ctypes.c_char_p, ctypes.c_void_p]
    store = ctypes.c_void_p()
    get(hwnd, STORE, ctypes.byref(store))
    table = ctypes.cast(store, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]

    def call(place, types, *args):
        return ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *types)(table[place])(store, *args)
    try:
        for number, text in texts.items():
            key, value = Key(KEYS, number), Value(kind=31, text=text)
            call(6, (ctypes.c_void_p, ctypes.c_void_p), ctypes.byref(key), ctypes.byref(value))
        call(7, ())
    finally:
        ctypes.WINFUNCTYPE(w.ULONG, ctypes.c_void_p)(table[2])(store)


def add(hwnd, name, program):
    """She also works without any of this, so problems are ignored."""
    for work in (lambda: set_icon(hwnd), lambda: describe(hwnd, name, program)):
        try:
            work()
        except (OSError, AttributeError):
            pass
