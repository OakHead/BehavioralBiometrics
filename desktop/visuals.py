"""Small, local vector artwork for the Windows UI. All sizes are in device pixels."""
from functools import lru_cache
import math
from locations import ASSETS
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
    """Original infinity animation. Stop all callbacks for hidden or static views."""
    def __init__(self, master, size, motion, startup=False):
        w, h = size, round(size*.62)
        super().__init__(master, width=w, height=h, bg=master['bg'], bd=0, highlightthickness=0)
        self.motion, self.startup, self.busy = motion, startup, startup
        self.timer = None
        self.started = time.monotonic()
        self.backdrop = Image.new('RGB', (w,h), self['bg'])
        self.handle = self.create_image(0, 0, anchor='nw')
        self.bind('<Map>', self.resume)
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
            self.stop()
            self.started = time.monotonic()
            self.resume()
            if self.timer is None:
                self.paint()

    def paint(self):
        animated = self.motion and (self.busy or getattr(self, 'active', False))
        elapsed = time.monotonic()-self.started
        phase = (elapsed/(1.65 if self.busy else 4.25)+.14)%1 if animated else .14
        self.picture = ImageTk.PhotoImage(infinity_frame(self.backdrop, phase), master=self)
        self.itemconfigure(self.handle, image=self.picture)

    def resume(self, event=None):
        if (self.motion and (self.busy or getattr(self, 'active', False))
                and self.timer is None and self.winfo_viewable()):
            self.paint()
            self.timer = self.after(30 if self.busy else 45, self.advance)

    def advance(self):
        self.timer = None
        self.resume()

    def stop(self, event=None):
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None
