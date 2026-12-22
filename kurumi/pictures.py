"""Loads her pictures and bends them: breathing, leaning, hair and eyes."""
import ctypes
import math
import os

from PIL import Image

from .libs import cv2, np
from .settings import (
    BREATH_AMOUNT, DANCE, FACES, GLASS, HERE, IRIS, LOOKS, SHARPNESS, SIDE, SIDES, STIFF_EYES,
    SWAY, WALK_LOWER)
from .win32 import DeleteObject, SelectObject, make_bitmap, put_picture, screen_scale


def smooth(start, end, v):
    t = np.clip((v - start) / (end - start), 0, 1)
    return t * t * (3 - 2 * t)


class Pictures:
    def load_pictures(self):
        look = LOOKS[self.look]
        for face in FACES + (tuple(DANCE.values()) if self.look == "body" else ()):
            with Image.open(os.path.join(HERE, look["folder"], face + ".png")) as im:
                # "RGBa" = colours already multiplied by alpha, as Windows wants
                self.sources[face] = im.convert("RGBA").crop(look["crop"]).convert("RGBa")
        if self.look == "body":                 # from the side, half as big
            crop = tuple(v // 2 for v in look["crop"])
            for n in range(SIDES):
                with Image.open(os.path.join(HERE, look["folder"], f"side_{n:02}.png")) as im:
                    im = im.convert("RGBA")
                other = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                for way, p in ((1, im), (-1, other)):
                    self.sources[SIDE[way][n]] = p.crop(crop).convert("RGBa")

    def measure(self):
        """Get everything ready for the current size."""
        look = LOOKS[self.look]
        left, top, right, bottom = look["crop"]
        self.h = round(look["sizes"][self.size] * screen_scale())
        self.w = round(self.h * (right - left) / (bottom - top))
        self.scale = self.h / (bottom - top)    # screen pixels per picture pixel
        self.zoom = self.scale * look["unit"]
        self.head = round(look["head"] * self.scale)
        self.face_x = round((look["face"][0] - left) * self.scale)
        self.face_y = round((look["face"][1] - top) * self.scale)
        self.scaled.clear()
        self.zzz_fonts = {}
        self.shown = None
        self.make_peek_pictures()
        self.make_sleep_pictures()

        bitmap, bits = make_bitmap(self.w, self.h)
        SelectObject(self.dc, bitmap)
        if self.bitmap:
            DeleteObject(self.bitmap)
        self.bitmap, self.bits = bitmap, bits
        if cv2:
            cv2.setNumThreads(1)        # more threads only cost extra CPU here
            self.make_bend_maps()

    def make_bend_maps(self):
        """For every pixel: how much it follows the head, the face and the hair."""
        buffer = (ctypes.c_ubyte * (self.w * self.h * 4)).from_address(self.bits.value)
        self.pixels = np.frombuffer(buffer, np.uint8).reshape(self.h, self.w, 4)
        k = SHARPNESS
        as_map = lambda a: (a * k).astype(np.float32)
        col, row = np.meshgrid(np.arange(self.w), np.arange(self.h))
        self.map_x, self.map_y = as_map(col), as_map(row)
        # The bending is smooth, so a coarse grid is enough and much faster.
        gw, gh = self.w // 6, self.h // 6
        col, row = np.meshgrid((np.arange(gw) + 0.5) * self.w / gw - 0.5,
                               (np.arange(gh) + 0.5) * self.h / gh - 0.5)
        left, top = LOOKS[self.look]["crop"][:2]
        x, y = left + col / self.scale, top + row / self.scale
        fx, fy = LOOKS[self.look]["face"]
        away = abs(x - fx)
        if self.look == "head":
            head = 1 - smooth(470, 680, y)      # the neck and the cut stay in place
            face = np.exp(-((x - fx) ** 2 + (y - fy) ** 2) / (2 * 190 ** 2)) * head
            hair = smooth(230, 400, away) * smooth(190, 560, y)
            wave = y / 150
        else:
            # Her body was made shorter (make_body_sprites.py): find the place in the
            # original drawing, which the numbers below are about.
            look = LOOKS["body"]
            ys = np.arange(1400)
            new = np.cumsum(1 - (1 - look["shorter"]) * smooth(440, 540, ys))
            y = np.interp(y, new, ys)
            away = away / (1 - (1 - look["narrower"]) * ((y - 480) / 120).clip(0, 1))
            # her body leans along a little, her feet stay in place
            head = 0.75 * (1 - smooth(389, 560, y)) + 0.25 * (1 - smooth(500, 1150, y))
            face = np.exp(-((x - fx) ** 2 + (y - fy) ** 2) / (2 * 129 ** 2)) * head
            # long hair down to her hands, a bit of skirt, but not her arms
            hair = smooth(156, 271, away) * smooth(194, 520, y)
            hair = hair * (1 - 0.7 * smooth(800, 880, y)) * (1 - smooth(930, 1000, y))
            along = ((y - 620) / 170).clip(0, 1)
            arm = np.exp(-((away - (110 + 90 * along)) / 45) ** 2) * smooth(540, 640, y)
            hair = hair * (1 - 0.85 * arm * (1 - smooth(800, 860, y)))
            wave = y / 130
        def bend(head, face, hair, wave):
            return (as_map((0.55 * head + 0.45 * face) * self.zoom),
                    as_map((0.5 * head + 0.5 * face) * self.zoom),
                    as_map(hair * np.sin(wave) * self.zoom),
                    as_map(hair * np.cos(wave) * self.zoom), as_map(hair * self.zoom))

        self.bends = {0: bend(head, face, hair, wave)}
        self.grow = as_map(self.h - row)
        if self.look == "body":                 # from the side: all her hair is behind her
            x, y = left + col / self.scale, top + row / self.scale
            head = 0.75 * (1 - smooth(440, 540, y)) + 0.25 * (1 - smooth(480, 880, y))
            for way in (1, -1):
                behind = 1 - smooth(215, 350, x if way == 1 else 848 - x)
                hair = behind * smooth(170, 520, y) * (1 - smooth(690, 740, y))
                self.bends[way] = bend(head, head, hair, y / 130)

        self.make_eye_maps()

    def make_eye_maps(self):
        """For both eyes: the part of the picture and how much every pixel there moves."""
        self.eyes, self.straight = [], {}
        k = self.scale * SHARPNESS              # sizes in the scaled pictures
        unit = k * LOOKS[self.look]["unit"]
        left, top = LOOKS[self.look]["crop"][:2]
        for ix, iy, gx, gy in LOOKS[self.look]["eyes"]:
            ix, gx, iy, gy = (ix - left) * k, (gx - left) * k, (iy - top) * k, (gy - top) * k
            r = GLASS * unit
            x0, y0, size = int(gx - r) - 1, int(gy - r) - 1, int(2 * r) + 4
            x, y = np.meshgrid(np.arange(size, dtype=np.float32), np.arange(size, dtype=np.float32))
            outside = np.hypot((x + x0 - ix) / IRIS[0], (y + y0 - iy) / IRIS[1])    # the iris
            outside = (outside - unit).clip(0, None) * IRIS[0]
            inside = (r - np.hypot(x + x0 - gx, y + y0 - gy)).clip(0, None)
            follow = inside / (inside + outside + 0.01) * unit
            self.eyes.append((x0, y0, size, x, y, follow.astype(np.float32)))

    def turn_eyes(self, face, eye_x, eye_y):
        """Move her eyes in the scaled picture."""
        if face in STIFF_EYES or face.startswith("side"):
            return
        im = self.scaled[face]
        lower = round(WALK_LOWER * self.scale * SHARPNESS) if face.startswith("walk") else 0
        for n, (x0, y0, size, x, y, follow) in enumerate(self.eyes):
            part = im[y0 + lower:y0 + lower + size, x0:x0 + size]
            if (face, n) not in self.straight:
                self.straight[face, n] = part.copy()
            part[:] = cv2.remap(self.straight[face, n], x - eye_x * follow, y - eye_y * follow,
                                cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def render(self, face, pose):
        """Draw her into the window's bitmap."""
        breath, lean_x, lean_y, sway, swing, eye_x, eye_y = pose
        if not cv2:
            put_picture(self.bits, self.sources[face].resize((self.w, self.h),
                                                             Image.Resampling.HAMMING))
            return
        if face not in self.scaled:
            size = round(self.w * SHARPNESS), round(self.h * SHARPNESS)
            im = np.asarray(self.sources[face].resize(size, Image.Resampling.LANCZOS))
            im = np.minimum(im, im[:, :, 3:])       # sharpening can overshoot at the edge
            self.scaled[face] = im[:, :, [2, 1, 0, 3]].copy()       # Windows wants BGRA
        self.turn_eyes(face, eye_x, eye_y)
        s, c = math.sin(sway) * SWAY, math.cos(sway) * SWAY
        side = 1 if face.startswith("side_right") else -1 if face.startswith("side") else 0
        follow_x, follow_y, hair_sin, hair_cos, hair_all = self.bends[side]
        x = c * hair_sin - s * hair_cos - swing * hair_all - lean_x * follow_x
        y = breath * BREATH_AMOUNT * self.grow - lean_y * follow_y
        x = cv2.add(self.map_x, cv2.resize(x.astype(np.float32), (self.w, self.h)))
        y = cv2.add(self.map_y, cv2.resize(y.astype(np.float32), (self.w, self.h)))
        cv2.remap(self.scaled[face], x, y, cv2.INTER_LINEAR, dst=self.pixels,
                  borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
