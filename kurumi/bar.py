"""Her own bar: a vampire's dock with little coffins as buttons.

It comes out from behind the Windows taskbar and lifts her up, so she stands on it.
Bar only draws and hears the mouse; menu.py says what is on it (bar_page) and what
every button does (choose).
"""
import ctypes
import math
import time

from PIL import Image, ImageDraw

from . import bar_icons, brain
from .settings import BAR_GROW, BAR_SIZE, CLASS_NAME
from .win32 import (
    DefWindowProc, CreateCompatibleDC, CreateWindowEx, DeleteObject, GetCursorPos,
    GetForegroundWindow, GetModuleHandle, LoadCursor, RegisterClass, SelectObject,
    SetForegroundWindow, SetTimer, ShowWindow, WM_ACTIVATE, WM_CLOSE, WM_KEYDOWN, WM_LBUTTONUP,
    WM_RBUTTONUP, WM_TIMER, WNDCLASS, WNDPROC, WS_EX_LAYERED, WS_EX_TOOLWINDOW, WS_EX_TOPMOST,
    WS_POPUP, load_font, make_bitmap, put_picture, screen_scale, show_bitmap, w)

LIGHT, GOLD, RED = (233, 213, 255), (240, 196, 92), (150, 26, 54)
BODY_TOP, BODY_LOW, WING = (62, 20, 38), (34, 12, 26), (54, 32, 46)
HEART_ON, HEART_OFF = (255, 70, 110), (92, 26, 44)


def bar_scale():
    return screen_scale() * BAR_SIZE


