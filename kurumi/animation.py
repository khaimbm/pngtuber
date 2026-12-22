"""What she looks like right now. tick() runs many times a second."""
import ctypes
import math
import random
import time
from ctypes import wintypes as w

from .libs import cv2
from .settings import (
    ACTIVE_MS, BLINK, BLINK_EVERY, BLINK_SECONDS, BREATH_SECONDS, DANCE, DANCE_BEAT, EYE_REACH,
    EYE_SPEED, EYE_X, EYE_Y, HALF_OPEN, IDLE_EVERY, IDLE_MOVES, IDLE_MS, JUMP_HEIGHT,
    JUMP_SECONDS, LAUGHING, LEAN_REACH, LEAN_SPEED, LEAN_X, LEAN_Y, PANIC, POUT, POUT_AFTER,
    SETTLE_SECONDS, SLEEPY_AFTER, SLEEP_AFTER, SLEEP_MS, SMILE, SWAY_SECONDS, SWING_DAMPING,
    SWING_MAX, SWING_SPEED)
from .win32 import GetCursorPos, SetTimer, screen_scale


class Animation:
    def react(self, face, seconds, jump=False):
        now = time.monotonic()
        self.face, self.face_until = face, now + seconds
        if jump:
            self.jump_start = now
            if self.hair is not None:
                self.hair_speed += random.choice((-1, 1)) * 180     # shakes her hair

    def follow_mouse(self, dt, asleep, want=None, eyes=None):
        """Head leans towards the mouse, hair lags behind like a pendulum."""
        p = w.POINT()
        if want or asleep or GetCursorPos(ctypes.byref(p)):     # fails while the PC is locked
            reach = LEAN_REACH * screen_scale()
            want_x = math.tanh((p.x - self.x - self.face_x) / reach) * LEAN_X
            want_y = math.tanh((p.y - self.y - self.face_y) / reach) * LEAN_Y
            if asleep:                          # her head sinks slowly
                want_x, want_y = 8, LEAN_Y
            elif want:
                want_x, want_y = want
            part = 1 - math.exp(-(1.0 if asleep else LEAN_SPEED) * dt)
            self.lean_x += (want_x - self.lean_x) * part
            self.lean_y += (want_y - self.lean_y) * part

        if eyes:
            eye_x, eye_y = eyes
        elif time.monotonic() < self.look_until:
            eye_x = eye_y = 0.0
        else:
            GetCursorPos(ctypes.byref(p))
            reach = EYE_REACH * screen_scale()
            eye_x = math.tanh((p.x - self.x - self.face_x) / reach) * EYE_X
            eye_y = math.tanh((p.y - self.y - self.face_y) / reach) * EYE_Y
        part = 1 - math.exp(-EYE_SPEED * dt)
        self.eye_x += (eye_x - self.eye_x) * part
        self.eye_y += (eye_y - self.eye_y) * part

        root = self.x / self.zoom + self.lean_x
        if self.hair is None:
            self.hair, self.hair_speed = root, 0.0
        for _ in range(4):                      # small steps keep the spring calm
            pull = SWING_SPEED ** 2 * (root - self.hair)
            self.hair_speed += (pull - 2 * SWING_DAMPING * SWING_SPEED * self.hair_speed) * dt / 4
            self.hair += self.hair_speed * dt / 4
        self.hair = max(root - 2 * SWING_MAX, min(self.hair, root + 2 * SWING_MAX))
        return SWING_MAX * math.tanh((self.hair - root) / SWING_MAX)

    def tick(self):
        now = time.monotonic()
        passed = now - self.last_tick
        dt, self.last_tick = min(passed, 0.1), now
        if self.voice.poll():           # the Windows voice starts from the beginning
            self.speech_start = now
        if self.voice.talking and not self.speech:
            self.voice.stop()           # the bubble is gone: she was clicked, muted or is done
        self.remind(now)
        if self.hide_in_full_screen(now, passed):
            return
        self.every_minute(now)
        lift = 0
        if self.fly:
            self.fly_along(dt)
        if self.drop:
            t = (now - self.drop[0]) / 0.35
            lift = round(self.drop[1] * (1 - t * t)) if t < 1 else 0
            if t >= 1:
                self.drop = None
        if self.jump_start is not None:
            t = (now - self.jump_start) / JUMP_SECONDS
            if t >= 1:
                self.jump_start = None
            else:
                lift = round(4 * t * (1 - t) * JUMP_HEIGHT * self.head)

        ignored = now - self.last_attention
        self.maybe_peek(now, ignored)
        if self.peek:
            self.peek_along(now)
            return
        self.talk(now)
        asleep = ignored > SLEEP_AFTER and not self.speech and not self.dragging
        stretch, want, eyes, idle_face = 0.0, None, None, None
        self.follow(now)
        self.maybe_hop(now, asleep)
        lying = self.lying(now, asleep)
        if lying:
            self.lie(now, lying, lift)
            self.draw_overlay(now, asleep)
            return
        self.stand_up(now)
        if self.hop:
            up, stretch, want = self.hop_along(now, dt)
            lift += up
        elif now < self.dance_until:
            beat = now / DANCE_BEAT * math.pi
            lift += round(abs(math.sin(beat)) * 0.05 * self.head)
            want = (LEAN_X * math.sin(beat), 0)
        elif now < self.look_until:
            want = (0, 0)               # straight at you
        patted = now < self.pat_until
        if patted:
            want = (LEAN_X * 0.5 * math.sin(now * 7), LEAN_Y)
        else:
            idle = self.idle_move(now, asleep, ignored)
            if idle:
                want, eyes, stretch, idle_face = idle
        t = (now - self.settle) / SETTLE_SECONDS
        if 0 <= t < 1 and not self.hop:
            stretch -= 3.2 * (1 - t) * math.cos(t * 9)
        swing = 0.0
        pose = (0,) * 7
        if cv2:
            swing = self.follow_mouse(dt, asleep, want, eyes)
            self.breath += dt / BREATH_SECONDS * (0.6 if asleep else 1)
            breath = (1 - math.cos(self.breath * math.tau)) / 2
            breath = stretch if self.hop else breath + stretch
            if patted:
                breath = -1.5 + 0.7 * math.sin(now * 14)
            pose = (breath, self.lean_x, self.lean_y, now / SWAY_SECONDS * math.tau, swing,
                    self.eye_x, self.eye_y)
        if self.dragging or self.fly:
            face = PANIC
        elif patted:
            face = LAUGHING
        elif self.eating:
            face = self.eat(now)
        elif self.face and now < self.face_until:
            face = self.face
        elif self.hop and self.hop["walk"]:
            face = self.walk_picture(now)
        elif now < self.dance_until and self.look == "body":
            face = DANCE[1 if int(now / DANCE_BEAT) % 2 else -1]
        else:
            if self.face:
                self.face = None
                self.next_blink = now + random.uniform(*BLINK_EVERY)
            face = normal = self.mouth(now) or (
                POUT if ignored > POUT_AFTER or self.hearts() < 1 else HALF_OPEN if now < self.look_until else SMILE)
            sleepy = ignored > SLEEPY_AFTER and not self.speech
            if asleep:
                face = BLINK
            elif idle_face:
                face = idle_face
            elif now >= self.next_blink and normal in (SMILE, POUT):
                face = BLINK
                if now >= self.next_blink + BLINK_SECONDS * (6 if sleepy else 1):
                    face = normal
                    # sometimes she blinks twice
                    self.next_blink = now + (0.15 if random.random() < 0.15
                                             else random.uniform(*BLINK_EVERY))
        self.draw(face, pose, self.x, self.y - lift)
        self.draw_overlay(now, asleep)

        busy = (self.dragging or self.jump_start is not None or abs(swing) > 3 or self.hop
                or self.drop or now < self.dance_until or self.fly or patted
                or now - self.settle < SETTLE_SECONDS)
        ms = ACTIVE_MS if busy else SLEEP_MS if asleep else IDLE_MS
        if ms != self.timer_ms:
            SetTimer(self.hwnd, 1, ms, None)
            self.timer_ms = ms

    def idle_move(self, now, asleep, ignored):
        """Where she leans and looks, how stretched she is and her face, or None."""
        if (asleep or self.hop or self.speech or self.press or self.fly or self.eating
                or self.menu_open or self.chat.visible or self.thinking or now < self.look_until
                or now < self.dance_until or now < self.face_until or self.jump_start is not None):
            self.idle, self.next_idle = None, max(self.next_idle, now + 3)
            return None
        if not self.idle:
            if ignored > SLEEPY_AFTER:          # nodding off
                nod = max(0.0, math.sin(now * 0.9)) ** 3
                return ((6 * nod, LEAN_Y * 1.3 * nod), (0, EYE_Y * 0.7), 0.0,
                        BLINK if nod > 0.6 else None)
            if now < self.next_idle:
                return None
            self.idle = random.choice(list(IDLE_MOVES)), now, random.choice((-1, 1))
        name, start, side = self.idle
        t = (now - start) / IDLE_MOVES[name]
        if t >= 1:
            self.idle, self.next_idle = None, now + random.uniform(*IDLE_EVERY)
            return None
        wave = math.sin(t * math.pi)
        if name == "look":                      # first to one side, then to the other
            side = side if t < 0.5 else -side
            return (side * LEAN_X * 0.7, 0), (side * EYE_X, 0), 0.0, None
        if name == "rock":
            turn = math.sin(t * 3 * math.tau) * wave
            return (LEAN_X * 1.1 * turn, 0), (0, 0), 1.2 * abs(turn), None
        if name == "stretch":                   # tall with closed eyes, then relaxed
            return (0, -LEAN_Y * wave), (0, 0), 3.6 * wave ** 2, BLINK if 0.2 < t < 0.8 else None
        return (side * LEAN_X * wave, LEAN_Y * 0.6 * wave), None, 0.0, None     # tilt: curious
