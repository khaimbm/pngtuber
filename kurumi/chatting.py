"""The chat with Google Gemini, and carrying out what it chose from the fixed list."""
import ctypes
import math
import os
import random
import threading
import time
import urllib.parse
from ctypes import wintypes as w

from . import brain, memory
from .log import log_error
from .settings import (
    ANNOYED, CHATS_PER_DAY, DANCE_SECONDS, FEELINGS, FOLLOW_SECONDS, HIDE_MINUTES, LAUGHING,
    LOVE_CHAT, MOOD_FACES, PLACES, POUT, REACTION_SECONDS, READ_SECONDS, REMIND_MAX, SEARCH,
    SLEEP_AFTER, SMILE, SURPRISED, TALK_EVERY)
from .win32 import GetCursorPos, PostMessage, WM_ANSWER


class Chatting:
    def open_chat(self):
        self.hop = None
        self.chat.redraw()
        self.chat.show(*self.beside())

    def beside(self):
        """Place for the chat box where it does not cover her or her bubble."""
        a = self.work_area()
        x = self.x - self.chat.w
        if x < a.left:
            x = min(self.x + self.w, a.right - self.chat.w)
        y = max(a.top, min(self.y + self.h - self.chat.h - 10, a.bottom - self.chat.h))
        return x, y

    def chats_today(self):
        count = self.chat_count if self.chat_day == time.strftime("%Y-%m-%d") else 0
        return f"{count} / {CHATS_PER_DAY} today"

    def ask(self, text):
        """Send a message to her brain. False while she is still thinking."""
        if self.thinking:
            return False
        now, today = time.monotonic(), time.strftime("%Y-%m-%d")
        self.last_attention, self.next_talk = now, now + random.uniform(*TALK_EVERY)
        if self.chat_day != today:
            self.chat_day, self.chat_count = today, 0
        if self.chat_count >= CHATS_PER_DAY:
            self.say(f"{CHATS_PER_DAY} messages today?! Obsessed with me much? Tomorrow!", POUT)
            return False
        self.chat_count += 1
        self.chat.redraw()
        self.save_state()
        history = (self.history + [("user", text)])[-brain.REMEMBER + 1:]
        if history[0][0] == "model":
            del history[0]
        self.thinking = True
        self.say("Hmm...")
        facts = "It is now " + time.strftime("%A %Y-%m-%d %H:%M") + "."
        for when, what in self.reminders:
            facts += time.strftime("\nReminder set for %a %H:%M: ", time.localtime(when)) + what

        if self.focusing():
            facts += f"\nFocus timer: {math.ceil((self.focus_end - time.time()) / 60)} minutes left."
        facts += "\nYou are hungry." if self.hungry() else "\nYou are not hungry."
        facts += f"\nYour affection for the user: {self.hearts()} of 5 hearts. You feel "
        facts += FEELINGS[self.hearts()] + "."
        known = memory.load()
        if known is None:
            facts += "\nYour memory file cannot be read now, so you cannot remember anything new."
        elif known:
            facts += "\nWhat you remember about the user:"
            facts += "".join(f"\n{n}. {fact}" for n, fact in enumerate(known, 1))
        else:
            facts += "\nYou remember nothing about the user yet."
        if known and len(known) >= memory.MOST:
            facts += "\nYour memory is full: forget a fact before you remember a new one."

        def work():                     # in the background, so that she keeps moving
            try:
                said = brain.ask(history, facts)
                said["forget"] = [known[n - 1] for n in said["forget"]
                                  if known and 0 < n <= len(known)]
                self.answer = (said, history + [("model", said["answer"])])
            except brain.BrainError as e:
                self.answer = ({"answer": str(e), "mood": "pout"}, None)
            except Exception:
                log_error()
                self.answer = ({"answer": "Ouch, something went wrong in my head.",
                                "mood": "nervous"}, None)
            PostMessage(self.hwnd, WM_ANSWER, 0, 0)

        threading.Thread(target=work, daemon=True).start()
        return True

    def got_answer(self):
        said, history = self.answer
        answer, mood = said["answer"], said["mood"]
        self.thinking = False
        if history:
            self.history = history
            if not memory.change(said["remember"], said["forget"]):
                answer = "I could not write that into my memory. Is it full or open somewhere?"
                mood = "nervous"
            self.feel(LOVE_CHAT)
        now = time.monotonic()
        self.last_attention, self.next_talk = now, now + random.uniform(*TALK_EVERY)
        self.say(answer, MOOD_FACES.get(mood, SMILE), READ_SECONDS + len(answer) / 40)
        self.act(said.get("action", "none"), said.get("minutes"), said.get("text", ""))

    def act(self, action, minutes, text):
        """Do what the user asked for in the chat. Only the things listed here."""
        now, area = time.monotonic(), self.work_area()
        if action == "none":
            return
        if action in PLACES or action in SEARCH:
            if action in SEARCH and not text:
                return
            try:
                os.startfile(PLACES[action] if action in PLACES
                             else SEARCH[action] + urllib.parse.quote_plus(text))
            except OSError:
                self.say("Hmph, Windows won't let me open that.", POUT)
        elif action == "remind":
            if not minutes:
                self.say("And when should I remind you?")
            elif len(self.reminders) >= REMIND_MAX:
                self.say("I already have too many reminders in my head!", ANNOYED)
            else:
                self.reminders.append([time.time() + min(minutes, 7 * 24 * 60) * 60,
                                       text or "you asked me to remind you"])
                self.reminders.sort()
                self.save_state()
        elif action == "cancel_reminders":
            self.reminders = []
            self.save_state()
        elif action == "focus":
            self.start_focus(minutes or 25)
        elif action == "stop_focus":
            self.stop_focus()
        elif action == "eat":                   # her answer already says what she thinks
            self.fed = time.time()
            self.save_state()
        elif action == "hide":
            # first let the user read what she says
            self.hide_from = now + self.talk_seconds() + (5 if self.speaking else 2)
            self.hide_until = self.hide_from + min(minutes or HIDE_MINUTES, 8 * 60) * 60
        else:                                   # moving: forget what she was doing
            self.hop, self.follow_until, self.dance_until = None, 0.0, 0.0
            if action == "go_left":
                self.go_to(area.left)
            elif action == "go_right":
                self.go_to(area.right - self.w)
            elif action == "go_middle":
                self.go_to((area.left + area.right - self.w) / 2)
            elif action == "come_here":
                p = w.POINT()
                if GetCursorPos(ctypes.byref(p)):
                    self.go_to(p.x - self.face_x)
            elif action == "follow_me":
                self.follow_until = now + FOLLOW_SECONDS
            elif action == "dance":
                self.dance_until = now + DANCE_SECONDS
            elif action in ("jump", "wake_up"):
                self.react(LAUGHING if action == "jump" else SURPRISED, REACTION_SECONDS, jump=True)
            elif action == "sleep":             # as soon as she has finished talking
                self.last_attention = now - SLEEP_AFTER - 1
