"""Display units and read-only charts for existing summary and profile samples."""
import math
from statistics import median
import tkinter as tk

import glass
from motion import Tween
from ui_theme import BG, MUTED, TEXT, TITLE_FONT, blend, face, px, rounded


def screen_width(layout):
    """Windows puts the origin on the main display, even with a screen to its left."""
    left, _, right, _ = layout.monitor_at(0, 0) or layout.monitors[0]
    return max(1, right-left)


def pace(speed, width):
    if speed is None:
        return '—'
    ratio = speed/width
    if 0 < ratio < .01:
        return '<0.01 screens/sec'
    value = f'{ratio:,.2f}'.rstrip('0').rstrip('.')
    return f'{value} {"screen" if value == "1" else "screens"}/sec'


def seconds(milliseconds):
    if milliseconds is None:
        return '—'
    if 0 < milliseconds < 10:
        return '<0.01 sec'
    return f'{milliseconds/1000:,.2f} sec'


def crossing(speed, width):
    if not speed:
        return 'Distance in screen widths'
    time = width/speed
    if time < .01:
        duration = '<0.01 sec'
    elif time < 1:
        duration = f'{time:.2f} sec'
    elif time < 60:
        duration = f'{time:.1f} sec'
    else:
        duration = f'{time/60:,.1f} min'
    return f'{duration} to cross one screen'


def compare_speed(value, typical):
    """Compare only with the median of this profile, independent of alert limits."""
    if not typical or typical < 0 or value < 0:
        return ''
    change = 100*(value/typical-1)
    if not math.isfinite(change):
        return ''
    if abs(change) < .5:
        return 'About your usual speed'
    direction = 'faster' if change > 0 else 'slower'
    return f'{abs(change):,.0f}% {direction} than usual'


def saved_series(profile):
    """Reproduce the existing gap-based fallback for profiles without rate samples."""
    keys, mouse = profile.get('keyboard', ()), profile.get('mouse', ())
    rates = profile.get('typing_speed_samples') or [1000/row[1] for row in keys if row[1] > 0]
    return (tuple(rates), tuple(row[0] for row in keys), tuple(row[0] for row in mouse),
            tuple(row[3] for row in mouse if len(row) > 3))


def format_metric(index, value, width):
    if value is None:
        return '—'
    if index == 0:
        return f'{value:.1f} keys/sec'
    if index == 1:
        return seconds(value)
    if index == 2:
        return pace(value, width)
    return f'{value:.1%}'


class Metric(glass.Canvas):
    """Number and compact trace. Break the line wherever no reading was available."""
    def __init__(self, parent, color):
        super().__init__(parent, height=px(35))
        self.color = color
        self.text = '—'
        self.samples = ()
        self.in_view = False
        self.motion = Tween(self)
        self.progress = 1.
        self.winfo_toplevel().reveal_targets.append(self)
        self.bind('<Configure>', self.draw, add='+')
        self.bind('<Unmap>', self.hide, add='+')

    def play(self, delay=0):
        if self.samples:
            self.motion.play(.34, self._animate, delay=delay)

    def _animate(self, t):
        self.progress = 1-(1-t)**2
        self.draw()

    def hide(self, event):
        self.in_view = False
        self.progress = 1.

    def display(self, text, samples):
        samples = tuple(samples)[-24:]
        if (self.text, self.samples) != (text, samples):
            self.text, self.samples = text, samples
            self.draw()

    def draw(self, event=None):
        self.delete('reading')
        w, h = self.winfo_width(), self.winfo_height()
        if w < 10:
            return
        value, _, unit = self.text.partition(' ')
        size = 23
        number = self.create_text(1, h/2, anchor='w', text=value, fill=self.color,
                                  font=(TITLE_FONT, -px(size)), tags='reading')
        suffix = self.create_text(0, 0, anchor='w', text=unit, fill=self.color,
                                  font=(TITLE_FONT, -px(13)), tags='reading')
        unit_width = self.bbox(suffix)[2]+px(5) if unit else 0
        while self.bbox(number)[2]+unit_width > w-px(49) and size > 16:
            size -= 1
            self.itemconfigure(number, font=(TITLE_FONT, -px(size)))
        self.coords(suffix, self.bbox(number)[2]+px(4), h/2+px((size-13)*.34))
        left = max(w-px(76), self.bbox(number)[2]+unit_width+px(10))
        right = w-px(4)
        if right-left < px(28):
            return
        values = [s for s in self.samples if s is not None]
        if not values:
            self.create_line(left, h/2, right, h/2, fill=blend(BG,self.color,.46),
                             width=px(1), dash=(2, 5), tags='reading')
            return
        low, high = min(values), max(values)
        spread = max(high-low, high*.22, .001)
        previous = last = None
        for i, value in enumerate(self.samples):
            if i > self.progress*len(self.samples):
                break
            if value is None:
                previous = None
                continue
            x = right-(len(self.samples)-1-i)*(right-left)/max(1, len(self.samples)-1)
            y = h/2 - (value-(high+low)/2)/spread*(h-px(14))
            if previous:
                self.create_line(*previous, x, y, width=px(1.6), capstyle='round',
                                 fill=self.color, tags=('reading','trace'))
            previous = last = x, y
        if last is None:
            return
        x, y = last
        r = px(2.4)
        self.create_oval(x-r, y-r, x+r, y+r, fill=self.color, outline='', tags=('reading','trace'))


