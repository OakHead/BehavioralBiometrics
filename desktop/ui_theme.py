"""Shared colors and rounded Tk controls. No additional packages are required."""
import ctypes
import math
import os
from locations import ASSETS
import tkinter as tk
from tkinter import ttk, font as tkfont

from PIL import Image, ImageTk
import glass
from motion import Tween
from visuals import glyph

# Match Windows scaling without allowing the rail to take over a compact screen.
def screen_scale():
    if os.name == 'nt':
        try:
            user = ctypes.windll.user32
            return min(2, max(1, user.GetDpiForSystem()/96),
                       max(1, user.GetSystemMetrics(0)/1024))
        except (AttributeError, OSError):
            pass
    return 1


SCALE = screen_scale()


def px(value):
    return round(value*SCALE)


def face(size, bold=False):
    return BODY_FONT, -px(size), 'bold' if bold else 'normal'


BG = '#100c19'
RAIL = '#191324'
PANEL = '#21172f'
FIELD = '#33283f'
BORDER = '#514261'
TEXT = '#fbf6ff'
MUTED = '#d0c5df'
ACCENT = '#79e2d3'
AMBER = '#ffd092'
RED = '#ff839e'
HERO = '#301747'
VIOLET = '#d3a2ff'
LAVENDER = '#f2dcff'
BLUE = '#a8b9ff'
TILE = '#281c37'
ACTIVE = '#49305f'
FONTS = ASSETS/'fonts'


def packaged_font(filename, family, fallback):
    path = FONTS/filename
    if os.name == 'nt' and path.is_file():
        register = ctypes.windll.gdi32.AddFontMemResourceEx
        register.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
        register.restype = ctypes.c_void_p
        data = path.read_bytes()
        font_count = ctypes.c_uint32()
        # GDI copies the bytes and makes the font private to this process.
        if register(ctypes.create_string_buffer(data), len(data), None, ctypes.byref(font_count)):
            return family
    return fallback


BODY_FONT = packaged_font('Inter-Regular.ttf', 'Inter', 'Segoe UI')
packaged_font('Inter-Bold.ttf', 'Inter', BODY_FONT)
TITLE_FONT = packaged_font('Inter-SemiBold.ttf', 'Inter SemiBold', 'Segoe UI Semibold')


def motion_enabled():
    if os.name != 'nt':
        return True
    enabled = ctypes.c_int(1)
    ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(enabled), 0)
    return bool(enabled.value)


MOTION = motion_enabled()


def blend(start, end, fraction):
    channels = (round(int(start[i:i+2], 16)*(1-fraction) + int(end[i:i+2], 16)*fraction)
                for i in (1, 3, 5))
    return '#{:02x}{:02x}{:02x}'.format(*channels)


def rounded(canvas, x1, y1, x2, y2, radius=14, **kwargs):
    radius = max(0, min(radius, (x2-x1)/2, (y2-y1)/2))
    points = [x1+radius, y1, x2-radius, y1, x2, y1, x2, y1+radius,
              x2, y2-radius, x2, y2, x2-radius, y2, x1+radius, y2,
              x1, y2, x1, y2-radius, x1, y1+radius, x1, y1]
    return canvas.create_polygon(points, smooth=True, splinesteps=24, **kwargs)


