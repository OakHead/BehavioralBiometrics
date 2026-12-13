"""Small, local vector artwork for the Windows UI. All sizes are in device pixels."""
from functools import lru_cache
import math
from pathlib import Path
import time
import tkinter as tk

from PIL import Image, ImageDraw, ImageTk


@lru_cache(maxsize=96)
def glyph(name, size, color, badge=None):
    """Paint at high resolution once, then reuse the raster across Tk windows."""
    scale = 5
    width = size * scale
    image = Image.new('RGBA', (width, width))
    brush = ImageDraw.Draw(image)
    if badge:
        brush.rounded_rectangle((0, 0, width-1, width-1), radius=width*.30, fill=badge)
    pad = width*.19 if badge else 0
    unit = (width-2*pad)/24
    stroke = max(1, round(unit*1.8))

    def pts(*numbers):
        return tuple(round(pad+value*unit) for value in numbers)

    def line(*coords):
        brush.line(pts(*coords), fill=color, width=stroke, joint='curve')
        for x, y in (coords[:2], coords[-2:]):
            dot(x, y, .86)

    def dot(x, y, radius=1.1):
        brush.ellipse(pts(x-radius, y-radius, x+radius, y+radius), fill=color)

    def box(x, y, w, h, r=2):
        brush.rounded_rectangle(pts(x, y, x+w, y+h), radius=unit*r, outline=color, width=stroke)

    if name == 'overview':
        for x, y in ((2, 2), (14, 2), (2, 14), (14, 14)):
            box(x, y, 8, 8, 1.8)
    elif name == 'training':
        line(2, 12, 7, 12, 10, 4, 14, 20, 17, 12, 22, 12)
    elif name == 'profile':
        box(8, 2, 8, 8, 4)
        line(4, 21, 4, 18, 5, 16, 8, 14, 16, 14, 19, 16, 20, 18, 20, 21)
    elif name == 'phone':
        box(5, 1, 14, 22, 3)
        line(10, 19, 14, 19)
    elif name == 'alerts':
        line(5, 10, 6, 6, 8, 4, 12, 3, 16, 4, 18, 6, 19, 10, 19, 13, 21, 17, 3, 17, 5, 13, 5, 10)
        line(10, 20, 11, 21, 13, 21, 14, 20)
    elif name == 'typing':
        box(1, 4, 22, 16, 3)
        for x in (6, 10, 14, 18):
            for y in (9, 12):
                dot(x, y, .92)
        line(8, 16, 16, 16)
    elif name == 'mouse':
        box(4.5, 1, 15, 22, 7.5)
        line(12, 6, 12, 10)
    elif name == 'hold':
        box(3, 4, 18, 18, 9)
        line(12, 9, 12, 13, 15, 15)
        line(10, 1.5, 14, 1.5)
    elif name == 'edge':
        box(1, 3, 22, 15)
        line(8, 22, 16, 22)
        line(12, 18, 12, 22)
        line(19, 7, 19, 14)
    elif name == 'maps':
        line(2, 5, 9, 2, 15, 5, 22, 2, 22, 19, 15, 22, 9, 19, 2, 22, 2, 5)
        line(9, 2, 9, 19)
        line(15, 5, 15, 22)
    elif name == 'settings':
        for y, x in ((6, 9), (12, 16), (18, 7)):
            line(2, y, x-2, y)
            line(x+2, y, 22, y)
            box(x-2, y-2, 4, 4, 2)
    elif name == 'history':
        brush.arc(pts(2, 2, 22, 22), 165, 465, fill=color, width=stroke)
        line(2.5, 4, 2.5, 10, 8, 10)
        line(12, 7, 12, 12, 15, 14)
    elif name == 'lock':
        box(4, 10, 16, 12, 2)
        brush.arc(pts(7, 1, 17, 13), 180, 360, fill=color, width=stroke)
        line(7, 7, 7, 10)
        line(17, 7, 17, 10)
        dot(12, 16, 1.6)
    return image.resize((size, size), Image.Resampling.LANCZOS)


def icon(parent, name, size, color, badge=None):
    photo = ImageTk.PhotoImage(glyph(name, size, color, badge), master=parent)
    widget = tk.Label(parent, image=photo, bg=parent['bg'], bd=0, padx=0, pady=0)
    widget.photo = photo
    return widget


@lru_cache(maxsize=6)
def shield_art(size):
    """Use the app's existing shield, including its transparent margins."""
    with Image.open(Path(__file__).with_name('assets')/'shield.png') as source:
        return source.convert('RGBA').resize((size, size), Image.Resampling.LANCZOS)


@lru_cache(maxsize=8)
def halo(size, background):
    width = size*2
    image = Image.new('RGB', (width, width), background)
    brush = ImageDraw.Draw(image, 'RGBA')
    for radius in range(size, 0, -1):
        opacity = int(100*(1-radius/size)**1.65)
        brush.ellipse((size-radius, size-radius, size+radius, size+radius),
                      fill=(134, 88, 215, opacity))
    for ratio, shade in ((.96, '#524269'), (.75, '#695087'), (.55, '#8064a5')):
        r = round(size*ratio)
        brush.ellipse((size-r, size-r, size+r, size+r), outline=shade, width=2)
    side = round(width*.47)
    mark = shield_art(side)
    image.paste(mark, ((width-side)//2, (width-side)//2), mark)
    return image


class Beacon(tk.Canvas):
    """A short reveal and orbit, with no timer when motion is off or the view is hidden."""
    def __init__(self, master, size, motion, startup=False):
        super().__init__(master, width=size, height=size, bg=master['bg'], bd=0, highlightthickness=0)
        self.size, self.motion, self.startup = size, motion, startup
        self.timer = None
        self.started = time.monotonic()
        self.track = halo(size, self['bg'])
        self.handle = self.create_image(size//2, size//2)
        self.bind('<Map>', self.resume)
        self.bind('<Unmap>', self.stop)
        self.bind('<Destroy>', self.stop)
        self.paint(1.0)

    def paint(self, elapsed):
        n = self.size
        phase = elapsed*(90 if self.startup else 28)
        layer = self.track.copy()
        draw = ImageDraw.Draw(layer)
        for ring, angle, color, length in ((.96, phase-33, '#c4a3ff', 68), (.75, 175-phase, '#79e2d3', 43)):
            r = round(n*ring)
            draw.arc((n-r, n-r, n+r, n+r), angle-length, angle, color, width=max(3, n//29))
            a = math.radians(angle)
            x, y = n+(r-1)*math.cos(a), n+(r-1)*math.sin(a)
            d = n*.055
            draw.ellipse((x-d, y-d, x+d, y+d), fill=color)
        fraction = 1-(1-min(1, elapsed/.4))**3
        side = round(n*(.82+.18*fraction))
        self.picture = ImageTk.PhotoImage(layer.resize((side, side), Image.Resampling.LANCZOS), master=self)
        self.itemconfigure(self.handle, image=self.picture)

    def resume(self, event=None):
        if self.motion and self.timer is None and self.winfo_viewable():
            self.paint(time.monotonic()-self.started)
            self.timer = self.after(32 if self.startup else 50, self.advance)

    def advance(self):
        self.timer = None
        self.resume()

    def stop(self, event=None):
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None
