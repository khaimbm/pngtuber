"""The little pictures on her bar. Drawn by code, so they stay sharp at every size."""
import math

from PIL import Image, ImageDraw

from .win32 import load_font

CREAM, GOLD, RED = (255, 240, 246), (240, 196, 92), (216, 44, 84)
WINE, NIGHT, INK = (134, 24, 50), (58, 34, 48), (30, 12, 22)
COFFIN = ((31, 3), (69, 3), (93, 33), (70, 97), (30, 97), (7, 33))
K = 4                                   # drawn bigger, then reduced: smooth edges


class Pen:
    """Draws on a field of 100 by 100."""

    def __init__(self, size):
        self.size, self.u = size, size * K / 100
        self.im = Image.new("RGBA", (size * K, size * K), INK + (0,))
        self.d = ImageDraw.Draw(self.im)

    def at(self, points):
        return [(x * self.u, y * self.u) for x, y in points]

    def shape(self, colour, *points, line=5):
        """A filled shape with a dark outline and round corners."""
        p = self.at(points)
        if line:
            self.d.line(p + p[:2], INK, round(2 * line * self.u), "curve")
        self.d.polygon(p, colour)

    def oval(self, colour, x, y, rx, ry=None, line=5):
        ry = ry or rx
        for grow, c in ((line, INK), (0, colour)):
            self.d.ellipse(self.at(((x - rx - grow, y - ry - grow), (x + rx + grow, y + ry + grow))), c)

    def box(self, colour, left, top, right, bottom, r, line=5):
        for grow, c in ((line, INK), (0, colour)):
            self.d.rounded_rectangle(self.at(((left - grow, top - grow), (right + grow, bottom + grow))),
                                     (r + grow) * self.u, c)

    def stroke(self, colour, width, *points):
        self.d.line(self.at(points), colour, round(width * self.u), "curve")
        for x, y in points[:1] + points[-1:]:
            self.oval(colour, x, y, width / 2, line=0)

    def heart(self, colour, x, y, r, line=5):
        points = []
        for n in range(40):
            t = n / 40 * math.tau
            points.append((x + r * math.sin(t) ** 3, y - r / 16 * (
                13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))))
        self.shape(colour, *points, line=line)

    def text(self, colour, x, y, size, text):
        self.d.text((x * self.u, y * self.u), text, colour, load_font(round(size * self.u), True), "mm")

    def done(self):
        return self.im.resize((self.size, self.size), Image.Resampling.BOX)


def chat(p):
    p.shape(CREAM, (26, 66), (50, 66), (24, 90))
    p.box(CREAM, 10, 16, 90, 70, 22)
    p.shape(CREAM, (29, 62), (48, 62), (28, 82), line=0)
    p.heart(RED, 50, 43, 19, line=0)


def focus(p):
    p.shape(CREAM, (26, 18), (74, 18), (54, 50), (74, 82), (26, 82), (46, 50))
    p.shape(RED, (36, 30), (64, 30), (50, 50), line=0)
    p.shape(RED, (31, 80), (69, 80), (50, 62), line=0)
    p.stroke(RED, 4, (50, 48), (50, 70))
    for y in (13, 87):
        p.box(GOLD, 20, y - 5, 80, y + 5, 5)


def minutes(number):
    def draw(p):
        p.oval(GOLD, 50, 50, 43)
        p.oval(CREAM, 50, 50, 33, line=0)
        p.text(INK, 50, 49, 38, str(number))
    return draw


def stop(p):
    p.oval(RED, 50, 50, 42)
    p.box(CREAM, 34, 34, 66, 66, 5, line=0)


def peek(p):
    p.oval(CREAM, 50, 50, 42, 38)
    p.oval(WINE, 50, 50, 27, 31, line=3)
    points = [(50 + n * 0.42 * math.cos(n * 0.27), 50 + n * 0.5 * math.sin(n * 0.27)) for n in range(50)]
    p.stroke((255, 110, 130), 5, *points)


def say(p):
    p.oval(RED, 50, 50, 42, 32)
    p.oval((70, 8, 24), 50, 50, 31, 20, line=0)
    for x in (34, 66):
        p.shape(CREAM, (x - 8, 33), (x + 8, 33), (x, 57), line=0)
    p.oval((240, 120, 140), 50, 66, 15, 6, line=0)


def book(p):
    p.box(CREAM, 24, 14, 84, 88, 5)
    p.box(WINE, 16, 10, 76, 84, 7)
    p.box(INK, 24, 10, 28, 84, 0, line=0)
    p.heart(GOLD, 52, 46, 16, line=0)


def edit(p):
    p.box(CREAM, 14, 12, 70, 88, 6)
    for y in (30, 46, 62):
        p.stroke((190, 160, 180), 5, (26, y), (56, y))
    p.shape(GOLD, (80, 26), (92, 38), (58, 74), (46, 62))
    p.shape(RED, (46, 62), (58, 74), (42, 78), line=0)


