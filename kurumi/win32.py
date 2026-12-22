"""The Windows functions she needs, and small helpers around them."""
import ctypes
import os
from ctypes import wintypes as w

from PIL import Image, ImageFont

from .settings import CLASS_NAME


user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)


class WNDCLASS(ctypes.Structure):
    _fields_ = [("style", w.UINT), ("lpfnWndProc", WNDPROC),
                ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                ("hInstance", w.HINSTANCE), ("hIcon", w.HANDLE),
                ("hCursor", w.HANDLE), ("hbrBackground", w.HANDLE),
                ("lpszMenuName", w.LPCWSTR), ("lpszClassName", w.LPCWSTR)]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [("op", ctypes.c_ubyte), ("flags", ctypes.c_ubyte),
                ("alpha", ctypes.c_ubyte), ("format", ctypes.c_ubyte)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", w.DWORD), ("biWidth", w.LONG), ("biHeight", w.LONG),
                ("biPlanes", w.WORD), ("biBitCount", w.WORD),
                ("biCompression", w.DWORD), ("biSizeImage", w.DWORD),
                ("biXPelsPerMeter", w.LONG), ("biYPelsPerMeter", w.LONG),
                ("biClrUsed", w.DWORD), ("biClrImportant", w.DWORD)]


class POWER(ctypes.Structure):
    _fields_ = [("plugged", ctypes.c_ubyte), ("battery", ctypes.c_ubyte),
                ("percent", ctypes.c_ubyte), ("saver", ctypes.c_ubyte),
                ("left", w.DWORD), ("full", w.DWORD)]


class LASTINPUT(ctypes.Structure):
    _fields_ = [("cbSize", w.UINT), ("dwTime", w.DWORD)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", w.DWORD), ("rcMonitor", w.RECT),
                ("rcWork", w.RECT), ("dwFlags", w.DWORD)]


def declare(lib, name, result, *args):
    f = getattr(lib, name)
    f.restype, f.argtypes = result, args
    return f


