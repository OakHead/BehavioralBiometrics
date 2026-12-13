"""The desktop backdrop and glass panes share one coordinate system.

Tk controls normally paint rectangular, solid backgrounds. Each canvas instead
shows the part of its nearest pane that lies under it. The only inputs to the
artwork are palette, size and position. Nothing reads the screen behind the app.
"""
from functools import lru_cache
import math
import tkinter as tk
import weakref

from PIL import Image, ImageDraw, ImageTk


@lru_cache(maxsize=1)
def falloff():
    return Image.radial_gradient('L').point([round(255*math.exp(-6*(i/255)**2)) for i in range(256)])


def glow(image, x, y, rx, ry, color, strength):
    w, h = max(1, round(rx*2)), max(1, round(ry*2))
    mask = falloff().point(lambda v: round(v*strength)).resize((w, h), Image.Resampling.BILINEAR)
    left, top = round(x-rx), round(y-ry)
    image.paste(color, (left, top, left+w, top+h), mask)


def backdrop(width, height, base, scale):
    """Diffuse pools of violet light continue uninterrupted across card gaps."""
    w, h = max(1, width//9), max(1, height//9)
    image = Image.new('RGB', (w, h), base)
    unit = scale / 9
    glow(image, .82*w, 235*unit, w*.62, 455*unit, '#652e9c', .63)
    glow(image, .12*w, 525*unit, w*.52, 520*unit, '#136370', .39)
    glow(image, .56*w, 805*unit, w*.59, 555*unit, '#892cc3', .61)
    if h > 950*unit:
        glow(image, .95*w, 1260*unit, w*.46, 650*unit, '#21608d', .43)
        glow(image, .08*w, 1510*unit, w*.65, 720*unit, '#812abf', .56)
    # Keep the very top seamless against the fixed header.
    ramp = Image.linear_gradient('L').resize((w, max(1, round(110*unit))))
    image.paste(base, (0, 0, *ramp.size), ramp.point(lambda v: 255-v))
    return image.resize((width, height), Image.Resampling.BILINEAR)


def material(background, tint=None):
    """A light wash, fine top reflection, and optional color from a metric."""
    w, h = background.size
    wash = Image.linear_gradient('L').resize((w, h)).point(lambda v: 20-v//28)
    image = background.copy()
    image.paste('#f0dcff', (0, 0, w, h), wash)
    if tint:
        glow(image, w*.98, h*.92, w, h*1.55, tint, .16)
    return image


@lru_cache(maxsize=24)
def corners(radius):
    diameter = radius*2
    mask = Image.new('L', (diameter*4, diameter*4))
    ImageDraw.Draw(mask).ellipse((0, 0, mask.width-1, mask.height-1), fill=255)
    return mask.resize((diameter, diameter), Image.Resampling.LANCZOS)


def mask_for(size, radius, inset):
    w, h = size
    radius = int(min(radius, (w-2*inset)//2, (h-2*inset)//2))
    mask = Image.new('L', size)
    if radius < 1:
        return mask
    mask.paste(255, (inset, inset, w-inset, h-inset))
    disk = corners(radius)
    for i, x in enumerate((inset, w-inset-radius)):
        for j, y in enumerate((inset, h-inset-radius)):
            mask.paste(disk.crop((i*radius, j*radius, (i+1)*radius, (j+1)*radius)), (x, y))
    return mask


def panel(ground, fill, radius, inset, light=0.):
    border = Image.blend(fill, Image.new('RGB', fill.size, '#eedaff'), .16+.26*light)
    result = Image.composite(border, ground, mask_for(fill.size, radius, inset))
    result.paste(fill, (0, 0), mask_for(fill.size, radius-1, inset+1))
    return result


class Plane:
    """Share one Tk image with all the labels, lines and controls on a pane."""
    def __init__(self, canvas):
        self.canvas = weakref.proxy(canvas)
        canvas.glass_plane = self
        self.art = self.photo = None
        self.item = canvas.create_image(0, 0, anchor='nw')
        canvas.tag_lower(self.item)
        self.clients = {}
        self.pending = None
        canvas.bind('<Map>', self.schedule, add='+')
        canvas.bind('<Destroy>', self._close, add='+')

    def _close(self, event):
        if self.pending is not None:
            self.canvas.after_cancel(self.pending)
            self.pending = None
        self.clients.clear()

    def show(self, art):
        self.art = art
        self.photo = ImageTk.PhotoImage(art, master=self.canvas)
        self.canvas.itemconfigure(self.item, image=self.photo)
        self.schedule()

    def schedule(self, event=None):
        if self.pending is None:
            self.pending = self.canvas.after_idle(self._update)

    def _update(self):
        self.pending = None
        # A nested frame can be temporarily unmapped while its requested
        # height settles. Its child widgets still need the updated image.
        if self.art is None:
            return
        left, top = self.canvas.winfo_rootx(), self.canvas.winfo_rooty()
        for widget, callback in tuple(self.clients.items()):
            if not widget.winfo_ismapped():
                continue
            x, y = widget.winfo_rootx()-left, widget.winfo_rooty()-top
            key = (str(self.photo), x, y, widget.winfo_width(), widget.winfo_height())
            if key != getattr(widget, '_glass_key', None):
                widget._glass_key = key
                callback(self, x, y)

    def watch(self, widget, callback):
        self.clients[widget] = callback
        widget.bind('<Map>', self.schedule, add='+')
        widget.bind('<Configure>', self.schedule, add='+')
        widget.bind('<Destroy>', lambda event: self.clients.pop(widget, None), add='+')


def nearest(parent):
    while parent is not None:
        if hasattr(parent, 'glass_plane'):
            return parent.glass_plane
        parent = parent.master
    return None


def follow(canvas):
    plane = nearest(canvas.master)
    if plane is None:
        return

    def changed(source, x, y):
        canvas.glass_offset = (-x, -y)
        canvas.glass_photo = source.photo
        paint(canvas)

    plane.watch(canvas, changed)


def paint(canvas):
    """Restore the shared glass after a plot or a custom control redraws."""
    if getattr(canvas, 'glass_photo', None) is not None:
        canvas.delete('glass_back')
        item = canvas.create_image(*canvas.glass_offset, anchor='nw', image=canvas.glass_photo, tags='glass_back')
        canvas.tag_lower(item)


class Canvas(tk.Canvas):
    def __init__(self, parent, **kw):
        super().__init__(parent, **dict(dict(width=1, height=1, bg=parent['bg'], bd=0, highlightthickness=0), **kw))
        follow(self)

    def clear(self):
        self.delete('all')
        paint(self)


class Page(tk.Canvas):
    def __init__(self, parent, color, scale):
        super().__init__(parent, bg=color, width=1, height=1, highlightthickness=0, bd=0)
        # Continue the same image across the unused viewport on shorter pages.
        self.base = parent.create_image(0, 0, anchor='nw')
        self.plane = Plane(self)
        self.scale = scale
        self.pending = None
        self.bind('<Configure>', self._resize)
        self.bind('<Map>', self._resize, add='+')
        self.bind('<Destroy>', self._cancel, add='+')

    def _cancel(self, event):
        if self.pending is not None:
            self.after_cancel(self.pending)
            self.pending = None

    def _resize(self, event):
        if self.pending is None:
            self.pending = self.after_idle(self._render)

    def _render(self):
        self.pending = None
        width = self.winfo_width()
        height = max(self.winfo_height(), self.master.winfo_height())
        art = self.plane.art
        if min(width, height) <= 1:
            return
        # A page swap usually changes only height. Reuse the same texture and
        # all unchanged panes instead of regenerating them during the slide.
        if art is None or art.width != width or art.height < height:
            height = max(round(1500*self.scale), height)
            self.plane.show(backdrop(width, height, self['bg'], self.scale))
            self.master.itemconfigure(self.base, image=self.plane.photo)
        else:
            self.plane.schedule()


class Text(Canvas):
    """A self-sizing, wrapping label with a transparent canvas background."""
    def __init__(self, parent, text, font, color, wraplength=0, anchor='w', justify='left', **kwargs):
        super().__init__(parent, **kwargs)
        self.wrap = wraplength
        self.variable = text if isinstance(text, tk.Variable) else None
        self.wording = self.create_text(0, 0, anchor='nw', fill=color, width=wraplength, font=font,
                                        justify=justify, text=self.variable.get() if self.variable else text)
        if self.variable:
            self.token = self.variable.trace_add('write', self._change)
            self.bind('<Destroy>', self._close, add='+')
        self._measure()

    def _close(self, event):
        self.variable.trace_remove('write', self.token)

    def _change(self, *args):
        value = self.variable.get()
        if value != self.itemcget(self.wording, 'text'):
            self.itemconfigure(self.wording, text=value)
            self._measure()

    def _measure(self):
        left, top, right, bottom = self.bbox(self.wording)
        super().configure(width=max(1, right-left), height=max(1, bottom-top))

    def wrap_to(self, width):
        if width != self.wrap:
            self.wrap = width
            self.itemconfigure(self.wording, width=width)
            self._measure()
