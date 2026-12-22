"""Bored: only her head shows and stares at the user."""
import ctypes
import os
import random
import time
from ctypes import wintypes as w

from PIL import Image

from .settings import (
    CAUGHT_LINES, CAUGHT_ROWS, CAUGHT_SECONDS, GRIN, HERE, LAUGHING, LOVE_CAUGHT, MISSED_LINES,
    PEEK_AFTER, PEEK_KINDS, PEEK_MS, PEEK_PASSES, PEEK_ROWS, PEEK_SIZE, POUT, SIDE_BACK,
    SIDE_OUT, SIDE_STARE, SINK_SECONDS, SLEEP_AFTER, STARE, STOP_DASH, STOP_STARE)
from .win32 import (
    DeleteObject, GetCursorPos, SelectObject, SetTimer, make_bitmap, put_picture, show_bitmap,
    user_is_there)


class Peek:
    def make_peek_pictures(self):
        old, self.peek_bitmaps = self.peek_bitmaps, {}
        for name in (STARE, GRIN):
            try:
                with Image.open(os.path.join(HERE, "sprites_peek", name + ".png")) as im:
                    k = self.zoom * PEEK_SIZE
                    self.peek_w, self.peek_h = round(im.width * k), round(im.height * k)
                    im = im.convert("RGBa").resize((self.peek_w, self.peek_h), Image.Resampling.BOX)
            except OSError:
                self.peek_bitmaps = {}          # no pictures: she just does not do it
                break
            # upright, and lying for the left and the right edge of the screen
            for side, p in ((0, im), (-1, im.transpose(Image.Transpose.ROTATE_270)),
                            (1, im.transpose(Image.Transpose.ROTATE_90))):
                bitmap, bits = make_bitmap(*p.size)
                put_picture(bits, p)
                self.peek_bitmaps[name, side] = bitmap
                SelectObject(self.peek_dc, bitmap)
        for bitmap in old.values():
            DeleteObject(bitmap)

    def maybe_peek(self, now, ignored):
        if ignored < PEEK_AFTER:
            self.peeked = False
            return
        if (self.peek or self.peeked or not self.peek_bitmaps or not self.hopping
                or ignored > SLEEP_AFTER or self.hop or self.speech or self.press
                or self.menu_open or self.chat.visible or self.thinking or self.fly or self.drop
                or self.eating or self.jump_start is not None or self.following(now)
                or now < max(self.face_until, self.dance_until, self.pat_until, self.look_until)
                or self.focusing() or self.y + self.h != self.work_area().bottom
                or not user_is_there()):        # nobody to stare at
            return
        p = w.POINT()
        GetCursorPos(ctypes.byref(p))
        if not (self.x <= p.x < self.x + self.w and self.y <= p.y < self.y + self.h):
            self.start_peek(now)

    def start_peek(self, now):
        area = self.work_area()
        if not self.peek_kinds:
            self.peek_kinds = random.sample(PEEK_KINDS, len(PEEK_KINDS))
        room = max(0, area.bottom - area.top - self.peek_w)
        self.peek = {"kind": self.peek_kinds.pop(), "part": "sink", "start": now, "pass": 0,
                     "stop": random.uniform(0.35, 0.65), "caught": False, "seen": False,
                     "side": 0, "x": 0, "y": area.top + round(room * random.uniform(0.2, 0.7))}
        if self.peek["kind"] == "side":
            self.peek["side"] = random.choice((-1, 1))
        self.peeked, self.idle, self.drop = True, None, None
        self.stand_up(now)
        self.overlay.hide()

    def stop_peek(self):
        """Back to her normal place at once."""
        if self.peek:
            self.peek = self.shown = None

    def peek_part(self, part, now):
        self.peek["part"], self.peek["start"] = part, now

    def peek_along(self, now):
        """self.x and self.y stay where she was, so she comes back there."""
        if self.timer_ms != PEEK_MS:
            SetTimer(self.hwnd, 1, PEEK_MS, None)
            self.timer_ms = PEEK_MS
        peek, area = self.peek, self.work_area()
        part, t = peek["part"], now - peek["start"]
        if part in ("sink", "rise"):
            t /= SINK_SECONDS
            if t < 1:
                gone = round(self.h * (t * t if part == "sink" else (1 - t) ** 2))
                gone = min(gone, self.h - 1)
                show_bitmap(self.hwnd, self.dc, self.x, self.y + gone, self.w, self.h - gone)
            elif part == "sink":
                self.peek_part("move", now + 0.6)
                self.show_head(area, STARE, 0)
            else:
                self.peek_done(now)
        elif part == "caught":                  # she grins and hides
            up = min(1.0, t / 0.12, max(0.0, (CAUGHT_SECONDS - t) / 0.2))
            self.show_head(area, GRIN, CAUGHT_ROWS * up)
            if t > CAUGHT_SECONDS:
                self.peek_part("rise", now)
        elif peek["kind"] == "side":
            back = t - SIDE_OUT - SIDE_STARE
            out = 1 - back / SIDE_BACK if back > 0 else 1 - (1 - max(0.0, min(1.0, t / SIDE_OUT))) ** 2
            self.show_head(area, STARE, PEEK_ROWS * max(0.0, out))
            if back > SIDE_BACK + 0.6:
                self.peek_part("rise", now)
        else:
            seconds, pause = PEEK_PASSES[peek["pass"]]
            way = max(0.0, min(1.0, t / seconds))       # how far she is, 0 to 1
            if peek["kind"] == "stop":
                stop = peek["stop"]
                run = t - stop * seconds - STOP_STARE
                way = min(way, stop) + (1 - stop) * max(0.0, min(1.0, run / STOP_DASH))
                seconds = stop * seconds + STOP_STARE + STOP_DASH
            if t <= seconds + pause:
                peek["x"] = area.right - round((area.right - area.left + self.peek_w) * way)
                self.show_head(area, STARE, PEEK_ROWS)
            elif peek["kind"] == "zoomies" and peek["pass"] + 1 < len(PEEK_PASSES):
                peek["pass"] += 1
                self.peek_part("move", now)
            else:
                self.peek_part("rise", now)

    def peek_done(self, now):
        caught = self.peek["caught"]
        self.stop_peek()
        self.settle = now
        if caught:
            self.pleased(LOVE_CAUGHT, random.choice(CAUGHT_LINES), POUT)
        elif not self.muted and not self.focusing():
            self.say(random.choice(MISSED_LINES), LAUGHING)

    def show_head(self, area, name, rows):
        """Only the part on this screen, or she would slide over the next monitor too."""
        peek = self.peek
        side, x = peek["side"], peek["x"]
        height = min(self.peek_h, round(rows * self.zoom * PEEK_SIZE))
        if side:                                # lying: her chin is at the edge of the screen
            left, right = (area.left, area.left + height) if side < 0 else (area.right - height, area.right)
            top, tall = peek["y"], self.peek_w
            skip = self.peek_h - height if side < 0 else 0
        else:
            left, right = max(x, area.left), min(x + self.peek_w, area.right)
            top, tall, skip = area.bottom - height, height, left - x
        peek["seen"] = height > 0 and right > left
        if not peek["seen"]:                    # nothing to see: one empty pixel
            side, left, right, top, tall, skip = 0, area.left, area.left + 1, area.bottom - 1, 1, 0
        SelectObject(self.peek_dc, self.peek_bitmaps[name, side])
        show_bitmap(self.hwnd, self.peek_dc, left, top, right - left, tall, skip)

    def caught(self):
        """Clicked while she peeks. The first click only catches her."""
        now, peek, area = time.monotonic(), self.peek, self.work_area()
        self.last_attention = now
        if peek["part"] == "move" and peek["seen"]:
            peek["caught"] = True               # she grins where all of her can be seen
            peek["x"] = max(area.left, min(peek["x"], area.right - self.peek_w))
            self.peek_part("caught", now)
