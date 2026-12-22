"""Walking and hopping along the taskbar, following the mouse, being thrown."""
import ctypes
import math
import random
import time
from ctypes import wintypes as w

from .settings import (
    AIR_SECONDS, ANNOYED, BOUNCE, CROUCH_SECONDS, GRAVITY, HEART_DOWN, HOPS, HOP_EVERY,
    HOP_HEIGHT, HOP_LENGTH, HURRY, HURRY_SPEED, LAND_SECONDS, LEAN_X, LOOK_SECONDS, LOVE_THROW,
    SIDE, SIDES, STEPS, STEP_LENGTH, STEP_SECONDS, THROW_LINES, THROW_MOST, THROW_SPEED,
    WALK_CHANCE, WALK_START)
from .win32 import GetCursorPos, screen_scale


class Walking:
    def maybe_hop(self, now, asleep):
        if self.hop or now < self.next_hop:
            return
        self.next_hop = now + random.uniform(*HOP_EVERY)
        area, p = self.work_area(), w.POINT()
        GetCursorPos(ctypes.byref(p))
        mouse_on_her = (self.x <= p.x < self.x + self.w and self.y <= p.y < self.y + self.h)
        if (not self.hopping or self.look != "body" or asleep or self.speech or self.press
                or self.menu_open or mouse_on_her or now < self.face_until
                or self.chat.visible or self.thinking
                or self.following(now) or now < self.dance_until or self.fly or self.eating
                or now < self.pat_until or self.focusing()
                or self.y + self.h != area.bottom):     # only when she stands on it
            return
        walk = random.random() < WALK_CHANCE
        length = round(self.w * (STEP_LENGTH if walk else HOP_LENGTH))
        room = {-1: (self.x - area.left) // length, 1: (area.right - self.w - self.x) // length}
        ways = [d for d in room if room[d] > 0]
        if ways:
            way = random.choice(ways)
            count = random.randint(*(STEPS if walk else HOPS))
            count = min(count, room[way])
            if walk:
                self.walk_to(self.x + way * count * length)
            else:
                self.hop = {"walk": False, "way": way, "left": count,
                            "start": now, "from": self.x, "length": length}

    def walk_to(self, x):
        """Start walking, or only change where she is going."""
        way = 1 if x > self.x else -1
        if self.hop and self.hop["walk"] and self.hop["way"] == way:
            self.hop["goal"] = x
        else:
            far = abs(x - self.x) / (self.w * STEP_LENGTH)
            self.hop = {"walk": True, "way": way, "goal": x, "x": float(self.x), "speed": 0.0,
                        "gone": 0.0, "hurry": HURRY_SPEED if far > HURRY else 1.0}

    def go_to(self, x):
        """Walk (or hop, without a body) so that her left side is at x."""
        self.close_bar()
        a = self.work_area()
        x = max(a.left, min(round(x), a.right - self.w))
        if self.y + self.h < a.bottom:          # she only walks on the taskbar
            self.drop = (time.monotonic(), a.bottom - self.h - self.y)
            self.y = a.bottom - self.h
        far = abs(x - self.x)
        if far < 3:
            return
        if self.look == "body":
            self.walk_to(x)
            return
        count = max(1, round(far / (self.w * HOP_LENGTH)))
        self.hop = {"walk": False, "way": 1 if x > self.x else -1, "left": count,
                    "start": time.monotonic(), "from": self.x, "length": far / count}

    def following(self, now):
        return now < self.follow_until

    def follow(self, now):
        """Keep close to the mouse."""
        walking = self.hop and self.hop["walk"]
        if (self.following(now) and (walking or not self.hop) and not self.press
                and not self.menu_open and not self.fly):
            p = w.POINT()
            if GetCursorPos(ctypes.byref(p)):
                far = p.x - self.x - self.face_x
                if abs(far) > self.w * (0.3 if walking else 0.8) and (
                        not walking or far * self.hop["way"] > 0):
                    self.go_to(p.x - self.face_x)

    def hop_along(self, now, dt):
        """Returns how high she is, how stretched she is and where she leans."""
        hop = self.hop
        want = (hop["way"] * LEAN_X * 0.7, 0)
        if hop["walk"]:
            most = self.w * STEP_LENGTH / STEP_SECONDS * hop["hurry"]
            faster = most / WALK_START
            left = max(0.0, (hop["goal"] - hop["x"]) * hop["way"])
            # slow down in time to stop at the right place
            speed = min(hop["speed"] + faster * dt, most, math.sqrt(2 * faster * left) + most * 0.12)
            step = min(left, speed * dt)
            hop["speed"], hop["gone"] = speed, hop["gone"] + step
            hop["x"] += hop["way"] * step
            self.x = round(hop["x"])
            if left - step < 0.5:
                self.x = round(hop["goal"])
                self.trip_done(now)
            return 0, 0.0, (hop["way"] * LEAN_X * 0.6 * speed / most, 0)
        t = now - hop["start"]
        air = max(0.0, min(1.0, (t - CROUCH_SECONDS) / AIR_SECONDS))
        self.x = hop["from"] + round(hop["way"] * hop["length"] * air)
        if t < CROUCH_SECONDS:
            return 0, -2.5 * math.sin(t / CROUCH_SECONDS * math.pi), want
        if air < 1:
            up = 4 * air * (1 - air)
            return round(up * HOP_HEIGHT * self.head), 1.2 * math.sin(air * math.pi), want
        t -= CROUCH_SECONDS + AIR_SECONDS
        if t < LAND_SECONDS:
            return 0, -3 * math.sin(t / LAND_SECONDS * math.pi), want
        self.trip_part_done(now)
        return 0, 0.0, want

    def walk_picture(self, now):
        """The picture depends on how far she got, so her feet do not slide."""
        steps = self.hop["gone"] / (self.w * STEP_LENGTH)
        return SIDE[self.hop["way"]][int(steps / 2 * SIDES) % SIDES]

    def trip_part_done(self, now):
        """One hop is finished."""
        hop = self.hop
        hop["left"] -= 1
        hop["start"], hop["from"] = now, self.x
        if not hop["left"]:
            self.trip_done(now)

    def trip_done(self, now):
        self.hop, self.settle = None, now
        if self.following(now):
            return
        self.look_until = now + LOOK_SECONDS
        if self.chat.visible:
            self.chat.move(*self.beside())
        self.save_state()

    def fly_along(self, dt):
        f, a, scale = self.fly, self.work_area(), screen_scale()
        f["vy"] += GRAVITY * scale * dt
        f["x"] += f["vx"] * dt
        f["y"] += f["vy"] * dt
        if f["x"] < a.left or f["x"] > a.right - self.w:
            f["x"] = max(a.left, min(f["x"], a.right - self.w))
            f["vx"] *= -BOUNCE
        if f["y"] < a.top and f["vy"] < 0:
            f["y"], f["vy"] = a.top, 0.0
        floor, landed = a.bottom - self.h, False
        if f["y"] >= floor:
            f["y"] = floor
            if f["vy"] > 700 * scale:
                f["vy"], f["vx"] = -BOUNCE * f["vy"], f["vx"] * 0.6
            else:
                landed = True
        self.x, self.y = round(f["x"]), round(f["y"])
        if landed:
            now = time.monotonic()
            self.fly, self.settle, self.last_attention = None, now, now
            self.react(ANNOYED, 2.5)
            if not self.muted and not self.thinking:
                self.say(random.choice(HEART_DOWN if self.thrown_heart else THROW_LINES), ANNOYED)
            self.save_state()

    def thrown(self):
        """Let go while moving fast: start flying."""
        now, scale = time.monotonic(), screen_scale()
        trail = [p for p in self.trail if now - p[0] < 0.12]
        if len(trail) < 2 or trail[-1][0] - trail[0][0] < 0.01:
            return False
        (t0, x0, y0), (t1, x1, y1) = trail[0], trail[-1]
        vx, vy = (x1 - x0) / (t1 - t0), (y1 - y0) / (t1 - t0)
        speed = math.hypot(vx, vy)
        if speed < THROW_SPEED * scale:
            return False
        part = min(1.0, THROW_MOST * scale / speed)
        self.fly = {"x": float(self.x), "y": float(self.y), "vx": vx * part, "vy": vy * part}
        self.thrown_heart = self.feel(LOVE_THROW) < 0
        return True