def forget(p):                          # a ghost
    top = [(50 + 34 * math.cos(a), 44 - 32 * math.sin(a)) for a in
           [n / 16 * math.pi for n in range(17)]]
    p.shape(CREAM, *top, (16, 88), (28, 77), (39, 89), (50, 77), (61, 89), (72, 77), (84, 88))
    for x in (38, 62):
        p.oval(INK, x, 42, 6, 9, line=0)
    p.oval(RED, 50, 61, 6, 7, line=0)


def walk(p):                            # her boot
    p.shape((112, 70, 98), (34, 10), (66, 10), (64, 50), (88, 64), (90, 84), (30, 84))
    p.box(INK, 28, 80, 92, 90, 3, line=0)
    p.stroke(GOLD, 6, (35, 20), (64, 20))
    for y in (36, 50):
        p.stroke(CREAM, 4, (48, y), (62, y))


def voice(p):                           # a microphone
    p.stroke(INK, 18, (22, 42), (26, 60), (50, 71), (74, 60), (78, 42))
    p.stroke(GOLD, 8, (22, 42), (26, 60), (50, 71), (74, 60), (78, 42))
    p.box(GOLD, 46, 70, 54, 88, 2)
    p.box(GOLD, 32, 86, 68, 93, 3)
    p.box(RED, 35, 8, 65, 58, 15)
    for y in (24, 35):
        p.stroke(CREAM, 4, (42, y), (58, y))


def bubbles(p):
    p.shape(CREAM, (52, 66), (76, 66), (78, 90))
    p.box(CREAM, 10, 18, 90, 70, 22)
    p.shape(CREAM, (54, 62), (72, 62), (74, 80), line=0)
    for x in (30, 50, 70):
        p.oval(WINE, x, 44, 7, line=0)


def crown(p):
    p.shape(GOLD, (14, 80), (10, 30), (32, 52), (50, 16), (68, 52), (90, 30), (86, 80))
    for x, y in ((10, 27), (50, 14), (90, 27)):
        p.oval(RED, x, y, 6, line=3)
    p.oval(RED, 50, 66, 7, line=0)


def dress(p):
    p.shape((190, 34, 66), (38, 44), (62, 44), (90, 84), (10, 84))
    p.shape((112, 70, 98), (34, 14), (42, 20), (50, 24), (58, 20), (66, 14), (62, 46), (38, 46))
    for x in (18, 34, 50, 66, 82):
        p.oval(INK, x, 86, 8, 6, line=0)
    p.heart(RED, 50, 36, 8, line=0)


def lock(p):
    p.stroke(INK, 22, (32, 50), (32, 32), (40, 20), (60, 20), (68, 32), (68, 50))
    p.stroke(CREAM, 11, (32, 50), (32, 32), (40, 20), (60, 20), (68, 32), (68, 50))
    p.box(GOLD, 20, 46, 80, 90, 9)
    p.heart(INK, 50, 67, 12, line=0)


def moon(p):
    a = [(46 + 38 * math.cos(t), 50 + 38 * math.sin(t)) for t in [0.9 + n / 24 * 4.5 for n in range(25)]]
    b = [(62 + 29 * math.cos(t), 45 + 29 * math.sin(t)) for t in [5.05 - n / 24 * 3.95 for n in range(25)]]
    p.shape(GOLD, *a, *b)
    p.text(CREAM, 70, 46, 34, "z")


def back(p):
    p.stroke(INK, 24, (80, 50), (24, 50))
    p.stroke(INK, 24, (44, 26), (20, 50), (44, 74))
    p.stroke(GOLD, 13, (80, 50), (24, 50))
    p.stroke(GOLD, 13, (44, 26), (20, 50), (44, 74))


def icon(name, size):
    p = Pen(size)
    (minutes(name) if isinstance(name, int) else globals()[name])(p)
    return p.done()


def coffin(size, on):
    """The button itself. A gold rim and a warm inside when the option is on."""
    p = Pen(size)
    middle = lambda k: [(50 + (x - 50) * k, 50 + (y - 50) * k) for x, y in COFFIN]
    p.shape(GOLD if on else (124, 84, 104), *middle(0.92), line=4)
    p.shape((112, 26, 50) if on else (64, 40, 56), *middle(0.80), line=0)
    return p.done()


def bat(size, flap):
    """flap: -1 wings down, 1 wings up."""
    p = Pen(size)
    for s in (-1, 1):
        tip = 50 - 26 * flap
        p.shape((128, 88, 122), (50, 46), (50 + s * 22, 40 - 10 * flap), (50 + s * 46, tip),
                (50 + s * 34, 56 - 8 * flap), (50 + s * 22, 54), (50 + s * 12, 64), line=2)
    p.shape((128, 88, 122), (38, 40), (40, 24), (47, 36), (53, 36), (60, 24), (62, 40), (58, 66), (42, 66), line=2)
    for x in (45, 55):
        p.oval((255, 90, 110), x, 46, 3.4, line=0)
    return p.done()