class SpeedChart(glass.Canvas):
    """Recent stored samples, with a reference line for the whole profile."""
    limit = 30

    def __init__(self, parent, color, index):
        super().__init__(parent, height=px(122), takefocus=False)
        self.color, self.index = color, index
        self.values = ()
        self.selected = self.typical = None
        self.in_view = self.focused = False
        self.progress = 1.
        self.motion = Tween(self)
        self.bind('<Configure>', self.draw, add='+')
        self.bind('<Unmap>', self.hide, add='+')
        self.bind('<Motion>', self.point)
        self.bind('<Leave>', lambda _: self.select(None) if not self.focused else None)
        self.bind('<Button-1>', self.point)
        self.bind('<FocusIn>', lambda _: self.focus(True))
        self.bind('<FocusOut>', lambda _: self.focus(False))
        self.bind('<Left>', lambda _: self.step(-1))
        self.bind('<Right>', lambda _: self.step(1))
        self.winfo_toplevel().reveal_targets.append(self)

    def display(self, samples, width, exact=False):
        self.exact = exact
        self.values = tuple(samples[-self.limit:])
        self.typical = median(samples) if samples else None
        self.width = width
        self.selected = None
        self.configure(takefocus=bool(samples), cursor='hand2' if samples else 'arrow')
        self.draw()

    def hide(self, event):
        self.in_view = False
        self.progress = 1.
        self.selected = None

    def play(self, delay=0):
        if self.values:
            self.progress = 0.
            self.draw()
            self.motion.play(.38, self._animate, delay=delay)

    def _animate(self, t):
        self.progress = 1-(1-t)**3
        self.draw()

    def focus(self, active):
        self.focused = active
        if not active:
            self.select(None)
        elif self.values and self.selected is None:
            self.select(len(self.values)-1)

    def step(self, direction):
        if self.values:
            self.select((self.selected if self.selected is not None else len(self.values)-1)+direction)
        return 'break'

    def point(self, event):
        if self.values:
            if event.type == tk.EventType.ButtonPress:
                self.focus_set()
            self.select(math.floor((event.x-px(3))*len(self.values)/max(1, self.winfo_width()-px(6))))

    def select(self, index):
        index = max(0, min(index,len(self.values)-1)) if self.values and index is not None else None
        if self.selected != index:
            self.selected = index
            self.draw()

    def draw(self, event=None):
        self.delete('plot')
        w, h = self.winfo_width(), self.winfo_height()
        if w <= px(40):
            return
        left, right, bottom = px(3), w-px(3), h-px(24)
        y_caption = h-px(9)
        for y in (px(8), (bottom+px(8))/2, bottom):
            self.create_line(left, y, right, y, fill=blend(BG, self.color, .25), tags='plot')
        if not self.values:
            self.create_text(w/2, bottom/2, fill=MUTED, font=face(13), tags='plot',
                             text='Train to see your speed over time.')
            return
        slot = (right-left)/len(self.values)
        extent = max(*self.values, self.typical, .001)
        unit = (bottom-px(9))/extent
        radius = max(1, min(px(9), slot*.34))
        for i, value in enumerate(self.values):
            x = left + slot*(i+.5)
            top = bottom-max(1, unit*value*self.progress)
            strength = .53+.37*(i+1)/len(self.values)
            color = TEXT if i == self.selected else blend(BG, self.color, strength)
            rounded(self, x-radius, top, x+radius, bottom, min(radius, px(4)),
                    fill=color, outline='', tags='plot')
        # A single physical pixel can disappear at fractional display scales.
        y = round(bottom-self.typical*unit)
        self.create_line(left, y, right, y, fill=TEXT, width=px(1.6), dash=(5, 4), tags=('plot','median'))
        count = len(self.values)
        if self.selected is not None:
            chosen = self.values[self.selected]
            value = (f'{chosen:,.0f} px/s' if self.exact and self.index == 2
                     else format_metric(self.index, chosen, self.width))
            comparison = compare_speed(chosen, self.typical) if count > 1 else ''
            detail = f'{value}   ·   {comparison}' if comparison else value
            note = self.create_text(w/2, y_caption, font=face(12), fill=TEXT, tags=('plot','sample'),
                                    text=f'{self.selected+1} of {count}   ·   {detail}')
            for shorter in (detail, value):
                if self.bbox(note)[0] >= left:
                    break
                self.itemconfigure(note, text=shorter)
        elif count > 1:
            for x, anchor, caption in ((left,'w','Earlier'), (right,'e','Latest')):
                self.create_text(x, y_caption, anchor=anchor, fill=MUTED, font=face(12), text=caption, tags='plot')
            self.create_line(w/2-px(59), y_caption, w/2-px(31), y_caption, fill=TEXT,
                             width=px(1.6), dash=(5, 4), tags='plot')
            self.create_text(w/2+px(17), y_caption, font=face(12), fill=TEXT, text='Typical speed', tags='plot')
        else:
            self.create_text(w/2, y_caption, font=face(12), fill=TEXT, text='One saved sample', tags='plot')
