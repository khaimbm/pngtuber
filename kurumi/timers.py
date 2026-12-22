"""Focus timer, reminders, greetings and the battery."""
import ctypes
import random
import time

from .settings import (
    ALARM_SECONDS, BATTERY_LINE, BATTERY_LOW, BATTERY_OK, CHARGING_LINE, DANCE_SECONDS,
    FOCUS_DONE, GREETINGS, HALF_OPEN, LAUGHING, PANIC, READ_SECONDS, SURPRISED, TALK_EVERY)
from .win32 import GetPowerStatus, POWER, user_is_there


class Timers:
    def focusing(self):
        return time.time() < self.focus_end

    def start_focus(self, minutes):
        self.focus_end = time.time() + max(1, min(minutes, 8 * 60)) * 60
        self.hop, self.follow_until, self.dance_until = None, 0.0, 0.0
        self.save_state()

    def stop_focus(self):
        self.focus_end = 0
        self.save_state()

    def every_minute(self, now):
        """Things that only need a look now and then."""
        if self.focus_end and not self.focusing():
            if self.press or self.menu_open or self.thinking or self.alarm or self.fly:
                return
            late = time.time() - self.focus_end > 3600          # she was closed meanwhile
            self.stop_focus()
            if not late:
                self.last_attention = now
                self.say(FOCUS_DONE, LAUGHING, ALARM_SECONDS)
                self.alarm, self.dance_until = True, now + DANCE_SECONDS
            return
        if now < self.next_minute:
            return
        self.next_minute = now + 60
        if (self.peek or self.muted or self.speech or self.thinking or self.press or self.menu_open
                or self.chat.visible or self.fly or self.eating):
            self.next_minute = now + 5
            return
        power = POWER()
        if GetPowerStatus(ctypes.byref(power)) and power.percent <= 100 and not power.battery & 128:
            if power.plugged == 0 and power.percent <= BATTERY_LOW and not self.battery_warned:
                self.battery_warned = True
                self.special(BATTERY_LINE, PANIC, 10)
                return
            if self.battery_warned and power.plugged == 1:
                self.battery_warned = False
                self.special(CHARGING_LINE, HALF_OPEN)
                return
            if power.percent >= BATTERY_OK:
                self.battery_warned = False
        if self.focusing() or not user_is_there():
            return
        today, hour = time.strftime("%Y-%m-%d"), time.localtime().tm_hour
        for name, (start, end, lines) in GREETINGS.items():
            if start <= hour < end and f"{today} {name}" not in self.greeted:
                self.greeted = [g for g in self.greeted if g.startswith(today)] + [f"{today} {name}"]
                self.special(random.choice(lines), HALF_OPEN)
                self.save_state()
                return

    def special(self, text, mood, read_seconds=READ_SECONDS + 1):
        self.hop = None
        self.say(text, mood, read_seconds)
        self.next_talk = time.monotonic() + random.uniform(*TALK_EVERY)

    def remind(self, now):
        """Say a reminder when it is time, also after hiding or a restart."""
        if not self.reminders or time.time() < self.reminders[0][0] or self.thinking:
            return
        if self.hidden and now < self.hide_until:
            self.hide_until = 0.0               # she comes back for this
        if self.hidden or self.press or self.menu_open or self.alarm:
            return
        text = self.reminders.pop(0)[1]
        self.last_attention, self.next_talk = now, now + random.uniform(*TALK_EVERY)
        self.hop, self.follow_until, self.dance_until = None, 0.0, 0.0
        self.say("Hey! Your reminder: " + text, SURPRISED, ALARM_SECONDS)
        self.alarm = True
        area = self.work_area()
        self.go_to((area.left + area.right - self.w) / 2)
        self.save_state()
