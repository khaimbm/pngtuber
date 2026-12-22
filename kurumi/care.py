"""Headpats, affection and snacks."""
import random
import time

from .settings import (
    ANNOYED, ANNOYED_SECONDS, EAT_SECONDS, FULL_AFTER, FULL_LINES, HALF_OPEN, HEART_DOWN,
    HEART_SECONDS, HEART_UP, HUNGRY_AFTER, LAUGHING, LOVE_A_DAY, LOVE_PAT, LOVE_SNACK, OPEN,
    PAT_ENOUGH, PAT_LINES, PAT_REST, PAT_RUBS, PAT_SECONDS, PAT_TOO_LONG, PAT_WINDOW,
    REACTION_SECONDS, SMILE, SNACKS)


class Care:
    def rub(self, x, y):
        """The mouse moves over her without a button: is the user patting her head?"""
        now = time.monotonic()
        if (y > self.head * 0.62 or self.dragging or self.fly or self.menu_open
                or now < self.pat_rest or self.eating):
            self.rub_x = None
            return
        if self.rub_x is None:
            self.rub_x, self.rub_way = x, 0
            return
        way = 1 if x > self.rub_x else -1
        if way == self.rub_way:
            self.rub_x = x
        elif abs(x - self.rub_x) >= max(4, self.w * 0.08):      # the mouse turned around
            self.rub_x, self.rub_way = x, way
            self.rubs = [t for t in self.rubs if now - t < PAT_WINDOW] + [now]
        if len(self.rubs) <= PAT_RUBS or now - self.rubs[-1] > 0.1:
            return
        if now >= self.pat_until:               # a new pat
            self.pat_start = now
            if not self.alarm:
                self.noticed()
                self.grumpy_until = 0.0
            self.pleased(LOVE_PAT, random.choice(PAT_LINES), LAUGHING)
        self.pat_until, self.last_attention = now + PAT_SECONDS, now
        if now - self.pat_start > PAT_TOO_LONG:
            self.pat_until, self.pat_rest, self.rubs = 0.0, now + PAT_REST, []
            self.react(ANNOYED, ANNOYED_SECONDS)
            if not self.muted and not self.alarm and not self.thinking:
                self.say(random.choice(PAT_ENOUGH), ANNOYED)

    def hearts(self):
        return int(self.love // 20)

    def feel(self, points):
        """She likes the user more or less. A good day has a limit, so it takes some days."""
        before, today = self.hearts(), time.strftime("%Y-%m-%d")
        if self.love_day != today:
            self.love_day, self.love_today = today, 0
        if points > 0:
            self.hearts_until = time.monotonic() + HEART_SECONDS
            points = max(0, min(points, LOVE_A_DAY - self.love_today))
            self.love_today += points
        self.love = max(0, min(100, self.love + points))
        self.save_state()
        return self.hearts() - before

    def pleased(self, points, text, mood):
        """Say text, or something about her hearts when their number changed."""
        change = self.feel(points)
        if change:
            text = random.choice(HEART_UP if change > 0 else HEART_DOWN)
        if not self.muted and not self.alarm and not self.thinking and (change or not self.speech):
            self.say(text, mood)

    def hungry(self):
        return time.time() - self.fed > HUNGRY_AFTER

    def feed(self, snack):
        now = time.monotonic()
        if self.eating or self.thinking:
            return
        self.snacks = [t for t in self.snacks if now - t < 600]
        if len(self.snacks) >= FULL_AFTER:
            self.react(ANNOYED, 2.5)
            self.say(random.choice(FULL_LINES), ANNOYED)
            return
        self.snacks.append(now)
        self.hop, self.dance_until, self.idle = None, 0.0, None
        self.speech, self.eating, self.fed = None, (snack, now), time.time()
        self.save_state()

    def eat(self, now):
        snack, start = self.eating
        if now - start > EAT_SECONDS:
            self.eating = None
            self.react(LAUGHING, REACTION_SECONDS, jump=True)
            self.pleased(LOVE_SNACK, SNACKS[snack], LAUGHING)
            return LAUGHING
        return (OPEN, HALF_OPEN, SMILE, HALF_OPEN)[int((now - start) * 7) % 4]
