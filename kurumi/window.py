"""Her window: where it is, always on top, hiding behind full screen programs."""
import ctypes
import os
from ctypes import wintypes as w

from . import taskbar
from .settings import CLASS_NAME, HERE, IDLE_MS, SMILE, SNAP_PIXELS, TITLE
from .win32 import (
    CreateWindowEx, GetAncestor, GetForegroundWindow, GetModuleHandle, GetMonitorInfo,
    GetWindowLong, GetWindowThreadProcessId, LoadCursor, MONITORINFO, MonitorFromRect,
    RegisterClass, SetTimer, SetWindowPos, ShowWindow, WNDCLASS, WS_EX_APPWINDOW,
    WS_EX_LAYERED, WS_EX_NOACTIVATE, WS_EX_TOPMOST, WS_POPUP, WS_SYSMENU, WindowFromPoint,
    is_full_screen, show_bitmap)


class Window:
    def make_window(self):
        instance = GetModuleHandle(None)
        wc = WNDCLASS(lpfnWndProc=self.wndproc, hInstance=instance, lpszClassName=CLASS_NAME,
                      hCursor=LoadCursor(None, 32649))      # hand
        if not RegisterClass(ctypes.byref(wc)):
            raise ctypes.WinError(ctypes.get_last_error())
        if self.x is None:
            area = self.work_area()
            self.x, self.y = area.right - self.w - 20, area.bottom - self.h
        self.keep_on_screen()
        # NOACTIVATE: Windows does not pick her when another window is closed
        style = (WS_EX_LAYERED | WS_EX_APPWINDOW | WS_EX_NOACTIVATE
                 | (WS_EX_TOPMOST if self.on_top else 0))
        self.hwnd = CreateWindowEx(style, CLASS_NAME, TITLE, WS_POPUP | WS_SYSMENU, self.x, self.y,
                                   self.w, self.h, None, None, instance, None)
        if not self.hwnd:
            raise ctypes.WinError(ctypes.get_last_error())
        taskbar.add(self.hwnd, TITLE, os.path.join(HERE, "pet.pyw"))
        self.draw(SMILE, (0,) * 7, self.x, self.y)
        ShowWindow(self.hwnd, 4)        # show without taking the keyboard
        SetTimer(self.hwnd, 1, IDLE_MS, None)
        self.timer_ms = IDLE_MS

    def work_area(self):
        """The screen she is on, without the taskbar."""
        return self.monitor().rcWork

    def monitor(self):
        x, y = self.x or 0, self.y or 0
        rect = w.RECT(x, y, x + self.w, y + self.h)
        info = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
        GetMonitorInfo(MonitorFromRect(ctypes.byref(rect), 2), ctypes.byref(info))
        return info

    def keep_on_screen(self):
        a = self.work_area()
        if abs(self.y + self.h - a.bottom) < SNAP_PIXELS:
            self.y = a.bottom - self.h
        self.x = max(a.left - self.w // 2, min(self.x, a.right - self.w // 2))
        self.y = max(a.top, min(self.y, a.bottom - self.h))

    def set_on_top(self, on_top):
        self.on_top = on_top
        # 0x200 = leave related windows alone. Without it Windows sometimes ignores this.
        for hwnd in (self.hwnd, self.overlay.hwnd, self.chat.hwnd, self.bar.hwnd):
            SetWindowPos(hwnd, -1 if on_top else -2, 0, 0, 0, 0, 0x1 | 0x2 | 0x10 | 0x200)

    def is_on_top(self):
        return bool(GetWindowLong(self.hwnd, -20) & WS_EX_TOPMOST)

    def is_mine(self, hwnd):
        owner = w.DWORD()
        GetWindowThreadProcessId(hwnd or None, ctypes.byref(owner))
        return owner.value == os.getpid()

    def hide_in_full_screen(self, now, passed):
        """Hidden while a presentation, video or game covers her screen."""
        if now >= self.next_check:
            self.next_check = now + 0.5
            m = self.monitor().rcMonitor
            middle = WindowFromPoint(w.POINT((m.left + m.right) // 2, (m.top + m.bottom) // 2))
            full = (is_full_screen(GetForegroundWindow(), m)
                    or is_full_screen(GetAncestor(middle, 2) if middle else None, m)
                    or self.hide_from < now < self.hide_until)
            self.covered = self.covered + 1 if full else 0
            if self.covered >= 2 and not self.hidden and not self.press and not self.menu_open:
                self.hidden, self.hop = True, None
                self.stop_peek()
                self.close_bar(at_once=True)
                if not self.thinking:
                    self.speech = None
                self.overlay.hide()
                self.chat.hide()
                ShowWindow(self.hwnd, 0)
                SetTimer(self.hwnd, 1, 500, None)
                self.timer_ms = 500
            elif self.hidden and not full:
                self.hidden = False
                self.keep_on_screen()
                ShowWindow(self.hwnd, 4)
                self.set_on_top(self.on_top)
            elif self.on_top and not self.hidden and not self.menu_open and not self.is_on_top():
                self.set_on_top(True)
        if self.hidden:                 # time stands still for her
            self.last_attention += passed
            self.next_talk += passed
            self.next_hop += passed
        return self.hidden

    def draw(self, face, pose, x, y):
        want = (face, pose, x, y)
        if want == self.shown:
            return
        self.render(face, pose)
        if show_bitmap(self.hwnd, self.dc, x, y, self.w, self.h):
            # it can fail while the PC is locked; try again later
            self.shown = want
