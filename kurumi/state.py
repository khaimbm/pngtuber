"""What she keeps in pet_state.json: her place, the menu choices, affection, reminders."""
import json
import time

from .settings import LOVE_START, SIZES_OFFERED, STATE_FILE


class State:
    def load_state(self):
        data = {}
        try:
            with open(STATE_FILE, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            pass
        if not isinstance(data, dict):
            data = {}
        size = data.get("size")
        self.size = size if size in SIZES_OFFERED else SIZES_OFFERED[0]
        self.on_top = data.get("always_on_top") is not False
        self.muted = data.get("muted") is True
        self.hopping = data.get("hop_around") is not False
        self.look = "head" if data.get("look") == "head" else "body"
        count = data.get("chats_today")
        self.chat_day = data.get("chat_day")
        self.chat_count = count if type(count) is int else 0
        number = lambda v, other: v if type(v) in (int, float) else other
        self.fed = min(number(data.get("fed"), time.time()), time.time())
        self.focus_end = number(data.get("focus_end"), 0)
        self.love = max(0, min(100, number(data.get("love"), LOVE_START)))
        self.love_day, self.love_today = data.get("love_day"), number(data.get("love_today"), 0)
        self.speaking = False           # always off at the start, the user turns it on each time
        greeted = data.get("greeted")
        self.greeted = [g for g in greeted if isinstance(g, str)] if isinstance(greeted, list) else []
        self.reminders = []             # [time, text], also kept when she is closed
        for r in data.get("reminders") if isinstance(data.get("reminders"), list) else []:
            if (isinstance(r, list) and len(r) == 2 and type(r[0]) in (int, float)
                    and isinstance(r[1], str)):
                self.reminders.append(r)
        x, y = data.get("x"), data.get("y")
        ok = all(type(v) is int and abs(v) < 100000 for v in (x, y))
        self.x, self.y = (x, y) if ok else (None, None)

    def save_state(self):
        data = {"x": self.x, "y": self.y + self.raised, "size": self.size, "always_on_top": self.on_top,
                "muted": self.muted, "look": self.look,
                "hop_around": self.hopping, "chat_day": self.chat_day,
                "chats_today": self.chat_count, "reminders": self.reminders,
                "fed": round(self.fed), "focus_end": round(self.focus_end), "greeted": self.greeted,
                "love": self.love, "love_day": self.love_day, "love_today": self.love_today}
        try:
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except OSError:
            pass                # she still works, she just forgets her place