class Surface(tk.Frame):
    def __init__(self, parent, color=PANEL, radius=18, padding=20, border=BORDER, tint=None,
                 inset=False, **kwargs):
        super().__init__(parent, bg=parent.cget('bg'), **kwargs)
        self.color, self.radius, self.padding, self.border = color, radius, padding, border
        self.canvas = tk.Canvas(self, bg=self.cget('bg'), width=1, height=1, highlightthickness=0, bd=0)
        self.canvas.pack(fill='both', expand=True)
        self.ground = None
        self.source = glass.nearest(parent)
        self.interactive = self.source is not None and not inset and color != FIELD
        if self.source:
            self.source.watch(self, self._repaint)
        if self.interactive:
            self.tint = tint or (VIOLET if color == HERO else None)
            self.plane = glass.Plane(self.canvas)
            self.body = glass.Canvas(self.canvas, bg=color)
            self.pulse = Tween(self)
            self.inset = px(3)
            self.hovered = False
            self.heading = None
            self.bind('<Unmap>', self._reset, add='+')
        else:
            self.body = tk.Frame(self.canvas, bg=color)
        self.window = self.canvas.create_window(padding, padding, window=self.body, anchor='nw')
        self.body.bind('<Configure>', self._measure, add='+')
        self.canvas.bind('<Configure>', self._resize)
        self.after_idle(self._measure)

    def _measure(self, event=None):
        requested = self.body.winfo_reqheight()+2*self.padding
        if int(float(self.canvas.cget('height'))) != requested:
            self.canvas.configure(height=requested)

    def _resize(self, event=None):
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        self.canvas.itemconfigure(self.window, width=max(1, width-2*self.padding))
        if self.source is None:
            self.canvas.delete('surface')
            rounded(self.canvas, 1, 1, width-1, height-1, self.radius,
                    fill=self.color, outline=self.border, tags='surface')
            self.canvas.tag_lower('surface')
        elif event is None and self.ground is not None:
            self._paint_field()

    def _repaint(self, source, x, y):
        width, height = self.winfo_width(), self.winfo_height()
        if min(width, height) <= 1:
            return
        self.ground = source.art.crop((x, y, x+width, y+height))
        if self.interactive:
            self.fill = glass.material(self.ground, self.tint)
            self.plane.show(glass.panel(self.ground, self.fill, self.radius, self.inset))
            self.highlight = None
            if self.hovered:
                self._edge(1, .45)
        else:
            self._paint_field()

    def _paint_field(self):
        art = Image.new('RGB', self.ground.size, self.border)
        art.paste(self.color, (0, 0, *art.size), glass.mask_for(art.size, self.radius-1, 1))
        art = Image.composite(art, self.ground, glass.mask_for(art.size, self.radius, 0))
        self.picture = ImageTk.PhotoImage(art, master=self)
        self.canvas.delete('surface')
        self.canvas.create_image(0, 0, anchor='nw', image=self.picture, tags='surface')
        self.canvas.tag_lower('surface')

    def _edge(self, outset, light):
        # Animate only the outer edge. The content and neighboring cards stay put.
        if self.ground is None:
            return
        if not outset and not light:
            self.canvas.itemconfigure(self.plane.item, image=self.plane.photo)
            self.highlight = None
        else:
            art = glass.panel(self.ground, self.fill, self.radius, self.inset-outset, light)
            self.highlight = ImageTk.PhotoImage(art, master=self)
            self.canvas.itemconfigure(self.plane.item, image=self.highlight)

    def _reset(self, event):
        self.hovered = False
        self._edge(0, 0)

    def hover(self, entered):
        if not self.interactive or self.hovered == entered:
            return
        self.hovered = entered
        if entered and self.heading:
            self.heading.play()

        def draw(t):
            if entered:
                lift = math.sin(math.pi*t)**2
                self._edge(round(t+lift*(self.inset-.6)), .45*t + .66*lift)
            else:
                self._edge(round(1-t), .45*(1-t))
        self.pulse.play(.32 if entered else .12, draw)


