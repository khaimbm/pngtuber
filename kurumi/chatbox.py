"""The small window to type in."""
import ctypes
from ctypes import wintypes as w

from PIL import Image, ImageDraw

from . import brain
from .settings import BUBBLE_LINE, BUBBLE_TEXT, CHAT_FILL, CHAT_PINK, CHAT_RED, CLASS_NAME
from .win32 import (
    BitBlt, CreateCompatibleDC, CreateFont, CreateRoundRectRgn, CreateSolidBrush,
    CreateWindowEx, DefWindowProc, GetModuleHandle, GetWindowRect, GetWindowText,
    InvalidateRect, LoadCursor, RegisterClass, SelectObject, SendMessage, SetFocus,
    SetForegroundWindow, SetTextColor, SetWindowPos, SetWindowRgn, SetWindowText, ShowWindow,
    WM_CLOSE, WM_KEYDOWN, WM_LBUTTONUP, WNDCLASS, WNDPROC, WS_EX_TOOLWINDOW, WS_EX_TOPMOST,
    WS_POPUP, load_font, make_bitmap, put_picture, screen_scale)


class ChatBox:
    """The small window to type in, drawn like her speech bubble."""

    def __init__(self, owner, on_top, send, counter):
        self.send, self.counter = send, counter
        self.visible = False
        self.wndproc = WNDPROC(self.on_message)     # keep a reference
        instance = GetModuleHandle(None)
        wc = WNDCLASS(lpfnWndProc=self.wndproc, hInstance=instance,
                      hCursor=LoadCursor(None, 32512), lpszClassName=CLASS_NAME + "Chat")
        RegisterClass(ctypes.byref(wc))
        scale = screen_scale()
        self.w, self.h = round(300 * scale), round(82 * scale)
        self.title_font = load_font(round(13 * scale), bold=True)
        self.small_font = load_font(round(11 * scale))
        self.brush = CreateSolidBrush(0xFFFFFF)
        self.dc, self.bitmap = CreateCompatibleDC(None), None
        self.hwnd = CreateWindowEx(WS_EX_TOOLWINDOW | (WS_EX_TOPMOST if on_top else 0),
                                   CLASS_NAME + "Chat", "Talk to her", WS_POPUP | 0x2000000,
                                   0, 0, self.w, self.h, owner, None, instance, None)
        if not self.hwnd:
            raise ctypes.WinError(ctypes.get_last_error())
        corner = round(36 * scale)
        SetWindowRgn(self.hwnd, CreateRoundRectRgn(0, 0, self.w + 1, self.h + 1, corner, corner), 0)
        line = round(22 * scale)
        self.field = (round(12 * scale), round(35 * scale), self.w - round(12 * scale),
                      self.h - round(12 * scale))
        left, top, right, bottom = self.field
        pad = round(14 * scale)
        self.edit = CreateWindowEx(0, "EDIT", None, 0x50010080, left + pad,       # one line
                                   (top + bottom - line) // 2, right - left - 2 * pad, line,
                                   self.hwnd, None, instance, None)
        font = CreateFont(-round(15 * scale), 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, "Segoe UI")
        SendMessage(self.edit, 0x30, font, 1)
        SendMessage(self.edit, 0xC5, brain.LONGEST_QUESTION, 0)
        self.redraw()

    def redraw(self):
        """Draw the background with the heart and how many messages were sent today."""
        k = 3                           # drawn bigger, then reduced: smooth edges
        scale = screen_scale()
        im = Image.new("RGB", (self.w * k, self.h * k), BUBBLE_LINE)
        d = ImageDraw.Draw(im)
        i = round(3 * scale) * k
        d.rounded_rectangle((i, i, self.w * k - 1 - i, self.h * k - 1 - i),
                            round(18 * scale) * k - i, fill=CHAT_FILL)
        left, top, right, bottom = (v * k for v in self.field)
        d.rounded_rectangle((left, top, right, bottom), (bottom - top) // 2,
                            fill=(255, 255, 255), outline=CHAT_PINK, width=round(1.5 * scale * k))
        u, x, y = scale * k, 21 * scale * k, 19 * scale * k         # heart
        for side in (-1, 1):
            cx = x + side * 2.9 * u
            d.ellipse((cx - 3.4 * u, y - 5 * u, cx + 3.4 * u, y + 1.8 * u), fill=CHAT_RED)
        d.polygon([(x - 6 * u, y), (x + 6 * u, y), (x, y + 6.5 * u)], fill=CHAT_RED)
        x, r = self.w * k - 21 * u, 3.6 * u                         # close
        for side in (-1, 1):
            d.line((x - r, y - side * r, x + r, y + side * r), fill=BUBBLE_LINE, width=round(2 * u))
        im = im.resize((self.w, self.h), Image.Resampling.BOX)
        d = ImageDraw.Draw(im)
        middle = round(19 * scale)
        d.text((round(33 * scale), middle), "Talk to me!", font=self.title_font,
               fill=BUBBLE_TEXT, anchor="lm")
        d.text((self.w - round(36 * scale), middle), self.counter(), font=self.small_font,
               fill=BUBBLE_LINE, anchor="rm")
        if not self.bitmap:
            self.bitmap, self.bits = make_bitmap(self.w, self.h)
            SelectObject(self.dc, self.bitmap)
        put_picture(self.bits, im.convert("RGBA").convert("RGBa"))
        InvalidateRect(self.hwnd, None, 1)

    def on_message(self, hwnd, msg, wparam, lparam):
        if msg == 0x14:                 # background
            BitBlt(wparam, 0, 0, self.w, self.h, self.dc, 0, 0, 0xCC0020)
            return 1
        if msg == 0x133:                # colours of the text field
            r, g, b = BUBBLE_TEXT
            SetTextColor(wparam, r | g << 8 | b << 16)
            return self.brush
        if msg == 0x84:                 # drag her box by its background
            r = w.RECT()
            GetWindowRect(hwnd, ctypes.byref(r))
            x, y = ctypes.c_short(lparam & 0xFFFF).value, ctypes.c_short(lparam >> 16 & 0xFFFF).value
            on_close = x > r.right - self.field[1] and y < r.top + self.field[1]
            return 1 if on_close else 2
        if msg == WM_LBUTTONUP or msg == WM_CLOSE:      # only the cross gets clicks
            self.hide()
            return 0
        if msg == 0x07:                 # the keyboard goes to the text field
            SetFocus(self.edit)
            return 0
        return DefWindowProc(hwnd, msg, wparam, lparam)

    def key(self, msg):
        """Enter and Esc in the text field. True if it was one of them."""
        if msg.hWnd != self.edit or msg.message != WM_KEYDOWN or msg.wParam not in (0x0D, 0x1B):
            return False
        if msg.wParam == 0x1B:
            self.hide()
        else:
            text = ctypes.create_unicode_buffer(brain.LONGEST_QUESTION + 1)
            GetWindowText(self.edit, text, len(text))
            if text.value.strip() and self.send(text.value.strip()):
                SetWindowText(self.edit, "")
        return True

    def move(self, x, y):
        SetWindowPos(self.hwnd, None, x, y, 0, 0, 0x1 | 0x4 | 0x10)

    def show(self, x, y):
        self.move(x, y)
        ShowWindow(self.hwnd, 5)
        SetForegroundWindow(self.hwnd)
        SetFocus(self.edit)
        self.visible = True

    def hide(self):
        ShowWindow(self.hwnd, 0)
        self.visible = False
