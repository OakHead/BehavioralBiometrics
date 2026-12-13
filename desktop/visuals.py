"""Small, local vector artwork for the Windows UI. All sizes are in device pixels."""
from functools import lru_cache
import math
from locations import ASSETS
import time
import tkinter as tk

from PIL import Image, ImageDraw, ImageTk
import glass
from motion import Tween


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
    elif name == 'layers':
        line(2, 7, 12, 2, 22, 7, 12, 12, 2, 7)
        line(2, 12, 12, 17, 22, 12)
        line(2, 17, 12, 22, 22, 17)
    elif name == 'new':
        box(2, 2, 20, 20, 10)
        line(7, 12, 17, 12)
        line(12, 7, 12, 17)
    elif name == 'remove':
        line(3, 6, 21, 6)
        line(9, 6, 9, 3, 15, 3, 15, 6)
        line(5, 6, 6, 21, 18, 21, 19, 6)
        line(10, 10, 10, 17)
        line(14, 10, 14, 17)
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


class Symbol(glass.Canvas):
    """A single gesture when a title enters view or receives attention."""
    def __init__(self, parent, name, size, color, badge=None):
        super().__init__(parent, width=size+4, height=size+4)
        self.name = name
        self.size = size
        self.original = glyph(name, size, color, badge)
        self.photo = ImageTk.PhotoImage(self.original, master=self)
        self.center = size/2+2
        self.handle = self.create_image(self.center, self.center, image=self.photo)
        self.motion = Tween(self)
        self.in_view = False
        self.bind('<Enter>', lambda _: self.play())
        self.bind('<Unmap>', self._hide, add='+')

    def _hide(self, event):
        self.in_view = False
        self._draw(1.)

    def play(self, delay=0):
        if self.motion.timer is None:
            self.motion.play(.55 if self.name == 'alerts' else .42, self._draw, delay=delay)

    def _draw(self, t):
        if t == 1:
            self.itemconfigure(self.handle, image=self.photo)
            self.coords(self.handle, self.center, self.center)
            self.frame = None
            return
        pulse = math.sin(math.pi*t)
        angle = 0
        if self.name == 'alerts':
            angle = 24*math.sin(t*math.tau*2.4)*(1-t)**1.5
        elif self.name in ('history', 'hold', 'phone', 'maps', 'lock'):
            angle = 14*math.sin(t*math.tau)*pulse
        if angle:
            self.frame = ImageTk.PhotoImage(self.original.rotate(
                angle, resample=Image.Resampling.BICUBIC, expand=True), master=self)
            self.itemconfigure(self.handle, image=self.frame)
        lift = pulse * (1 if angle else max(2, self.size*.10))
        self.coords(self.handle, self.center, self.center-lift)


def icon(parent, name, size, color, badge=None):
    widget = Symbol(parent, name, size, color, badge)
    plane = glass.nearest(parent)
    surface = plane.canvas.master if plane else None
    if getattr(surface, 'interactive', False):
        surface.heading = widget
        parent.bind('<Enter>', lambda _: widget.play(), add='+')
        parent.winfo_toplevel().reveal_targets.append(widget)
    else:
        widget.bind('<Map>', lambda _: widget.play())
    return widget


@lru_cache(maxsize=6)
def shield_art(size):
    """Use the app's existing shield, including its transparent margins."""
    with Image.open(ASSETS/'shield.png') as source:
        return source.convert('RGBA').resize((size, size), Image.Resampling.LANCZOS)


@lru_cache(maxsize=12)
def infinity_points(width, height):
    # A continuous, arc-length sampled figure eight. The highlight moves at a
    # constant visual speed, including through the central crossing.
    turns = 360
    original = [(width*(.5+.421*math.sin(t)), height*(.5+.301*math.sin(2*t)))
                for t in (n*2*math.pi/turns for n in range(turns+1))]
    distances = [0.]
    for a, b in zip(original, original[1:]):
        distances.append(distances[-1]+math.dist(a, b))
    points = []
    i = 0
    for segment in range(161):
        distance = distances[-1]*segment/160
        while i < turns-1 and distances[i+1] < distance:
            i += 1
        fraction = (distance-distances[i])/(distances[i+1]-distances[i])
        points.append(tuple(round(a+(b-a)*fraction) for a, b in zip(original[i], original[i+1])))
    return points