class Button(tk.Canvas):
    def __init__(self, parent, text='', command=None, textvariable=None,
                 kind='secondary', width=None, height=39, nav_icon=None, **kwargs):
        self.font = tkfont.Font(root=parent, family=TITLE_FONT, size=-px(14))
        self.icon_cache = {}
        self.text, self.variable, self.command, self.kind = text, textvariable, command, kind
        self.state, self.hover, self.focused = 'normal', False, False
        self.hover_level, self.hover_timer = 0, None
        self.fixed_width, self.nav_icon = width, nav_icon
        self._trace = None
        super().__init__(parent, width=px(width or 160), height=px(height), bg=parent.cget('bg'),
                         bd=0, highlightthickness=0, takefocus=True, cursor='hand2', **kwargs)
        if not hasattr(parent, 'beacon'):
            glass.follow(self)
        if self.variable is not None:
            self._trace = self.variable.trace_add('write', self._changed)
        self.bind('<Configure>', self._draw, add='+')
        self.bind('<Enter>', lambda event: self._hover(True))
        self.bind('<Leave>', lambda event: self._hover(False))
        self.bind('<FocusIn>', lambda event: self._focus(True))
        self.bind('<FocusOut>', lambda event: self._focus(False))
        self.bind('<Button-1>', lambda event: self.invoke())
        self.bind('<Return>', self._key_invoke)
        self.bind('<space>', self._key_invoke)
        self.bind('<Destroy>', self._cleanup, add='+')
        self._changed()

    def _cleanup(self, event):
        if event.widget is not self:
            return
        if self.hover_timer is not None:
            self.after_cancel(self.hover_timer)
        if self.variable is not None and self._trace:
            self.variable.trace_remove('write', self._trace)
            self._trace = None

    def _changed(self, *args):
        text = self.variable.get() if self.variable is not None else self.text
        if self.fixed_width is None:
            super().configure(width=self.font.measure(text)+px(32))
        self._draw()

    def _hover(self, value):
        self.hover = value
        if self.hover_timer is not None:
            self.after_cancel(self.hover_timer)
        self._animate_hover()

    def _animate_hover(self):
        target = 6 if self.hover else 0
        if not getattr(self.winfo_toplevel(), 'guard_motion', MOTION):
            self.hover_level = target
        elif self.hover_level != target:
            self.hover_level += 1 if self.hover else -1
        self._draw()
        self.hover_timer = self.after(16, self._animate_hover) if self.hover_level != target else None

    def _focus(self, value):
        self.focused = value
        self._draw()

    def _draw(self, event=None):
        self.delete('all')
        glass.paint(self)
        if hasattr(self, 'underlay'):
            self.create_image(0, 0, anchor='nw', image=self.underlay)
        disabled = self.state == 'disabled'
        if self.kind == 'primary':
            if hasattr(self, 'underlay'):
                fill, highlight, foreground = '#f9efff', '#ffffff', '#461b64'
            else:
                fill, highlight, foreground = VIOLET, LAVENDER, '#251037'
        elif self.kind == 'danger':
            fill, highlight, foreground = '#412638', '#602f47', RED
        elif self.kind == 'selected':
            fill, highlight, foreground = ACTIVE, '#5b3b73', LAVENDER
        elif self.kind == 'quiet':
            fill, highlight, foreground = self['bg'], FIELD, LAVENDER
        elif self.nav_icon:
            fill, highlight, foreground = RAIL, FIELD, MUTED
        else:
            fill, highlight, foreground = FIELD, '#513861', TEXT
        fill = blend(fill, highlight, self.hover_level/6)
        if disabled:
            fill, foreground = (self['bg'] if self.kind == 'quiet' else '#2a2035'), '#a59ab9'
        width = self.winfo_width() if self.winfo_width() > 1 else int(self.cget('width'))
        height = self.winfo_height() if self.winfo_height() > 1 else int(self.cget('height'))
        quiet = self.kind == 'quiet' and (disabled or not self.hover_level)
        edge = '' if quiet or self.nav_icon or self.kind == 'primary' else blend(fill, TEXT, .13)
        if self.kind == 'selected':
            edge = blend(fill, VIOLET, .52)
        rounded(self, 1, 1, width-1, height-1, px(13), fill='' if quiet else fill,
                outline=VIOLET if self.focused and not disabled else edge,
                width=2 if self.focused and not disabled else 1)
        text = self.variable.get() if self.variable is not None else self.text
        if self.nav_icon:
            if foreground not in self.icon_cache:
                self.icon_cache[foreground] = ImageTk.PhotoImage(
                    glyph(self.nav_icon, px(19), foreground), master=self)
            self.create_image(px(21), height/2, image=self.icon_cache[foreground])
            if width > px(50):
                self.create_text(px(43), height/2, text=text, fill=foreground, font=self.font, anchor='w')
        else:
            self.create_text(width/2, height/2, text=text, fill=foreground, font=self.font)

    def configure(self, cnf=None, **kwargs):
        if cnf:
            kwargs.update(cnf)
        if kwargs and all(key in ('state','kind','text') and getattr(self,key) == value
                          for key,value in kwargs.items()):
            return
        if 'state' in kwargs:
            self.state = kwargs.pop('state')
            super().configure(takefocus=self.state != 'disabled', cursor='arrow' if self.state == 'disabled' else 'hand2')
        if 'text' in kwargs:
            self.text = kwargs.pop('text')
        if 'kind' in kwargs:
            self.kind = kwargs.pop('kind')
        if kwargs:
            super().configure(**kwargs)
        self._changed()

    config = configure

    def instate(self, states):
        return all((self.state == 'disabled') if state == 'disabled' else
                   (self.state != 'disabled') if state == '!disabled' else False for state in states)

    def invoke(self):
        if self.state != 'disabled' and self.command:
            self.focus_set()
            return self.command()

    def _key_invoke(self, event):
        self.invoke()
        return 'break'


