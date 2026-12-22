"""The plain right-click menu and what every choice does."""
import math
import os
import time

from . import brain, memory
from .settings import (
    FOCUS_CHOICES, HALF_OPEN, NERVOUS, POUT, SIZES_OFFERED, SIZE_NAMES, SNACKS, SURPRISED,
    TITLE)
from .win32 import (
    AppendMenu, CreatePopupMenu, DestroyMenu, MF_CHECKED, MF_POPUP, MF_SEPARATOR, MessageBox,
    PostMessage, SetForegroundWindow, TrackPopupMenu, WM_CLOSE)


CMD_TOP, CMD_CLOSE, CMD_MUTE, CMD_SAY, CMD_LOOK, CMD_HOP, CMD_CHAT, CMD_SIZE = 1, 2, 3, 4, 5, 6, 7, 10
CMD_SNACK, CMD_FOCUS, CMD_STOP_FOCUS = 20, 30, 40
CMD_VOICE, CMD_MEMORY, CMD_FORGET, CMD_PEEK = 50, 51, 52, 60
STAY = (CMD_HOP, CMD_VOICE, CMD_MUTE, CMD_TOP, CMD_LOOK, CMD_SAY)       # the bar stays open


class Menu:
    def menu(self, lparam):
        self.noticed()
        x, y = self.mouse_on_screen(lparam)
        menu, sizes = CreatePopupMenu(), CreatePopupMenu()
        snacks, focus = CreatePopupMenu(), CreatePopupMenu()
        for i, name in enumerate(SNACKS):
            AppendMenu(snacks, 0, CMD_SNACK + i, name)
        for i, minutes in enumerate(FOCUS_CHOICES):
            AppendMenu(focus, 0, CMD_FOCUS + i, f"{minutes} minutes")
        for i, name in enumerate(SIZE_NAMES):
            AppendMenu(sizes, MF_CHECKED if name == self.size else 0, CMD_SIZE + i, name)
        hearts = "\u2665" * self.hearts() + "\u2661" * (5 - self.hearts())
        AppendMenu(menu, 0x2, 0, f"{brain.NAME}  {hearts}")     # 0x2: only to look at
        AppendMenu(menu, MF_SEPARATOR, 0, None)
        AppendMenu(menu, 0, CMD_CHAT, "Chat with her...")
        AppendMenu(menu, MF_POPUP, snacks, "Give her a snack" + (" (hungry!)" if self.hungry() else ""))
        if self.focusing():
            left = math.ceil((self.focus_end - time.time()) / 60)
            AppendMenu(menu, 0, CMD_STOP_FOCUS, f"Stop focus timer ({left} min left)")
            DestroyMenu(focus)
        else:
            AppendMenu(menu, MF_POPUP, focus, "Focus timer")
        remembers = CreatePopupMenu()
        AppendMenu(remembers, 0, CMD_MEMORY, "Show and edit")
        AppendMenu(remembers, 0, CMD_FORGET, "Forget everything...")
        AppendMenu(menu, MF_POPUP, remembers, "What she remembers")
        AppendMenu(menu, MF_SEPARATOR, 0, None)
        if len(SIZES_OFFERED) > 1:
            AppendMenu(menu, MF_POPUP, sizes, "Size")
        else:
            DestroyMenu(sizes)
        AppendMenu(menu, MF_CHECKED if self.look == "body" else 0, CMD_LOOK, "Full body")
        if self.look == "body":
            AppendMenu(menu, MF_CHECKED if self.hopping else 0, CMD_HOP, "Walk around")
        AppendMenu(menu, MF_CHECKED if self.on_top else 0, CMD_TOP, "Always on top")
        AppendMenu(menu, MF_CHECKED if self.muted else 0, CMD_MUTE, "Mute bubbles")
        AppendMenu(menu, MF_CHECKED if self.speaking else 0, CMD_VOICE, "Speak aloud")
        AppendMenu(menu, 0, CMD_SAY, "Say something")
        if self.peek_bitmaps:
            AppendMenu(menu, 0, CMD_PEEK, "Peek at me")
        AppendMenu(menu, MF_SEPARATOR, 0, None)
        AppendMenu(menu, 0, CMD_CLOSE, "Close")
        self.menu_open = True
        SetForegroundWindow(self.hwnd)      # or the menu stays open on a click elsewhere
        choice = TrackPopupMenu(menu, 0x100 | 0x2, x, y, 0, self.hwnd, None)
        self.menu_open = False
        DestroyMenu(menu)
        self.choose(choice)

    def choose(self, choice):
        """Carry out a choice from the plain menu or from her bar."""
        if choice == CMD_CLOSE:
            PostMessage(self.hwnd, WM_CLOSE, 0, 0)
        elif choice == CMD_TOP:
            self.set_on_top(not self.on_top)
            self.save_state()
        elif choice == CMD_MUTE:
            self.muted = not self.muted
            if self.muted and not self.thinking:
                self.speech = None
            self.save_state()
        elif choice == CMD_CHAT:
            self.open_chat()
        elif choice == CMD_SAY and not self.thinking:
            self.say_something()
        elif choice == CMD_PEEK and not self.thinking:
            self.speech = None
            self.y = self.work_area().bottom - self.h
            self.start_peek(time.monotonic())
        elif choice == CMD_HOP:
            self.hopping = not self.hopping
            self.next_hop = time.monotonic() + 3
            self.save_state()
        elif choice == CMD_LOOK:
            self.resize(self.size, "head" if self.look == "body" else "body")
        elif choice == CMD_VOICE:
            self.speaking = not self.speaking       # not saved on purpose
            if not self.speaking:
                self.voice.close()
            elif not self.thinking:
                self.say(f"Ahem. I am {brain.NAME}. Listen well!", HALF_OPEN)
                if not self.voice.talking:
                    self.speaking = False
                    self.say("Windows has no voice for me here.", POUT)
        elif choice == CMD_MEMORY:
            self.show_memory()
        elif choice == CMD_FORGET:
            self.forget_all()
        elif choice == CMD_STOP_FOCUS:
            self.stop_focus()
            self.say("Giving up already? Fine, I was bored anyway.", POUT)
        elif CMD_FOCUS <= choice < CMD_STOP_FOCUS:
            minutes = FOCUS_CHOICES[choice - CMD_FOCUS]
            self.start_focus(minutes)
            self.say(f"{minutes} minutes. I'll be quiet. Now work!", HALF_OPEN)
        elif choice >= CMD_SNACK:
            self.feed(list(SNACKS)[choice - CMD_SNACK])
        elif choice >= CMD_SIZE:
            self.resize(SIZE_NAMES[choice - CMD_SIZE])

    # ---- her bar
    def open_bar(self):
        self.noticed()
        area = self.work_area()
        foot = self.y + self.h
        top = min(foot, area.bottom - self.bar.height)
        self.raised = foot - top
        self.y -= self.raised
        if self.raised:
            self.drop = time.monotonic(), -self.raised      # she goes up with it
        self.bar.open(self.x + self.w // 2, top, area, self.raised > 0)

    def close_bar(self, at_once=False):
        self.bar.close(at_once)
        if self.raised:
            self.y += self.raised
            if not at_once:
                self.drop = time.monotonic(), self.raised
            self.raised = 0

    def bar_left(self, to):
        """The user clicked on another window."""
        if self.bar.wanted and not self.bar.pinned and not self.is_mine(to):
            self.close_bar()

    def bar_status(self):
        count = self.chats_today().replace(" today", " chats")
        return ("hungry!  " if self.hungry() else "") + count

    def bar_page(self, page):
        """The buttons on this page. None is a gap."""
        def button(icon, label, command, **more):
            return {"icon": icon, "label": label, "command": command, **more}

        def switch(icon, label, command, on):
            return button(icon, f"{label}: {'on' if on else 'off'}", command, on=on)

        if page != "main":
            items = [{"icon": "back", "label": "Back", "page": "main"}, None]
            if page == "snack":
                items += [button(name, f"Give her: {name.lower()}", CMD_SNACK + n, snack=name, stay=True)
                          for n, name in enumerate(SNACKS)]
            elif page == "focus":
                items += [button(m, f"Focus for {m} minutes", CMD_FOCUS + n)
                          for n, m in enumerate(FOCUS_CHOICES)]
            else:
                items += [button("edit", "See and edit what she remembers", CMD_MEMORY),
                          button("forget", "Forget everything...", CMD_FORGET)]
            return items
        if self.focusing():
            left = math.ceil((self.focus_end - time.time()) / 60)
            focus = button("stop", f"Stop focus timer ({left} min left)", CMD_STOP_FOCUS)
        else:
            focus = {"icon": "focus", "label": "Focus timer", "page": "focus"}
        items = [button("chat", "Chat with her", CMD_CHAT),
                 {"icon": "Cookie", "snack": "Cookie", "label": "Give her a snack", "page": "snack"},
                 focus]
        if self.peek_bitmaps:
            items.append(button("peek", "Peek at me", CMD_PEEK))
        items += [button("say", "Say something", CMD_SAY),
                  {"icon": "book", "label": "What she remembers", "page": "memory"}, None]
        if self.look == "body":
            items.append(switch("walk", "Walk around", CMD_HOP, self.hopping))
        items += [switch("voice", "Speak aloud", CMD_VOICE, self.speaking),
                  switch("bubbles", "Speech bubbles", CMD_MUTE, not self.muted),
                  switch("crown", "Always on top", CMD_TOP, self.on_top),
                  switch("dress", "Full body", CMD_LOOK, self.look == "body"), None,
                  switch("lock", "Keep this bar open", None, self.bar.pinned),
                  button("moon", f"Good night, {brain.NAME} (close her)", CMD_CLOSE)]
        return items

    def choose_on_bar(self, item):
        command = item["command"]
        self.last_attention = time.monotonic()
        if command in (CMD_CHAT, CMD_PEEK, CMD_MEMORY, CMD_FORGET) or not (
                self.bar.pinned or command in STAY or item.get("stay")):
            self.close_bar()
        self.choose(command)

    def show_memory(self):
        try:
            if not os.path.exists(memory.FILE):
                memory.save([])
            os.startfile(memory.FILE)
        except OSError:
            self.say("I can't open my memory right now.", NERVOUS)

    def forget_all(self):
        self.menu_open = True           # keeps her still while the question is open
        sure = MessageBox(self.hwnd, f"Should {brain.NAME} forget everything about you?\n\n"
                          "This cannot be undone.", TITLE, 0x4 | 0x30 | 0x100)
        self.menu_open = False
        if sure != 6 or self.thinking:
            return
        try:
            memory.save([])
        except OSError:
            self.say("I could not forget it. Is the file open somewhere?", NERVOUS)
            return
        self.history = []
        self.say("Who are you again? Just kidding. But it's all gone.", SURPRISED)

    def resize(self, size, look=None):
        self.hop = self.fly = None
        middle, bottom = self.x + self.w // 2, self.y + self.h
        self.size = size
        if look and look != self.look:
            self.look = look
            self.load_pictures()
        self.measure()
        self.x, self.y = middle - self.w // 2, bottom - self.h
        self.keep_on_screen()
        self.save_state()
        self.tick()
