"""When she talks and how her mouth moves."""
import math
import random
import time

from .settings import (
    HALF_OPEN, HUNGRY_LINES, LETTERS_PER_SECOND, LINES_FILE, MOOD_LINE_CHANCE, MOUTHS, POUT,
    READ_SECONDS, SMILE, SULKY_LINES, SWEET_LINES, TALK_EVERY, VOICE_LETTERS)
from .win32 import screen_scale


def load_lines():
    try:
        with open(LINES_FILE, encoding="utf-8-sig") as f:
            lines = [line.strip() for line in f]
    except (OSError, ValueError):
        lines = []
    return [x for x in lines if x and not x.startswith("#")] or ["Drink water!"]


class Talking:
    def talk(self, now):
        """Start a bubble when it is time, end it when it has been read."""
        if (self.speech and not self.thinking
                and now > self.talk_end() + self.read_seconds):
            self.speech, self.alarm = None, False
        if now >= self.next_talk and not self.hop:
            self.next_talk = now + random.uniform(*TALK_EVERY)
            if not (self.muted or self.dragging or self.fly or self.eating or self.focusing()
                    or now < self.pat_until):
                if self.hungry():
                    self.say(random.choice(HUNGRY_LINES), POUT)
                else:
                    self.say_something()

    def talk_seconds(self):
        return len(self.speech or "") / self.letter_speed()

    def talk_end(self):
        """When she said the last letter. Far away while her own voice is still busy."""
        if self.voice.talking and self.voice.own:
            return self.voice.done or math.inf
        return self.speech_start + self.talk_seconds()

    def letter_speed(self):
        return VOICE_LETTERS if self.voice.talking else LETTERS_PER_SECOND

    def say_something(self):
        hearts = self.hearts()
        if (hearts >= 4 or hearts <= 1) and random.random() < MOOD_LINE_CHANCE:
            self.say(random.choice(SWEET_LINES if hearts >= 4 else SULKY_LINES),
                     HALF_OPEN if hearts >= 4 else POUT)
            return
        if not self.unsaid:             # every line once before any is repeated
            self.unsaid = random.sample(self.lines, len(self.lines))
        self.say(self.unsaid.pop())

    def say(self, text, mood=SMILE, read_seconds=READ_SECONDS):
        self.stop_peek()
        widest = 230 * screen_scale()
        rows = [""]
        for word in text.split():
            longer = (rows[-1] + " " + word).strip()
            if rows[-1] and self.text_font.getlength(longer) > widest:
                rows.append(word)
            else:
                rows[-1] = longer
        self.speech, self.speech_start = "\n".join(rows), time.monotonic()
        self.mood, self.read_seconds, self.alarm = mood, read_seconds, False
        if self.speaking and not self.thinking:
            self.voice.say(text)
        elif self.voice.talking:
            self.voice.stop()

    def letters(self, now):
        said = self.voice.letters(now)
        if said is None:
            said = int((now - self.speech_start) * self.letter_speed())
        return min(len(self.speech), said)

    def mouth(self, now):
        """Her face while she talks, or None when she is quiet."""
        if not self.speech:
            return None
        if self.voice.waiting:          # her voice is being made
            return SMILE
        n = self.letters(now)
        if n >= len(self.speech):
            return self.mood
        if self.speech[n] in " \n.,!?":
            return SMILE
        return MOUTHS[int((now - self.speech_start) * 9) % len(MOUTHS)]