class Check(tk.Canvas):
    def __init__(self, parent, text, variable, command=None):
        super().__init__(parent, bg=parent.cget('bg'), bd=0, highlightthickness=0,
                         height=38, takefocus=True, cursor='hand2')
        if not hasattr(parent, 'beacon'):
            glass.follow(self)
        self.text, self.variable, self.command = text, variable, command
        self.font = tkfont.Font(root=parent, family=BODY_FONT, size=-px(13))
        self.focused = False
        self._trace = variable.trace_add('write', self._draw)
        self.bind('<Configure>', self._draw, add='+')
        self.bind('<Button-1>', self.toggle)
        self.bind('<space>', self.toggle)
        self.bind('<FocusIn>', lambda event: self._focus(True))
        self.bind('<FocusOut>', lambda event: self._focus(False))
        self.bind('<Destroy>', self._cleanup, add='+')

    def _cleanup(self, event):
        if event.widget is self and self._trace:
            self.variable.trace_remove('write', self._trace)
            self._trace = None

    def _focus(self, value):
        self.focused = value
        self._draw()

    def _draw(self, *args):
        self.delete('all')
        glass.paint(self)
        if hasattr(self, 'underlay'):
            self.create_image(0, 0, anchor='nw', image=self.underlay)
        selected = self.variable.get()
        rounded(self, 2, px(6), px(20), px(24), px(6), fill=ACCENT if selected else FIELD,
                outline=ACCENT if selected or self.focused else '#7a91ac', width=2)
        if selected:
            self.create_line(px(6), px(15), px(10), px(19), px(16), px(11), fill=BG, width=2.5, capstyle='round', joinstyle='round')
        item = self.create_text(px(29), px(6), anchor='nw', text=self.text,
                                fill='#f5e6ff' if hasattr(self, 'underlay') else MUTED, font=self.font,
                                width=max(115, self.winfo_width()-px(32)))
        bounds = self.bbox(item)
        height = max(px(30), bounds[3]+px(5)) if bounds else px(30)
        if int(self.cget('height')) != height:
            self.configure(height=height)

    def toggle(self, event=None):
        self.focus_set()
        self.variable.set(not self.variable.get())
        if self.command:
            self.command()
        return 'break'