def infinity_frame(background, phase):
    """Draw the complete ribbon and a bright, tapered tail over its crossing."""
    w, h = background.size
    zoom = 3
    width, height = w*zoom, h*zoom
    points = infinity_points(width, height)
    overlay = Image.new('RGBA', (width, height))
    brush = ImageDraw.Draw(overlay)
    thick = max(6, round(width*.083))
    brush.line(points, fill='#37114f', width=thick+zoom*2, joint='curve')
    brush.line(points, fill='#bb82ed', width=thick, joint='curve')
    # The rising strand passes under the falling one at the center.
    crossing = points[-13:-1] + points[:14]
    brush.line(crossing, fill='#5b2784', width=thick+zoom*4, joint='curve')
    brush.line(crossing, fill='#d5a4fa', width=thick, joint='curve')
    lead = phase*160
    for idx in range(160):
        age = (lead-idx)%160
        if age > 79:
            continue
        brightness = (1-age/80)**1.3
        shade = tuple(round(low+(high-low)*brightness) for low,high in
                      zip((187,130,237), (255,253,255)))
        brush.line(points[idx:idx+2], fill=shade, width=thick)
        cx, cy = points[idx]
        r = thick*.48
        brush.ellipse((cx-r,cy-r,cx+r,cy+r),fill=shade)
    index = int(lead)%160
    x,y = (a+(b-a)*(lead-int(lead)) for a,b in zip(points[index],points[index+1]))
    for radius, shade in ((thick*.55, '#fffaff'), (thick*.27, 'white')):
        brush.ellipse((x-radius,y-radius,x+radius,y+radius),fill=shade)
    result = background.copy()
    result.paste(overlay.resize((w,h), Image.Resampling.LANCZOS), (0,0),
                 overlay.getchannel('A').resize((w,h), Image.Resampling.LANCZOS))
    return result


class Beacon(tk.Canvas):
    """One sweep on entry, hover or a status change. Only startup repeats."""
    def __init__(self, master, size, motion, startup=False):
        w, h = size, round(size*.62)
        super().__init__(master, width=w, height=h, bg=master['bg'], bd=0, highlightthickness=0)
        self.motion, self.startup, self.busy = motion, startup, startup
        self.timer = None
        self.started = time.monotonic()
        self.backdrop = Image.new('RGB', (w,h), self['bg'])
        self.handle = self.create_image(0, 0, anchor='nw')
        self.bind('<Map>', self.play)
        self.bind('<Enter>', self.play)
        self.bind('<Unmap>', self.stop)
        self.bind('<Destroy>', self.stop)
        self.paint()

    def set_backdrop(self, image):
        self.backdrop = image
        self.paint()

    def set_mode(self, busy, active):
        changing = (self.busy, getattr(self, 'active', False)) != (busy, active)
        self.busy, self.active = busy, active
        if changing:
            self.play()

    def paint(self, phase=.14):
        self.picture = ImageTk.PhotoImage(infinity_frame(self.backdrop, phase), master=self)
        self.itemconfigure(self.handle, image=self.picture)

    def play(self, event=None):
        if self.motion and self.timer is None and self.winfo_viewable():
            self.started = time.monotonic()
            self.advance()

    def advance(self):
        self.timer = None
        t = (time.monotonic()-self.started)/(1.65 if self.startup else 1.18)
        if t >= 1 and not self.startup:
            self.paint()
            return
        progress = t if self.startup else t*t*(3-2*t)
        self.paint((.14+progress)%1)
        self.timer = self.after(25, self.advance)

    def stop(self, event=None):
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None
