"""Asleep: she lies curled up, and is grumpy for a moment when she is woken."""
import ctypes
import math
import os
import time

from PIL import Image

from .libs import cv2, np
from .settings import (
    ACTIVE_MS, GRUMPY, GRUMPY_SECONDS, HERE, IDLE_MS, LIE_DOWN_SECONDS, SLEEP_MS, SLEEP_SIZE,
    SLEEPING)
from .win32 import (
    CreateCompatibleDC, DeleteObject, SelectObject, SetTimer, make_bitmap, put_picture, show_bitmap)

ROOM = 1.12                             # of the picture's height: she grows when breathing in


class Sleeping:
    def make_sleep_pictures(self):
        old, self.sleep_pictures = self.sleep_pictures, {}
        self.lies = None
        if self.look != "body":
            return
        for name in (SLEEPING, GRUMPY):
            try:
                with Image.open(os.path.join(HERE, "sprites_sleep", name + ".png")) as im:
                    k = self.scale * SLEEP_SIZE
                    size = round(im.width * k), round(im.height * k)
                    im = im.convert("RGBa").resize(size, Image.Resampling.BOX)
            except OSError:
                self.sleep_pictures = {}            # then she sleeps standing, as before
                return
            self.sleep_w, self.sleep_h = size[0], round(size[1] * ROOM)
            whole = Image.new("RGBa", (self.sleep_w, self.sleep_h))
            whole.paste(im, (0, self.sleep_h - size[1]))
            self.sleep_pictures[name] = whole
        if not self.sleep_dc:
            self.sleep_dc = CreateCompatibleDC(None)
        bitmap, self.sleep_bits = make_bitmap(self.sleep_w, self.sleep_h)
        SelectObject(self.sleep_dc, bitmap)
        if self.sleep_bitmap:
            DeleteObject(self.sleep_bitmap)
        self.sleep_bitmap = bitmap
        if cv2:
            x, y = np.meshgrid(np.arange(self.sleep_w, dtype=np.float32),
                               np.arange(self.sleep_h, dtype=np.float32))
            t = ((x / self.sleep_w - 0.35) / 0.3).clip(0, 1)
            # her body moves when she breathes, her head only a little
            self.sleep_maps = x, self.sleep_h - y, 0.25 + 0.75 * t * t * (3 - 2 * t)
            self.sleep_arrays = {n: np.asarray(im)[:, :, [2, 1, 0, 3]].copy()
                                 for n, im in self.sleep_pictures.items()}

    def lying(self, now, asleep):
        """The picture of her lying, or None when she stands."""
        if (not self.sleep_pictures or self.dragging or self.fly or self.eating or self.hop
                or self.speech and asleep or now < self.dance_until or now < self.pat_until):
            return None
        return SLEEPING if asleep else GRUMPY if now < self.grumpy_until else None

    def lie(self, now, name, lift):
        if not self.lies:
            self.lay_since = now
        self.lies = name
        t = (now - self.lay_since) / LIE_DOWN_SECONDS
        tall = 1 - 0.22 * (1 - t) * math.cos(t * 9) if t < 1 else 1.0
        if cv2:
            breath = 0.045 * (1 - math.cos(now / 4.6 * math.tau)) / 2
            x, up, body = self.sleep_maps
            y = self.sleep_h - up / (tall * (1 + breath * body))
            picture = cv2.remap(self.sleep_arrays[name], x, y.astype(np.float32), cv2.INTER_LINEAR,
                                borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
            self.sleep_bits_write(picture)
        else:
            put_picture(self.sleep_bits, self.sleep_pictures[name])
        show_bitmap(self.hwnd, self.sleep_dc, self.x + (self.w - self.sleep_w) // 2,
                    self.y + self.h - self.sleep_h - lift, self.sleep_w, self.sleep_h)
        self.shown = None
        ms = ACTIVE_MS if t < 1 or self.drop else SLEEP_MS if name == SLEEPING else IDLE_MS
        if ms != self.timer_ms:
            SetTimer(self.hwnd, 1, ms, None)
            self.timer_ms = ms

    def sleep_bits_write(self, picture):
        ctypes.memmove(self.sleep_bits, picture.tobytes(), picture.nbytes)

    def stand_up(self, now):
        if self.lies:
            self.lies, self.settle = None, now

    def head_place(self):
        """Middle of her face and the top of her, for what is shown above her."""
        if self.lies:
            return (self.x + (self.w - self.sleep_w) // 2 + round(self.sleep_w * 0.3),
                    self.y + self.h - round(self.sleep_h / ROOM))
        return self.x + self.face_x, self.y

    def was_woken(self):
        if self.lies == SLEEPING:
            self.grumpy_until = time.monotonic() + GRUMPY_SECONDS
