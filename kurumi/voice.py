"""Her voice. Works offline.

Kokoro sounds human and runs as its own program (kokoro\\speaker.py, which also has the
settings of the voice). Without that folder, or when it fails, the speech that is built
into Windows takes over.
"""
import ctypes
import json
import os
import queue
import subprocess
import sys
import threading
import time
import uuid
from ctypes import wintypes as w
from xml.sax.saxutils import escape

PITCH = 8                       # Windows voice: -10 to 10, higher = younger
SPEED = 1                       # -10 to 10
VOLUME = 80                     # 0 to 100, for both voices
SPEAKER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kokoro", "speaker.py")
TOO_LONG = 25                   # seconds without a sign of life from Kokoro
ASYNC, PURGE, IS_XML = 1, 2, 8


class WindowsVoice:
    def __init__(self):
        self.me = None
        self.talking = False

    def call(self, place, types, *args):
        """Call one function of the Windows object ISpVoice by its place in the table."""
        table = ctypes.cast(self.me, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
        return ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *types)(table[place])(self.me, *args)

    def start(self):
        if self.me:
            return
        ole32 = ctypes.OleDLL("ole32")
        try:
            ole32.CoInitializeEx(None, 2)
        except OSError:
            pass                # already done in another way, also fine
        kind = uuid.UUID("96749377-3391-11D2-9EE3-00C04F797396").bytes_le
        want = uuid.UUID("6C44DF74-72B9-4992-A1EC-EF996E0422D4").bytes_le
        me = ctypes.c_void_p()
        ole32.CoCreateInstance(kind, None, 23, want, ctypes.byref(me))
        self.me = me
        self.call(30, (w.USHORT,), VOLUME)

    def say(self, text):
        """Start speaking and return at once. False if Windows cannot do it."""
        xml = (f'<voice optional="Gender=Female"><rate absspeed="{SPEED}">'
               f'<pitch absmiddle="{PITCH}">{escape(text)}</pitch></rate></voice>')
        try:
            self.start()
            self.call(20, (w.LPCWSTR, w.DWORD, ctypes.c_void_p), xml, ASYNC | PURGE | IS_XML, None)
        except OSError:
            return False
        self.talking = True
        return True

    def stop(self):
        self.talking = False
        if self.me:
            try:
                self.call(20, (w.LPCWSTR, w.DWORD, ctypes.c_void_p), None, ASYNC | PURGE, None)
            except OSError:
                pass


class Voice:
    """What pet.pyw uses. All of it is called from her own thread."""
    def __init__(self):
        self.windows = WindowsVoice()
        self.helper, self.news = None, None
        self.broken = not os.path.exists(SPEAKER)
        self.number = 0
        self.talking = False            # speaking, or just finished and the bubble is still up
        self.own = False                # it is Kokoro who speaks
        self.part = self.done = None    # start, end, when, seconds; when all was said
        self.text, self.sign = "", 0.0

    @property
    def waiting(self):
        return self.talking and self.own and not self.part

    def wake(self):
        """Start Kokoro, so that it is ready when she wants to say something."""
        if self.broken or self.helper:
            return
        try:
            self.helper = subprocess.Popen(
                [sys.executable, SPEAKER, str(VOLUME)], stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                creationflags=0x08000000 | 0x4000)      # no window; she goes first
        except OSError:
            self.broken = True
            return
        self.news = news = queue.Queue()

        def listen(pipe):
            for line in pipe:
                news.put(line)
            news.put(None)              # it has ended
        threading.Thread(target=listen, args=(self.helper.stdout,), daemon=True).start()

    def close(self):
        """Stop speaking and give the memory back."""
        self.stop()
        helper, self.helper = self.helper, None
        if helper:
            try:
                helper.stdin.close()    # then it ends by itself
            except OSError:
                pass

    def order(self, **what):
        try:
            self.helper.stdin.write(json.dumps(what) + "\n")
            self.helper.stdin.flush()
            return True
        except (OSError, ValueError):
            return False

    def say(self, text):
        text = " ".join(text.split())
        self.stop()
        self.wake()
        self.text, self.part, self.done = text, None, None
        self.number += 1
        self.own = bool(self.helper) and self.order(id=self.number, text=text)
        self.sign = time.monotonic()
        self.talking = self.own or self.windows.say(text)
        return self.talking

    def stop(self):
        if self.talking and self.own and self.helper:
            self.number += 1
            self.order(id=self.number)
        self.windows.stop()
        self.talking = False

    def poll(self):
        """Hear how Kokoro is doing. True if the Windows voice had to start instead."""
        failed = False
        while self.helper and not self.news.empty():
            line = self.news.get()
            if line is None:
                failed = True
                break
            news, now = json.loads(line), time.monotonic()
            if news.get("id") != self.number or not self.own:
                continue
            self.sign = now
            if news.get("done"):
                self.done = now
            else:
                self.part = news["start"], news["end"], now, news["seconds"]
                self.sign += news["seconds"]
        if self.talking and self.own and not self.done and time.monotonic() - self.sign > TOO_LONG:
            failed = True
        if not failed:
            return False
        self.broken = True              # until she is started again
        helper, self.helper = self.helper, None
        try:
            helper.kill()               # our own helper, which no longer answers
        except OSError:
            pass
        if not (self.talking and self.own) or self.done:
            return False
        self.own = False
        self.talking = self.windows.say(self.text)
        return True

    def letters(self, now):
        """How many letters she has said, or None if only Windows knows."""
        if not (self.talking and self.own):
            return None
        if self.done:
            return len(self.text)
        if not self.part:
            return 0
        start, end, when, seconds = self.part
        return start + int((end - start) * min(1, (now - when) / max(seconds, 0.1)))