class Progress(tk.Canvas):
    def __init__(self, parent, maximum=100, value=0):
        self.maximum, self.value = maximum, value
        self.picture_key = None
        super().__init__(parent, bg=parent.cget('bg'), height=px(12), bd=0, highlightthickness=0)
        glass.follow(self)
        self.bind('<Configure>', self._draw, add='+')

    def _draw(self, event=None):
        from ribbon import violet_gradient
        width, height = max(1, self.winfo_width()), px(12)
        filled = round(width*min(1, max(0, float(self.value)/max(1, float(self.maximum)))))
        if self.picture_key == (width, filled):
            return
        self.picture_key = (width, filled)
        self.delete('all')
        glass.paint(self)
        rounded(self, 0, 0, width, height, height//2, fill=FIELD, outline='')
        if filled:
            image = violet_gradient(filled, height, FIELD, height//2, stars=False)
            self.fill_image = ImageTk.PhotoImage(image, master=self)
            self.create_image(0, 0, image=self.fill_image, anchor='nw')

    def __getitem__(self, name):
        return getattr(self, name) if name in ('maximum', 'value') else super().__getitem__(name)

    def __setitem__(self, name, value):
        if name in ('maximum', 'value'):
            setattr(self, name, value)
            self._draw()
        else:
            super().__setitem__(name, value)


def field(parent, variable, kind='entry', **kwargs):
    """Rounded outline around a borderless native text, number or choice field."""
    shell = Surface(parent, color=FIELD, radius=11, padding=7, border=BORDER)
    if kind == 'combo':
        widget = ttk.Combobox(shell.body, textvariable=variable, font=face(14), **kwargs)
    elif kind == 'number':
        widget = ttk.Spinbox(shell.body, textvariable=variable, font=face(14), **kwargs)
    else:
        widget = tk.Entry(shell.body, textvariable=variable, bg=FIELD, fg=TEXT, insertbackground=ACCENT,
                          relief='flat', bd=0, highlightthickness=0, font=face(15), **kwargs)
    widget.pack(fill='x', expand=True)
    shell.canvas.configure(width=widget.winfo_reqwidth()+14, height=widget.winfo_reqheight()+14)
    widget.bind('<FocusIn>', lambda event: _field_focus(shell, True), add='+')
    widget.bind('<FocusOut>', lambda event: _field_focus(shell, False), add='+')
    return shell, widget


def _field_focus(shell, focused):
    shell.border = ACCENT if focused else BORDER
    shell._resize()


def configure(root):
    root.configure(bg=BG)
    root.guard_motion = MOTION
    for name in ('TkDefaultFont', 'TkTextFont', 'TkMenuFont', 'TkHeadingFont'):
        tkfont.nametofont(name, root=root).configure(family=TITLE_FONT if name == 'TkHeadingFont' else BODY_FONT, size=11)
    style = ttk.Style(root)
    style.theme_use('clam')
    for name in ('TCombobox', 'TSpinbox'):
        style.configure(name, fieldbackground=FIELD, background=FIELD, foreground=TEXT,
                        arrowcolor=MUTED, padding=(4, 3), borderwidth=0, relief='flat')
        style.map(name, fieldbackground=[('readonly', FIELD), ('disabled', FIELD)],
                  foreground=[('disabled', '#8193aa'), ('readonly', TEXT)],
                  selectbackground=[('readonly', FIELD)], selectforeground=[('readonly', TEXT)],
                  bordercolor=[('focus', FIELD), ('!focus', FIELD)],
                  lightcolor=[('focus', FIELD), ('!focus', FIELD)], darkcolor=[('focus', FIELD), ('!focus', FIELD)])
    style.configure('Enroll.Horizontal.TProgressbar', background=VIOLET, troughcolor=FIELD,
                    borderwidth=0, thickness=8)
    style.layout('Page.Vertical.TScrollbar', [
        ('Vertical.Scrollbar.trough', {'sticky': 'ns', 'children': [
            ('Vertical.Scrollbar.thumb', {'expand': True, 'sticky': 'nswe'})
        ]})
    ])
    style.configure('Page.Vertical.TScrollbar', background='#684d7f', troughcolor=BG,
                    darkcolor=FIELD, lightcolor=FIELD, bordercolor=BG, gripcount=0,
                    borderwidth=0, arrowsize=px(8), width=px(8))
    style.map('Page.Vertical.TScrollbar', background=[('disabled', BG), ('active', VIOLET)])
    root.option_add('*TCombobox*Listbox.font', face(14))
    root.option_add('*TCombobox*Listbox.background', FIELD)
    root.option_add('*TCombobox*Listbox.foreground', TEXT)
    root.option_add('*TCombobox*Listbox.selectBackground', ACTIVE)