class Bar:
    def __init__(self, pet, on_top):
        self.pet = pet
        self.wanted, self.pinned = False, False
        self.grown = 0.0                # 0 hidden, 1 completely out
        self.page, self.items, self.sizes = "main", [], []
        self.over = None                # the button under the mouse
        self.keyboard = False           # chosen with the arrow keys
        self.x = self.top = self.bottom = 0
        self.previous = None            # the window the user came from
        self.pictures, self.ground, self.shown = {}, None, None
        self.last = 0.0

        s = bar_scale()
        self.coffin = round(50 * s)
        self.step = round(47 * s)
        self.gap = round(15 * s)        # between the groups
        self.wing = round(46 * s)
        self.head = round(14 * s)       # room above, for wing tips and the bat
        self.lace = round(13 * s)
        self.ribbon = round(21 * s)
        self.height = self.lace + self.coffin + self.ribbon + round(9 * s)    # what she stands on
        self.font = load_font(round(12.5 * s), True)
        self.bat_x = self.bat_y = None

        self.wndproc = WNDPROC(self.on_message)     # keep a reference
        instance = GetModuleHandle(None)
        wc = WNDCLASS(lpfnWndProc=self.wndproc, hInstance=instance,
                      hCursor=LoadCursor(None, 32649), lpszClassName=CLASS_NAME + "Bar")
        RegisterClass(ctypes.byref(wc))
        self.hwnd = CreateWindowEx(
            WS_EX_LAYERED | WS_EX_TOOLWINDOW | (WS_EX_TOPMOST if on_top else 0),
            CLASS_NAME + "Bar", brain.NAME + "'s bar", WS_POPUP, 0, 0, 1, 1, pet.hwnd, None,
            instance, None)
        if not self.hwnd:
            raise ctypes.WinError(ctypes.get_last_error())
        self.dc, self.bitmap = CreateCompatibleDC(None), None

    # ---- opening and closing
    def open(self, middle, top, area, rises):
        """top: where her feet are. rises: out of the taskbar, otherwise it unrolls."""
        self.area, self.middle, self.top, self.rises = area, middle, top, rises
        self.wanted, self.last = True, time.monotonic()
        self.previous = GetForegroundWindow()
        self.over, self.keyboard, self.bat_x = None, False, None
        self.go_to_page("main")
        self.draw()
        ShowWindow(self.hwnd, 4)
        SetForegroundWindow(self.hwnd)
        SetTimer(self.hwnd, 1, 16, None)

    def close(self, at_once=False):
        if not self.wanted and not self.grown:
            return
        if self.wanted and GetForegroundWindow() == self.hwnd and self.previous:
            self.wanted = False         # first, because this also tells us we lost the keyboard
            SetForegroundWindow(self.previous)
        self.wanted = self.pinned = False
        if at_once:
            self.grown = 0.0
            ShowWindow(self.hwnd, 0)

    # ---- what is on it
    def go_to_page(self, page):
        self.page = page
        self.over = None
        self.refresh()
        self.sizes = [0.55] * len(self.items)       # they pop up

    def refresh(self):
        """Ask again what is on this page; options may have changed."""
        self.items = self.pet.bar_page(self.page)
        if len(self.sizes) != len(self.items):
            self.sizes = [1.0] * len(self.items)
        wide = sum(self.gap if i is None else self.step for i in self.items)
        inside = max(wide + self.gap, round(330 * bar_scale()))
        self.width = inside + 2 * self.wing
        self.size = self.width, self.head + self.height
        self.places, x = [], (self.width - wide) // 2
        for item in self.items:
            step = self.gap if item is None else self.step
            self.places.append(x + step // 2)
            x += step
        self.x = max(self.area.left, min(self.middle - self.width // 2, self.area.right - self.width))
        self.ground = self.shown = None

    def at(self, x, y):
        """The button at this place of the window, or None."""
        if not self.head <= y < self.head + self.lace + self.coffin:
            return None
        for n, place in enumerate(self.places):
            if self.items[n] and abs(x - place) <= self.step // 2:
                return n
        return None

    def use(self, n):
        item = self.items[n]
        self.sizes[n] = 0.75            # pressed
        if "page" in item:
            self.go_to_page(item["page"])
        elif item.get("command") is None:           # the padlock
            self.pinned = not self.pinned
            self.refresh()
        else:
            self.pet.choose_on_bar(item)
            if self.wanted:
                if self.page != "main" and not item.get("stay"):
                    self.go_to_page("main")
                else:
                    self.refresh()

    # ---- drawing
    def picture(self, item, size):
        key = item["icon"], bool(item.get("on")), size
        if key not in self.pictures:
            if len(self.pictures) > 400:
                self.pictures.clear()
            im = bar_icons.coffin(size, item.get("on"))
            inner = round(size * 0.52)
            icon = self.pet.snack_picture(item["snack"], 0, inner) if "snack" in item \
                else bar_icons.icon(item["icon"], inner)
            im.alpha_composite(icon, ((size - inner) // 2, round(size * 0.19)))
            self.pictures[key] = im
        return self.pictures[key]

    def make_ground(self):
        """The body with wings, lace and ribbon."""
        k = 3
        width, height = self.size
        u = k * bar_scale()
        W, H, top = width * k, height * k, self.head * k
        im = Image.new("RGBA", (W, H), LIGHT + (0,))
        d = ImageDraw.Draw(im)
        left, right = self.wing * k, W - self.wing * k

        def curve(a, b, bend):          # from a to b, hanging through towards bend
            return [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * bend[0] + t * t * b[0],
                     (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * bend[1] + t * t * b[1])
                    for t in [n / 12 for n in range(13)]]

        def wing(side):
            x = left if side < 0 else right
            at = lambda dx, dy: (x + side * dx * u, top + dy * u)
            tip, a, b, low = at(41, -9), at(36, 28), at(23, 52), at(8, 78)
            line = [at(-14, 6)] + curve(at(0, 8), tip, at(20, 12))
            line += curve(tip, a, at(27, 12)) + curve(a, b, at(22, 34)) + curve(b, low, at(9, 56))
            return line + [at(-14, 80)], [(at(-2, 10), p) for p in (tip, a, b)]

        body = (left - 4 * u, top + 2 * u, right + 4 * u, H + 30 * u)
        shapes = [wing(-1), wing(1)]
        for grow, colour in ((4, LIGHT), (2, (24, 8, 18))):         # both outlines
            for line, _ in shapes:
                d.line(line + line[:2], colour, round(2 * grow * u), "curve")
            d.rounded_rectangle((body[0] - grow * u, body[1] - grow * u, body[2] + grow * u, body[3]),
                                9 * u, colour)
        for line, bones in shapes:
            d.polygon(line, WING)
            for a, b in bones:
                d.line((a, b), (92, 56, 78), round(1.6 * u))
        mask = Image.new("L", (W, H))
        ImageDraw.Draw(mask).rounded_rectangle(body, 8 * u, 255)
        shade = Image.new("RGBA", (1, H))
        for y in range(H):
            t = max(0.0, (y - top) / (H - top))
            shade.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(BODY_TOP, BODY_LOW)) + (255,))
        im.paste(shade.resize((W, H)), (0, 0), mask)

        count = max(1, round((right - left) / (13 * u)))            # black lace, like her skirt
        r = (right - left) / count / 2
        for n in range(count):
            x, y = left + (2 * n + 1) * r, top + 5 * u
            d.ellipse((x - r, y - r, x + r, y + r), (20, 8, 16))
            d.ellipse((x - 1.5 * u, y + 1.4 * u, x + 1.5 * u, y + 4.4 * u), BODY_TOP)
        d.rectangle((left - 1 * u, top + 2.5 * u, right + 1 * u, top + 5 * u), (20, 8, 16))
        d.line((left, top + 2.4 * u, right, top + 2.4 * u), GOLD, round(1.6 * u))

        half, y0, y1 = min(155 * u, (right - left) / 2 - 6 * u), H - (21 + 4) * u, H - 4 * u
        for side in (-1, 1):            # the ribbon and its ends
            x = W / 2 + side * half
            d.polygon([(x - side * 14 * u, y0 + 4 * u), (x + side * 11 * u, y0 + 4 * u),
                       (x + side * 4 * u, (y0 + y1) / 2 + 3 * u), (x + side * 11 * u, y1 + 3 * u),
                       (x - side * 14 * u, y1 + 3 * u)], (92, 14, 34))
        d.rectangle((W / 2 - half, y0, W / 2 + half, y1), RED)
        for y in (y0 + 2 * u, y1 - 2 * u):
            d.line((W / 2 - half, y, W / 2 + half, y), (214, 120, 90), max(1, round(0.8 * u)))
        x = 0                           # thin lines between the groups
        for n, item in enumerate(self.items):
            if item is None:
                x = self.places[n] * k
                d.line((x, top + 22 * u, x, y0 - 8 * u), (120, 76, 60), round(1.4 * u))
        return im.resize(self.size, Image.Resampling.BOX)

    def write(self, im):
        """On the ribbon: the button under the mouse, or how she is."""
        d, s = ImageDraw.Draw(im), bar_scale()
        middle, y = self.width / 2, self.size[1] - round(14.5 * s)
        if self.over is not None:
            d.text((middle, y), self.items[self.over]["label"], (255, 244, 248), self.font, "mm")
            return
        name, rest = brain.NAME, self.pet.bar_status()
        hearts, step = self.pet.hearts(), 13 * s
        wide = self.font.getlength(name) + self.font.getlength(rest) + 5 * step + 18 * s
        x = middle - wide / 2
        d.text((x, y), name, (255, 226, 170), self.font, "lm")
        x += self.font.getlength(name) + 9 * s
        for n in range(5):
            key = "heart", n < hearts
            if key not in self.pictures:
                p = bar_icons.Pen(round(13 * s))
                p.heart(HEART_ON if n < hearts else HEART_OFF, 50, 52, 44, line=0)
                self.pictures[key] = p.done()
            im.alpha_composite(self.pictures[key], (round(x), round(y - 6 * s)))
            x += step
        d.text((x + 9 * s, y), rest, (255, 244, 248), self.font, "lm")

    def draw(self):
        now = time.monotonic()
        flap = round(math.sin(now * 13)) if self.bat_x is not None else 0
        sizes = tuple(round(self.coffin * v / 2) * 2 for v in self.sizes)
        bat = None if self.bat_x is None else (round(self.bat_x), round(self.bat_y), flap)
        ease = 1 - (1 - self.grown) ** 3
        visible = max(1, round(self.size[1] * ease))
        key = sizes, bat, self.over, visible, self.page, self.pet.bar_status()
        if key == self.shown:
            return
        if self.ground is None:
            self.ground = self.make_ground()
            bitmap, self.bits = make_bitmap(*self.size)
            SelectObject(self.dc, bitmap)
            if self.bitmap:
                DeleteObject(self.bitmap)
            self.bitmap = bitmap
        im = self.ground.copy()
        foot = self.head + self.lace + self.coffin
        for n, size in sorted(enumerate(sizes), key=lambda v: v[1]):        # big ones in front
            if self.items[n]:
                im.alpha_composite(self.picture(self.items[n], size),
                                   (self.places[n] - size // 2, foot - size))
        if bat:
            size = round(27 * bar_scale())
            if ("bat", flap) not in self.pictures:
                self.pictures["bat", flap] = bar_icons.bat(size, flap)
            im.alpha_composite(self.pictures["bat", flap],
                               (max(0, min(bat[0] - size // 2, self.width - size)), max(0, bat[1])))
        self.write(im)
        put_picture(self.bits, im.convert("RGBa"))
        y = self.top - self.head
        if self.rises:                  # out of the taskbar
            y += self.size[1] - visible
        if show_bitmap(self.hwnd, self.dc, self.x, y, self.width, visible):
            self.shown = key

    def tick(self):
        now = time.monotonic()
        dt, self.last = min(0.05, now - self.last), now
        self.grown = max(0.0, min(1.0, self.grown + (dt / BAR_GROW if self.wanted else -dt / BAR_GROW)))
        if not self.wanted and not self.grown:
            ShowWindow(self.hwnd, 0)
            SetTimer(self.hwnd, 1, 1000, None)
            return
        p = w.POINT()
        if self.wanted and GetCursorPos(ctypes.byref(p)):
            n = self.at(p.x - self.x, p.y - self.top + self.head)
            if n is not None or not self.keyboard:
                self.over, self.keyboard = n, False
        part = 1 - math.exp(-16 * dt)
        for n in range(len(self.sizes)):
            far = 9 if self.over is None else abs(n - self.over)
            want = 1.2 if far == 0 else 1.06 if far == 1 else 1.0
            self.sizes[n] += (want - self.sizes[n]) * part
        if self.over is None:
            self.bat_x = None
        else:                           # the bat flies to the button
            x = self.places[self.over] + self.coffin * 0.36
            if self.bat_x is None:
                self.bat_x, self.bat_y = x + self.coffin, 0.0
            self.bat_x += (x - self.bat_x) * (1 - math.exp(-9 * dt))
            self.bat_y = self.head * 0.25 + 3 * math.sin(now * 5)
        self.draw()

    # ---- messages from Windows
    def on_message(self, hwnd, msg, wparam, lparam):
        try:
            if msg == WM_TIMER:
                self.tick()
            elif msg == WM_LBUTTONUP and self.wanted:
                n = self.at(ctypes.c_short(lparam & 0xFFFF).value,
                            ctypes.c_short(lparam >> 16 & 0xFFFF).value)
                if n is not None:
                    self.use(n)
            elif msg == WM_RBUTTONUP or msg == WM_CLOSE:
                self.pet.close_bar()
            elif msg == WM_KEYDOWN and self.wanted:
                self.key(wparam)
            elif msg == WM_ACTIVATE and not wparam & 0xFFFF:
                self.pet.bar_left(lparam)
            else:
                return DefWindowProc(hwnd, msg, wparam, lparam)
            return 0
        except Exception:
            self.pet.broken()
            return 0

    def key(self, key):
        """Arrow keys, Enter, Backspace and Esc."""
        if key == 0x1B or key == 0x08:
            if self.page != "main":
                self.go_to_page("main")
            elif key == 0x1B:
                self.pet.close_bar()
        elif key in (0x25, 0x27):
            usable = [n for n, item in enumerate(self.items) if item]
            step = 1 if key == 0x27 else -1
            place = usable.index(self.over) + step if self.over in usable else 0
            self.over, self.keyboard = usable[place % len(usable)], True
        elif key == 0x0D and self.over is not None:
            self.use(self.over)
