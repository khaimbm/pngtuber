"""Draws what is shown above her: bubble, snack, hearts and Zzz."""
import math

from PIL import Image, ImageDraw

from .settings import BUBBLE_FILL, BUBBLE_LINE, BUBBLE_TEXT, CHAT_RED, EAT_SECONDS
from .win32 import load_font, screen_scale


class Drawing:
    def draw_overlay(self, now, asleep):
        head_x, top = self.head_place()
        if self.eating:
            snack, start = self.eating
            bites = min(3, int((now - start) / EAT_SECONDS * 4))
            self.overlay.show((snack, self.head, bites), lambda: self.snack_picture(snack, bites),
                              self.x + self.face_x - round(self.head * 0.15),
                              self.y + self.face_y + round(self.head * 0.17))
        elif self.speech:
            self.draw_bubble(self.letters(now))
        elif asleep:
            step = int(now * 5) % 20
            self.overlay.show(("zzz", self.head, step), lambda: self.zzz_picture(step / 20),
                              head_x + round(self.head * 0.25),
                              top - round(self.head * 0.16))
        elif now < self.hearts_until or now < self.pat_until:
            step = int(now * 12) % 24
            self.overlay.show(("hearts", self.head, step),
                              lambda: self.zzz_picture(step / 24, "\u2665", CHAT_RED),
                              head_x + round(self.head * 0.2),
                              top - round(self.head * 0.16))
        else:
            self.overlay.hide()

    def draw_bubble(self, letters):
        scale = screen_scale()
        pad, tail = round(14 * scale), round(12 * scale)
        speech = self.speech
        if self.voice.waiting:
            speech, letters = "...", 3
        rows = speech.split("\n")
        width = round(max(self.text_font.getlength(r) for r in rows)) + 2 * pad
        height = len(rows) * self.line_height + 2 * pad + tail
        area = self.work_area()
        head, top = self.head_place()
        x = max(area.left, min(head - width // 2, area.right - width))
        y = top - height + round(self.head * 0.05)
        point = max(2 * tail, min(head - x, width - 2 * tail))      # where the tail is
        if y < area.top:                # no room above her: beside her, without a tail
            y, point = max(area.top, self.y), None
            x = self.x - width if self.x - width >= area.left else self.x + self.w
        key = (speech, letters, point)
        self.overlay.show(key, lambda: self.bubble_picture(rows, letters, width, height,
                                                           pad, tail, point), x, y)

    def bubble_picture(self, rows, letters, width, height, pad, tail, point):
        if self.shape_key != (width, height, point):
            k = 3                       # drawn bigger, then reduced: smooth edges
            im = Image.new("RGBA", (width * k, height * k), BUBBLE_LINE + (0,))
            d = ImageDraw.Draw(im)
            bottom = height - tail
            for inset, colour in ((0, BUBBLE_LINE), (round(tail / 7) + 1, BUBBLE_FILL)):
                i = inset * k
                d.rounded_rectangle((i, i, width * k - 1 - i, bottom * k - 1 - i),
                                    pad * k - i, fill=colour + (255,))
            if point is not None:
                i = (round(tail / 7) + 1) * k
                px, b, t = point * k, bottom * k, tail * k
                d.polygon([(px - t, b - i), (px + t, b - i), (px, b + t - 1)],
                          fill=BUBBLE_LINE + (255,))
                d.polygon([(px - t + i * 1.4, b - i - 1), (px + t - i * 1.4, b - i - 1),
                           (px, b + t - i * 1.6)], fill=BUBBLE_FILL + (255,))
            self.shape = im.resize((width, height), Image.Resampling.BOX)
            self.shape_key = (width, height, point)
        im = self.shape.copy()
        d = ImageDraw.Draw(im)
        for n, row in enumerate(rows):
            d.text((pad, pad + (n + 0.5) * self.line_height), row[:max(0, letters)],
                   font=self.text_font, fill=BUBBLE_TEXT + (255,), anchor="lm")
            letters -= len(row) + 1
        return im

    def snack_picture(self, snack, bites, size=None):
        """What she eats, getting smaller with every bite."""
        k, n = 4, size or max(12, round(self.head * 0.3))
        im = Image.new("RGBA", (n * k, n * k), BUBBLE_LINE + (0,))
        d, u = ImageDraw.Draw(im), n * k / 100
        line = (70, 35, 40, 255)

        def spot(x, y, r, colour):
            d.ellipse(((x - r) * u, (y - r) * u, (x + r) * u, (y + r) * u), fill=colour)

        def shape(points, colour):
            d.polygon([v * u for v in points], fill=colour)

        if snack == "Tomato juice":
            shape((20, 12, 80, 12, 72, 94, 28, 94), line)
            shape((27, 18, 73, 18, 66, 88, 34, 88), (250, 235, 240, 255))
            top = 26 + 17 * bites
            side = 27 + (top - 18) / 10
            shape((side, top, 100 - side, top, 66, 88, 34, 88), (205, 35, 45, 255))
        elif snack == "Strawberry":
            red = (220, 40, 60, 255)
            shape((9, 42, 12, 54, 50, 98, 88, 54, 91, 42), line)
            spot(32, 38, 24, line), spot(68, 38, 24, line)
            spot(32, 39, 18, red), spot(68, 39, 18, red)
            shape((15, 42, 18, 53, 50, 89, 82, 53, 85, 42), red)
            for x, y in ((34, 44), (52, 42), (68, 48), (44, 60), (58, 64)):
                spot(x, y, 3, (255, 225, 130, 255))
            shape((22, 14, 50, 22, 78, 14, 62, 32, 50, 40, 38, 32), (70, 150, 70, 255))
        else:
            spot(50, 50, 46, line), spot(50, 50, 40, (215, 155, 90, 255))
            for x, y in ((35, 34), (62, 30), (48, 54), (70, 58), (32, 66), (55, 76)):
                spot(x, y, 6, (90, 50, 40, 255))
        if snack != "Tomato juice":
            for x, y in ((80, 12), (88, 46), (62, 22))[:bites]:
                spot(x, y, 26, BUBBLE_LINE + (0,))
        return im.resize((n, n), Image.Resampling.BOX)

    def zzz_picture(self, t, letter="Z", colour=BUBBLE_FILL):
        """Three letters that rise, grow and fade."""
        width, height = round(self.head * 0.42), round(self.head * 0.5)
        im = Image.new("RGBA", (width, height), BUBBLE_FILL + (0,))
        for n in range(3):
            part = (t + n / 3) % 1
            size = max(8, round(self.head * (0.07 + 0.09 * part)))
            if size not in self.zzz_fonts:
                self.zzz_fonts[size] = load_font(size, bold=True)
            alpha = round(255 * min(1, part * 5, (1 - part) * 3))
            layer = Image.new("RGBA", im.size, BUBBLE_FILL + (0,))
            ImageDraw.Draw(layer).text(
                (width * (0.2 + 0.5 * part + 0.06 * math.sin(part * 9)),
                 height * (0.88 - 0.72 * part)), letter, font=self.zzz_fonts[size], anchor="mm",
                fill=colour + (alpha,), stroke_width=max(1, size // 9),
                stroke_fill=(BUBBLE_LINE if letter == "Z" else BUBBLE_FILL) + (alpha,))
            im.alpha_composite(layer)
        return im
