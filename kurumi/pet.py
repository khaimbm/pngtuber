"""Puts all parts of her together."""
import ctypes
import random
import time
from ctypes import wintypes as w

from . import voice
from .animation import Animation
from .bar import Bar
from .care import Care
from .chatbox import ChatBox
from .chatting import Chatting
from .drawing import Drawing
from .log import log_error
from .menu import Menu
from .mouse import Mouse
from .overlay import Overlay
from .peek import Peek
from .pictures import Pictures
from .settings import (
    BLINK_EVERY, CLASS_NAME, IDLE_EVERY, REACTION_SECONDS, READ_SECONDS, SMILE, SURPRISED,
    TALK_EVERY)
from .sleeping import Sleeping
from .state import State
from .talking import Talking, load_lines
from .timers import Timers
from .walking import Walking
from .win32 import (
    CreateCompatibleDC, DefWindowProc, DestroyWindow, DispatchMessage, FindWindow, GetMessage,
    PostMessage, PostQuitMessage, ReleaseCapture, SetWindowPos, TranslateMessage, WM_ACTIVATE,
    WM_ANSWER, WM_CAPTURECHANGED, WM_COME_HERE, WM_DESTROY, WM_DISPLAYCHANGE, WM_KEYDOWN,
    WM_LBUTTONDOWN, WM_LBUTTONUP, WM_MOUSEMOVE, WM_RBUTTONUP, WM_SETTINGCHANGE, WM_TIMER,
    WNDPROC, load_font, screen_scale, set_dpi_aware)
from .window import Window


class Pet(State, Pictures, Window, Animation, Peek, Walking, Care, Timers, Talking, Chatting,
          Drawing, Sleeping, Mouse, Menu):
    def __init__(self):
        self.voice = voice.Voice()
        self.hearts_until = 0.0
        self.load_state()
        self.sources = {}
        self.scaled = {}        # pictures at the current size
        self.dc = CreateCompatibleDC(None)
        self.bitmap = None
        self.shown = None
        self.peek, self.peeked = None, False    # what she is doing; and already done
        self.sleep_pictures, self.sleep_dc, self.sleep_bitmap = {}, None, None
        self.lies, self.lay_since, self.grumpy_until = None, 0.0, 0.0
        self.raised = 0                 # how much her bar lifts her
        self.peek_kinds = []            # those she has not done yet
        self.peek_dc, self.peek_bitmaps = CreateCompatibleDC(None), {}
        self.timer_ms = 0

        now = time.monotonic()
        self.face, self.face_until = None, 0.0
        self.jump_start = None
        self.next_blink = now + random.uniform(*BLINK_EVERY)
        self.clicks = []
        self.press = None       # mouse and window position when pressed
        self.dragging = False

        self.last_tick = now
        self.lean_x = self.lean_y = 0.0
        self.hair = self.hair_speed = None      # where the hair tips are

        self.breath = 0.0
        self.last_attention = now
        self.woken = False
        self.lines, self.unsaid = load_lines(), []
        self.speech, self.speech_start = None, 0.0      # the wrapped text
        self.next_talk = now + random.uniform(*TALK_EVERY)
        scale = screen_scale()
        self.text_font = load_font(round(15 * scale))
        self.line_height = round(21 * scale)
        self.shape = self.shape_key = None
        self.read_seconds, self.mood = READ_SECONDS, SMILE
        self.history = []               # of the chat; only kept while she runs
        self.thinking, self.answer = False, None
        self.eye_x = self.eye_y = 0.0
        self.follow_until = self.dance_until = 0.0
        self.hide_from = self.hide_until = 0.0
        self.drop = None                # when and from how high she comes down
        self.alarm = False              # the bubble is a reminder
        self.hop = None                 # the trip she is on
        self.next_hop = now + 15
        self.look_until = 0.0
        self.menu_open = self.hidden = False
        self.next_check, self.covered = 0.0, 0
        self.settle = -9.0              # when she last came to a stop
        self.idle, self.next_idle = None, now + random.uniform(*IDLE_EVERY)     # name, start, side
        self.trail = []                 # where she was dragged: time, x, y
        self.fly = None                 # thrown: exact place and speed
        self.rubs, self.rub_x, self.rub_way = [], None, 0
        self.pat_start = self.pat_until = self.pat_rest = 0.0
        self.eating = None              # snack, start
        self.snacks = []                # when she got them
        self.next_minute = now + 8
        self.battery_warned = False

        self.load_pictures()
        self.measure()
        self.wndproc = WNDPROC(self.on_message)     # keep a reference
        self.make_window()
        self.overlay = Overlay(self.hwnd, self.on_top)
        self.chat = ChatBox(self.hwnd, self.on_top, self.ask, self.chats_today)
        self.bar = Bar(self, self.on_top)

    def on_message(self, hwnd, msg, wparam, lparam):
        try:
            if msg == WM_TIMER:
                self.tick()
            elif msg == WM_LBUTTONDOWN:
                self.mouse_down(lparam)
            elif msg == WM_MOUSEMOVE:
                self.mouse_move(lparam)
            elif msg == WM_LBUTTONUP:
                self.mouse_up()
                ReleaseCapture()
            elif msg == WM_CAPTURECHANGED:
                if self.press:          # another window took the mouse
                    if not self.dragging:
                        self.press = None
                    else:
                        self.mouse_up()
            elif msg == WM_RBUTTONUP:
                if not self.press:
                    if wparam & 4:              # with Shift: the plain menu
                        self.close_bar()
                        self.menu(lparam)
                    elif self.bar.wanted:
                        self.close_bar()
                    else:
                        self.open_bar()
            elif msg == WM_KEYDOWN and wparam == 0x1B:
                DestroyWindow(hwnd)
            elif msg == WM_ACTIVATE:
                # Not by her own click, menu, chat box or question: by the taskbar or Alt+Tab
                if wparam & 0xFFFF and not (self.press or self.menu_open or self.is_mine(lparam)):
                    PostMessage(hwnd, WM_COME_HERE, 0, 0)
                if not wparam & 0xFFFF:
                    self.bar_left(lparam)
                return DefWindowProc(hwnd, msg, wparam, lparam)
            elif msg == WM_COME_HERE:
                self.noticed()
                self.hide_until = 0.0
                self.keep_on_screen()
                SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x1 | 0x2 | 0x10 | 0x200)
                self.set_on_top(self.on_top)
                self.react(SURPRISED, REACTION_SECONDS, jump=True)
                self.tick()
            elif msg == WM_ANSWER:
                self.got_answer()
            elif msg == WM_DESTROY:
                self.voice.close()
                self.save_state()
                PostQuitMessage(0)
            else:
                if msg == WM_DISPLAYCHANGE:
                    self.stop_peek()
                if msg in (WM_DISPLAYCHANGE, WM_SETTINGCHANGE) and not self.dragging:
                    self.keep_on_screen()
                return DefWindowProc(hwnd, msg, wparam, lparam)
            return 0
        except Exception:
            # Never leave a broken pet on the screen: write it down and stop.
            self.broken()
            return 0

    def broken(self):
        log_error()
        PostQuitMessage(1)

    def run(self):
        msg = w.MSG()
        while GetMessage(ctypes.byref(msg), None, 0, 0) > 0:
            if self.chat.key(msg):
                continue
            TranslateMessage(ctypes.byref(msg))
            DispatchMessage(ctypes.byref(msg))
        return msg.wParam


def main():
    set_dpi_aware()
    running = FindWindow(CLASS_NAME, None)
    if running:                 # only one of her: wake the first one instead
        PostMessage(running, WM_COME_HERE, 0, 0)
        return 0
    return Pet().run()