P = ctypes.POINTER
DefWindowProc = declare(user32, "DefWindowProcW", LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
RegisterClass = declare(user32, "RegisterClassW", w.ATOM, P(WNDCLASS))
CreateWindowEx = declare(user32, "CreateWindowExW", w.HWND, w.DWORD, w.LPCWSTR, w.LPCWSTR,
                         w.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                         w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID)
DestroyWindow = declare(user32, "DestroyWindow", w.BOOL, w.HWND)
ShowWindow = declare(user32, "ShowWindow", w.BOOL, w.HWND, ctypes.c_int)
SetWindowPos = declare(user32, "SetWindowPos", w.BOOL, w.HWND, w.HWND, ctypes.c_int,
                       ctypes.c_int, ctypes.c_int, ctypes.c_int, w.UINT)
SetForegroundWindow = declare(user32, "SetForegroundWindow", w.BOOL, w.HWND)
FindWindow = declare(user32, "FindWindowW", w.HWND, w.LPCWSTR, w.LPCWSTR)
PostMessage = declare(user32, "PostMessageW", w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
PostQuitMessage = declare(user32, "PostQuitMessage", None, ctypes.c_int)
GetMessage = declare(user32, "GetMessageW", ctypes.c_int, P(w.MSG), w.HWND, w.UINT, w.UINT)
TranslateMessage = declare(user32, "TranslateMessage", w.BOOL, P(w.MSG))
DispatchMessage = declare(user32, "DispatchMessageW", LRESULT, P(w.MSG))
SetTimer = declare(user32, "SetTimer", ctypes.c_size_t, w.HWND, ctypes.c_size_t, w.UINT, w.LPVOID)
SetCapture = declare(user32, "SetCapture", w.HWND, w.HWND)
ReleaseCapture = declare(user32, "ReleaseCapture", w.BOOL)
ClientToScreen = declare(user32, "ClientToScreen", w.BOOL, w.HWND, P(w.POINT))
GetCursorPos = declare(user32, "GetCursorPos", w.BOOL, P(w.POINT))
LoadCursor = declare(user32, "LoadCursorW", w.HANDLE, w.HINSTANCE, ctypes.c_void_p)
MonitorFromRect = declare(user32, "MonitorFromRect", w.HANDLE, P(w.RECT), w.DWORD)
GetForegroundWindow = declare(user32, "GetForegroundWindow", w.HWND)
WindowFromPoint = declare(user32, "WindowFromPoint", w.HWND, w.POINT)
GetAncestor = declare(user32, "GetAncestor", w.HWND, w.HWND, w.UINT)
GetWindowRect = declare(user32, "GetWindowRect", w.BOOL, w.HWND, P(w.RECT))
GetClassName = declare(user32, "GetClassNameW", ctypes.c_int, w.HWND, w.LPWSTR, ctypes.c_int)
GetWindowLong = declare(user32, "GetWindowLongW", w.LONG, w.HWND, ctypes.c_int)
IsZoomed = declare(user32, "IsZoomed", w.BOOL, w.HWND)
IsWindowVisible = declare(user32, "IsWindowVisible", w.BOOL, w.HWND)
GetMonitorInfo = declare(user32, "GetMonitorInfoW", w.BOOL, w.HANDLE, P(MONITORINFO))
CreatePopupMenu = declare(user32, "CreatePopupMenu", w.HMENU)
AppendMenu = declare(user32, "AppendMenuW", w.BOOL, w.HMENU, w.UINT, ctypes.c_size_t, w.LPCWSTR)
TrackPopupMenu = declare(user32, "TrackPopupMenu", ctypes.c_int, w.HMENU, w.UINT, ctypes.c_int,
                         ctypes.c_int, ctypes.c_int, w.HWND, w.LPVOID)
DestroyMenu = declare(user32, "DestroyMenu", w.BOOL, w.HMENU)
MessageBox = declare(user32, "MessageBoxW", ctypes.c_int, w.HWND, w.LPCWSTR, w.LPCWSTR, w.UINT)
UpdateLayeredWindow = declare(user32, "UpdateLayeredWindow", w.BOOL, w.HWND, w.HDC, P(w.POINT),
                              P(w.SIZE), w.HDC, P(w.POINT), w.COLORREF, P(BLENDFUNCTION), w.DWORD)
SendMessage = declare(user32, "SendMessageW", LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
SetFocus = declare(user32, "SetFocus", w.HWND, w.HWND)
SetWindowText = declare(user32, "SetWindowTextW", w.BOOL, w.HWND, w.LPCWSTR)
GetWindowText = declare(user32, "GetWindowTextW", ctypes.c_int, w.HWND, w.LPWSTR, ctypes.c_int)
GetClientRect = declare(user32, "GetClientRect", w.BOOL, w.HWND, P(w.RECT))
InvalidateRect = declare(user32, "InvalidateRect", w.BOOL, w.HWND, P(w.RECT), w.BOOL)
SetWindowRgn = declare(user32, "SetWindowRgn", ctypes.c_int, w.HWND, w.HANDLE, w.BOOL)
CreateRoundRectRgn = declare(gdi32, "CreateRoundRectRgn", w.HANDLE, *[ctypes.c_int] * 6)
CreateSolidBrush = declare(gdi32, "CreateSolidBrush", w.HANDLE, w.COLORREF)
SetTextColor = declare(gdi32, "SetTextColor", w.COLORREF, w.HDC, w.COLORREF)
BitBlt = declare(gdi32, "BitBlt", w.BOOL, w.HDC, *[ctypes.c_int] * 4, w.HDC, ctypes.c_int,
                 ctypes.c_int, w.DWORD)
CreateFont = declare(gdi32, "CreateFontW", w.HANDLE, *[ctypes.c_int] * 5, *[w.DWORD] * 8,
                     w.LPCWSTR)
CreateCompatibleDC = declare(gdi32, "CreateCompatibleDC", w.HDC, w.HDC)
CreateDIBSection = declare(gdi32, "CreateDIBSection", w.HBITMAP, w.HDC, P(BITMAPINFOHEADER),
                           w.UINT, P(ctypes.c_void_p), w.HANDLE, w.DWORD)
SelectObject = declare(gdi32, "SelectObject", w.HGDIOBJ, w.HDC, w.HGDIOBJ)
DeleteObject = declare(gdi32, "DeleteObject", w.BOOL, w.HGDIOBJ)
GetPowerStatus = declare(kernel32, "GetSystemPowerStatus", w.BOOL, P(POWER))
GetWindowThreadProcessId = declare(user32, "GetWindowThreadProcessId", w.DWORD, w.HWND, P(w.DWORD))
GetLastInput = declare(user32, "GetLastInputInfo", w.BOOL, P(LASTINPUT))
GetTickCount = declare(kernel32, "GetTickCount", w.DWORD)
GetModuleHandle = declare(kernel32, "GetModuleHandleW", w.HMODULE, w.LPCWSTR)

WM_ACTIVATE = 0x06
WM_DESTROY, WM_CLOSE, WM_SETTINGCHANGE, WM_DISPLAYCHANGE = 0x02, 0x10, 0x1A, 0x7E
WM_KEYDOWN, WM_TIMER, WM_MOUSEMOVE = 0x100, 0x113, 0x200
WM_LBUTTONDOWN, WM_LBUTTONUP, WM_RBUTTONUP, WM_CAPTURECHANGED = 0x201, 0x202, 0x205, 0x215
WM_COME_HERE = 0x8001           # sent by a second start
WM_ANSWER = 0x8002              # her brain has an answer
WS_POPUP = 0x80000000
WS_EX_LAYERED, WS_EX_TOOLWINDOW, WS_EX_TOPMOST = 0x80000, 0x80, 0x8
WS_EX_TRANSPARENT, WS_EX_NOACTIVATE = 0x20, 0x8000000
WS_EX_APPWINDOW, WS_SYSMENU = 0x40000, 0x80000          # a button on the taskbar
MF_CHECKED, MF_POPUP, MF_SEPARATOR = 0x8, 0x10, 0x800


# The desktop, the Start menu and Alt+Tab also cover the screen, but are no presentation.
NOT_FULL_SCREEN = {"Progman", "WorkerW", "Shell_TrayWnd", "Windows.UI.Core.CoreWindow",
                   "MultitaskingViewFrame", "XamlExplorerHostIslandWindow", "ForegroundStaging",
                   "TaskSwitcherWnd", CLASS_NAME, CLASS_NAME + "Bubble"}


def is_full_screen(hwnd, monitor):
    """Does this window cover the whole monitor, taskbar included?"""
    if not hwnd or not IsWindowVisible(hwnd):
        return False
    name = ctypes.create_unicode_buffer(80)
    GetClassName(hwnd, name, 80)
    r = w.RECT()
    if name.value in NOT_FULL_SCREEN or not GetWindowRect(hwnd, ctypes.byref(r)):
        return False
    if IsZoomed(hwnd) and GetWindowLong(hwnd, -16) & 0xC00000 == 0xC00000:
        return False                    # only maximised: it still has its title bar
    return (r.left <= monitor.left and r.top <= monitor.top
            and r.right >= monitor.right and r.bottom >= monitor.bottom)


def user_is_there():
    """Was the mouse or keyboard used in the last minute?"""
    info = LASTINPUT(cbSize=ctypes.sizeof(LASTINPUT))
    if not GetLastInput(ctypes.byref(info)):
        return True
    return (GetTickCount() - info.dwTime) & 0xFFFFFFFF < 60000


def set_dpi_aware():
    """Without this Windows stretches her and she looks blurry."""
    try:
        f = declare(user32, "SetProcessDpiAwarenessContext", w.BOOL, ctypes.c_void_p)
        if f(ctypes.c_void_p(-4)):
            return
    except AttributeError:
        pass
    user32.SetProcessDPIAware()


def screen_scale():
    try:
        return user32.GetDpiForSystem() / 96
    except AttributeError:
        return 1.0


def make_bitmap(width, height):
    """A picture Windows can show. Returns its handle and the address of its pixels."""
    head = BITMAPINFOHEADER(biSize=ctypes.sizeof(BITMAPINFOHEADER), biWidth=width,
                            biHeight=-height, biPlanes=1, biBitCount=32)
    bits = ctypes.c_void_p()
    bitmap = CreateDIBSection(None, ctypes.byref(head), 0, ctypes.byref(bits), None, 0)
    if not bitmap:
        raise ctypes.WinError(ctypes.get_last_error())
    return bitmap, bits


def put_picture(bits, im):
    """Copy a Pillow "RGBa" picture into a bitmap of the same size."""
    r, g, b, a = im.split()
    data = Image.merge("RGBa", (b, g, r, a)).tobytes()
    ctypes.memmove(bits, data, len(data))


def show_bitmap(hwnd, dc, x, y, width, height, from_x=0):
    return UpdateLayeredWindow(hwnd, None, ctypes.byref(w.POINT(x, y)),
                               ctypes.byref(w.SIZE(width, height)), dc,
                               ctypes.byref(w.POINT(from_x, 0)), 0,
                               ctypes.byref(BLENDFUNCTION(0, 0, 255, 1)), 2)


def load_font(size, bold=False):
    folder = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts")
    try:
        return ImageFont.truetype(os.path.join(folder, "segoeuib.ttf" if bold else "segoeui.ttf"), size)
    except OSError:
        return ImageFont.load_default(size)
