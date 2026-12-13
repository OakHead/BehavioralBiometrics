"""An overlay rail that opens by proximity or keyboard focus, without reflow."""
import tkinter as tk

from motion import Tween
from ui_theme import BG, BORDER, RAIL, VIOLET, MUTED, TEXT, TITLE_FONT, Button, px, face, rounded


class Rail(tk.Frame):
    glass_modes = (('Soft', .93), ('Clear', .82), ('Off', 1.0))

    def __init__(self, parent, app, pages, jumps, version, logo):
        super().__init__(parent, bg=RAIL)
        self.root = app.root
        self.full_width = px(232)
        self.width = 0
        self.opened = False
        self.dismissed = False
        self.pending = None
        self.slide = Tween(parent)
        tk.Frame(self, bg=BORDER, width=1).pack(side='right', fill='y')
        self.brand = tk.Canvas(self, bg=RAIL, height=px(53), width=1, bd=0, highlightthickness=0, cursor='hand2')
        self.brand.pack(fill='x', pady=(px(11), px(19)))
        if logo:
            self.brand.create_image(px(33), px(26), image=logo)
        for word, color, y in (('Behavioral', TEXT, 16), ('Guard', VIOLET, 36)):
            self.brand.create_text(px(67), px(y), text=word, fill=color, anchor='w', font=(TITLE_FONT,-px(17)))
        self.brand.create_text(px(208), px(25), text='‹', font=face(25), fill=MUTED)
        self.brand.bind('<Button-1>', lambda e: self.dismiss() if e.x >= px(180) else None)
        self.buttons = []

        def action(caption, symbol, command, **kw):
            button = Button(self, caption, nav_icon=symbol, height=42, command=command, **kw)
            button.pack(fill='x', padx=px(11), pady=px(2))
            self.buttons.append(button)
            return button

        for group in pages, jumps:
            if group is jumps:
                self.divider = tk.Frame(self, bg=BORDER, height=1)
                self.divider.pack(fill='x', padx=px(17), pady=px(15))
            for key, caption in group.items():
                app.nav_buttons[key] = action(caption, key, lambda k=key: self._choose(app, k))
        self.version = tk.Canvas(self, bg=RAIL, width=1, height=px(20), highlightthickness=0, bd=0)
        self.version.pack(side='bottom', fill='x', pady=(0, px(9)))
        self.version.create_text(px(23), px(10), text='Version '+version, anchor='w', font=face(12), fill=MUTED)

        self.glass_index = 0
        self.glass_button = action('', 'layers', self.cycle_glass)
        self.glass_button.pack_configure(side='bottom', pady=(px(2), px(9)))
        self.add_profile = action('New profile', 'new', app.new_profile)
        self.add_profile.pack_configure(side='bottom')
        self._apply_glass()
        self.compact = None
        self.bind('<Configure>', self._fit)
        self.bind('<Enter>', self._near)
        self.bind('<Destroy>', lambda _: self._cancel(), add='+')
        self.root.bind('<Motion>', self._near, add='+')
        self.root.bind('<Leave>', self._leave, add='+')
        self.root.bind('<FocusIn>', self._focus, add='+')
        self.root.bind('<Escape>', self.dismiss, add='+')
        self.root.bind('<F10>', self.reveal, add='+')

    def add_trigger(self, header, logo):
        """The shield and edge grip remain discoverable when the menu is tucked away."""
        grip = tk.Frame(self.master, bg=BORDER, height=px(54), width=px(3), cursor='hand2')
        grip.place(x=0, rely=.5, anchor='w')
        grip.bind('<Enter>', self.reveal)
        self.trigger = button = tk.Canvas(header, bg=BG, width=px(74), height=px(44),
                                          bd=0, highlightthickness=0, cursor='hand2', takefocus=True)
        button.pack(side='left', padx=(0, px(11)))
        rounded(button, 1, 1, px(73), px(43), px(11), fill='', outline='', tags='focus')
        for y in (17, 22, 27):
            button.create_line(px(4), px(y), px(19), px(y), fill=MUTED, width=px(1.6), capstyle='round')
        if logo:
            button.create_image(px(51), px(22), image=logo)
        button.bind('<Button-1>', self.reveal)
        button.bind('<Enter>', self.reveal)
        button.bind('<Return>', self.reveal)
        button.bind('<space>', self.reveal)
        button.bind('<FocusIn>', lambda _: button.itemconfigure('focus', outline=VIOLET))
        button.bind('<FocusOut>', lambda _: button.itemconfigure('focus', outline=''))

    def reveal(self, event=None):
        if self.dismissed and event is not None and event.type == tk.EventType.Enter:
            return
        self.dismissed = False
        self.expand(True)
        if getattr(event, 'keysym', '') in ('space', 'Return', 'F10'):
            self.buttons[0].focus_set()
        return 'break'

    def _choose(self, app, key):
        self.dismiss()
        app.show_page(key)

    def dismiss(self, event=None):
        self.dismissed = True
        if self.focus_get() in self.buttons:
            self.trigger.focus_set()
        self.expand(False)

    def _apply_glass(self):
        name, opacity = self.glass_modes[self.glass_index]
        try:
            self.root.attributes('-alpha', opacity)
        except tk.TclError:
            self.glass_button.configure(text='Glass unavailable', state='disabled')
            return
        self.glass_button.configure(text=f'Glass   ·   {name}')

    def cycle_glass(self):
        self.glass_index = (self.glass_index+1) % len(self.glass_modes)
        self._apply_glass()

    def _fit(self, event):
        compact = event.height < px(540)
        if compact == self.compact:
            return
        self.compact = compact
        self.brand.pack_configure(pady=(px(5), px(7)) if compact else (px(11), px(19)))
        self.divider.pack_configure(pady=px(9 if compact else 15))
        for button in self.buttons:
            button.configure(height=px(35 if compact else 42))

    def _cancel(self):
        if self.pending is not None:
            self.after_cancel(self.pending)
            self.pending = None

    def _defer_close(self):
        if self.opened and self.pending is None:
            self.pending = self.after(160, lambda: self.expand(False))

    def _near(self, event):
        x = event.x_root - self.master.winfo_rootx()
        if x >= px(20):
            self.dismissed = False
        if self.dismissed:
            return
        if 0 <= x < px(20):
            self.expand(True)
        elif self.opened and x >= self.full_width:
            self._defer_close()
        else:
            self._cancel()

    def _focus(self, event):
        if event.widget in self.buttons:
            self.dismissed = False
            self.expand(True)
        elif event.widget is not self.root:
            self.expand(False)

    def _leave(self, event):
        if event.widget is self.root:
            self.dismissed = False
            self._defer_close()

    def expand(self, opened):
        self._cancel()
        if self.opened == opened:
            return
        self.opened = opened
        start = self.width
        goal = self.full_width if opened else 0
        if opened:
            self.lift()

        def frame(t):
            self.width = round(goal + (start-goal)*(1-t)**3)
            if not opened and not self.width:
                self.place_forget()
            else:
                self.place(x=0, y=0, width=max(1, self.width), relheight=1)

        self.slide.play(.21 if opened else .18, frame)
