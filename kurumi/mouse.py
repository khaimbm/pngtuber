"""Clicks, dragging and letting go."""
import ctypes
import random
import time
from ctypes import wintypes as w

from .settings import (
    ANNOYED, ANNOYED_CLICKS, ANNOYED_SECONDS, ANNOYED_WINDOW, DOUBLE_CLICK_SECONDS,
    DRAG_PIXELS, LAUGHING, REACTION_SECONDS, RELIEVED_SECONDS, SLEEP_AFTER, SMILE, SURPRISED, WAKE_LINES)
from .win32 import ClientToScreen, SetCapture, SetForegroundWindow


class Mouse:
    def noticed(self):
        """The user did something with her."""
        now = time.monotonic()
        self.stop_peek()
        self.was_woken()
        self.hop, self.follow_until, self.dance_until, self.drop = None, 0.0, 0.0, None
        self.fly = self.idle = None
        if self.alarm:                  # the reminder has been seen
            self.speech, self.alarm = None, False
        self.woken = now - self.last_attention > SLEEP_AFTER
        self.last_attention = now

    def mouse_on_screen(self, lparam):
        p = w.POINT(ctypes.c_short(lparam & 0xFFFF).value,
                    ctypes.c_short(lparam >> 16 & 0xFFFF).value)
        ClientToScreen(self.hwnd, ctypes.byref(p))
        return p.x, p.y

    def mouse_down(self, lparam):
        if self.peek:
            self.caught()
            return
        self.noticed()
        self.press = (*self.mouse_on_screen(lparam), self.x, self.y)
        self.trail, self.pat_until, self.rubs = [], 0.0, []
        SetForegroundWindow(self.hwnd)      # so that Esc reaches her
        SetCapture(self.hwnd)

    def mouse_move(self, lparam):
        if self.peek:
            return
        if not self.press:
            self.rub(ctypes.c_short(lparam & 0xFFFF).value, ctypes.c_short(lparam >> 16 & 0xFFFF).value)
            return
        mx, my = self.mouse_on_screen(lparam)
        px, py, x, y = self.press
        if not self.dragging and max(abs(mx - px), abs(my - py)) >= DRAG_PIXELS:
            self.dragging = True
            self.raised = 0             # taken off her bar
            if not self.bar.pinned:
                self.bar.close()
            self.jump_start = None
        if self.dragging:
            self.x, self.y = x + mx - px, y + my - py
            now = time.monotonic()
            self.trail = [p for p in self.trail if now - p[0] < 0.12] + [(now, self.x, self.y)]
            self.tick()

    def mouse_up(self):
        was_pressed, was_dragging = self.press, self.dragging
        self.press, self.dragging = None, False
        self.last_attention = time.monotonic()
        if was_dragging and self.thrown():
            pass
        elif was_dragging:
            self.react(SMILE, RELIEVED_SECONDS)
            self.keep_on_screen()
            self.save_state()
        elif was_pressed:
            self.clicked()
        self.tick()

    def clicked(self):
        now = time.monotonic()
        self.clicks = [t for t in self.clicks if now - t < ANNOYED_WINDOW] + [now]
        if now < self.grumpy_until and len(self.clicks) == 1:
            if not self.muted and not self.thinking:
                self.say(random.choice(WAKE_LINES), ANNOYED)
            return
        still_annoyed = self.face == ANNOYED and now < self.face_until
        if still_annoyed or len(self.clicks) >= ANNOYED_CLICKS:
            self.react(ANNOYED, ANNOYED_SECONDS)
        else:
            face = SURPRISED if self.woken else random.choice((SURPRISED, LAUGHING))
            self.react(face, REACTION_SECONDS, jump=True)
            if len(self.clicks) > 1 and now - self.clicks[-2] < DOUBLE_CLICK_SECONDS:
                self.open_chat()
