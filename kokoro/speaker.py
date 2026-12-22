"""Speaks for her with Kokoro (github.com/thewh1teagle/kokoro-onnx). Started by voice.py.

Its own program, so that she keeps moving smoothly while it works. Reads one JSON order
per line: {"id": 3, "text": "..."} or {"id": 4} to be quiet. Writes one JSON line when
a sentence starts and when everything is said. Ends when she is closed.
"""
import ctypes
import io
import json
import os
import queue
import re
import sys
import threading
import time
import traceback
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "lib"))
VOICE = {"af_bella": 0.5, "jf_alpha": 0.5}      # which voices are mixed, and how much
SPEED, HIGHER = 0.88, 1.14      # higher = smaller and younger. It also speeds her up.
PAUSE = 0.15                    # seconds after each sentence

winmm = ctypes.WinDLL("winmm")
winmm.PlaySoundW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
ASYNC, NO_DEFAULT, MEMORY = 1, 2, 4
orders, sounds, changed = queue.Queue(), queue.Queue(), threading.Condition()
now_saying = 0


def tell(**what):
    out.write(json.dumps(what) + "\n")
    out.flush()


def play():
    while True:
        number, start, end, sound, seconds, last = sounds.get()
        with changed:           # a new order cannot come between these steps
            if number != now_saying:
                continue
            tell(id=number, start=start, end=end, seconds=seconds)
            if sound:
                winmm.PlaySoundW(sound, None, ASYNC | NO_DEFAULT | MEMORY)
            stopped = changed.wait_for(lambda: number != now_saying,
                                       seconds + (0 if last else PAUSE))
            if last and not stopped:
                tell(id=number, done=True)


def load():
    """Before anything waits for orders: Windows can freeze if libraries load meanwhile."""
    global np, k, style
    import numpy as np
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(HERE, "model", "kokoro-v1.0.onnx"),
               os.path.join(HERE, "model", "voices-v1.0.bin"))
    style = sum(k.get_voice_style(name) * part for name, part in VOICE.items())
    k.create("Hello there.", voice=style)       # the first one is always slow
    tell(ready=True)


def make():
    while True:
        number, text = orders.get()
        parts = list(re.finditer(r"\S.*?(?:[.!?]+(?=\s)|$)", text))
        for part in parts:
            if number != now_saying:
                break
            sound, seconds = None, 0.3
            if re.search(r"\w", part[0]):
                try:
                    a, rate = k.create(part[0], voice=style, speed=SPEED)
                    rate = round(rate * HIGHER)
                    f = io.BytesIO()
                    with wave.open(f, "wb") as w:
                        w.setnchannels(1)
                        w.setsampwidth(2)
                        w.setframerate(rate)
                        w.writeframes((np.clip(a * volume, -1, 1) * 32767).astype("<i2").tobytes())
                    sound, seconds = f.getvalue(), len(a) / rate
                except Exception:       # one strange sentence: show it without sound
                    complain()
            sounds.put((number, part.start(), part.end(), sound, seconds, part is parts[-1]))


def complain():
    with open(os.path.join(HERE, "speaker_error.log"), "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S\n") + traceback.format_exc() + "\n")


def safely(work):
    try:
        work()
    except Exception:
        complain()
        os._exit(1)             # she notices and uses the Windows voice


if __name__ == "__main__":
    volume = int(sys.argv[1]) / 100
    out, sys.stdout = sys.stdout, open(os.devnull, "w")     # only our own lines go to her
    safely(load)
    for work in (play, make):
        threading.Thread(target=safely, args=(work,), daemon=True).start()
    for line in sys.stdin:
        order = json.loads(line)
        with changed:
            now_saying = order["id"]
            winmm.PlaySoundW(None, None, 0)     # stop the sentence that is playing
            changed.notify_all()
        if order.get("text"):
            orders.put((order["id"], order["text"]))
    winmm.PlaySoundW(None, None, 0)
    os._exit(0)
