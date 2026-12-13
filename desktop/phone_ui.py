"""Phone pairing and identity responses on Tk's main thread."""
import base64
import io
import tkinter as tk
from dialogs import Dialog
from ui_theme import face, px, BG, PANEL, TEXT, MUTED, ACCENT, RED, TITLE_FONT, Surface, Button, field


def ask_with_phone(parent, bridge, description, profile_name='', kind='behavior'):
    identifier = bridge.publish(description, profile_name, kind)
    is_test = kind == 'test'
    dialog = Dialog(parent, 'Test approval' if is_test else 'Is this you?', description,
                    question=True, desktop_alert=True, code=bridge.approval_code(identifier), test=is_test)
    timer = None

    def check():
        nonlocal timer
        if not dialog.winfo_exists():
            return
        answer = bridge.result(identifier)
        if answer is not None:
            dialog.result = answer
            dialog._finish()
        elif bridge.approval_code(identifier) is None:
            if dialog.code_panel is not None:
                dialog.code_panel.pack_forget()
            dialog.message_label.configure(text=description+'\n\nPhone request expired. Please answer on this PC.')
        else:
            timer = dialog.after(200, check)

    timer = dialog.after(200, check)
    try:
        answer = dialog.show()
    finally:
        if timer:
            try:
                parent.after_cancel(timer)
            except tk.TclError:
                pass
    return bridge.finish(identifier, answer), bridge.result_source(identifier)


class PairingWindow(tk.Toplevel):
    def __init__(self, parent, bridge):
        super().__init__(parent)
        self.title('Pair your phone')
        self.configure(bg=BG)
        self.transient(parent)
        self.resizable(False, False)
        self.bridge = bridge
        self.timer = None
        self.window_width = min(px(510), self.winfo_screenwidth()-40)
        self.max_height = self.winfo_screenheight()-80
        self.protocol('WM_DELETE_WINDOW', self.close)
        surface = Surface(self, padding=22)
        surface.pack(fill='both', expand=True, padx=12, pady=12)
        body = surface.body
        tk.Label(body, text='Pair your phone', bg=PANEL, fg=TEXT,
                 font=(TITLE_FONT, -px(24))).pack(anchor='w')
        tk.Label(body, text='On your phone, tap Scan QR code.\nKeep both devices on the same private network.',
                 bg=PANEL, fg=MUTED, wraplength=self.window_width-78, justify='left', font=face(15)).pack(fill='x', pady=(10, 14))
        tk.Label(body, text='PC address', bg=PANEL, fg=MUTED, font=face(14)).pack(anchor='w')
        self.address = tk.StringVar(value=bridge.addresses()[0])
        shell, selector = field(body, self.address, kind='combo', state='readonly', values=bridge.addresses())
        shell.pack(fill='x', pady=(6, 8))
        selector.bind('<<ComboboxSelected>>', self.refresh_code)
        self.image = tk.Label(body, bg=PANEL)
        self.image.pack(pady=(4, 8))
        self.note = tk.StringVar(value='This code expires in 10 minutes.')
        self.note_label = tk.Label(body, textvariable=self.note, bg=PANEL, fg=ACCENT, wraplength=self.window_width-78,
                                   justify='left', font=face(15))
        self.note_label.pack(fill='x')
        actions = self.actions = tk.Frame(body, bg=PANEL)
        actions.pack(fill='x', pady=(16, 0))
        Button(actions, 'Copy pairing link', command=self.copy_link).pack(side='left')
        Button(actions, 'Done', kind='primary', command=self.close, width=110).pack(side='right')
        self.refresh_code()
        self.geometry(f'{self.window_width}x{min(730, self.max_height)}')
        body.bind('<Configure>', self._fit, add='+')
        self.update_idletasks()
        self._fit()
        self.check()

    def _fit(self, event=None):
        width = self.window_width
        height = min(self.max_height, self.actions.master.winfo_reqheight()+68)
        x = self.master.winfo_rootx()+(self.master.winfo_width()-width)//2
        y = self.master.winfo_rooty()+(self.master.winfo_height()-height)//2
        x = max(8, min(self.winfo_screenwidth()-width-8, x))
        y = max(8, min(self.winfo_screenheight()-height-56, y))
        self.geometry(f'{width}x{height}+{x}+{y}')

    def refresh_code(self, event=None):
        import qrcode
        link = self.bridge.pairing_link(self.address.get())
        if not link:
            return
        code = qrcode.QRCode(box_size=3 if self.max_height < px(580) else 4, border=4)
        code.add_data(link)
        code.make(fit=True)
        output = io.BytesIO()
        code.make_image(fill_color='black', back_color='white').save(output, format='PNG')
        self.picture = tk.PhotoImage(master=self, data=base64.b64encode(output.getvalue()))
        self.image.configure(image=self.picture)

    def copy_link(self):
        link = self.bridge.pairing_link(self.address.get())
        if link:
            self.clipboard_clear()
            self.clipboard_append(link)
            self.note.set('Paste it on your phone and tap Connect with link.')

    def check(self):
        if self.bridge.paired:
            self.note.set('Phone paired. You can close this window.')
        elif not self.bridge.pairing_link(self.address.get()):
            self.note.set('Code expired. Close this window and choose Pair phone again.')
            self.note_label.configure(fg=RED)
            self.image.configure(image='')
        self.timer = self.after(500, self.check)

    def close(self):
        if self.timer:
            self.after_cancel(self.timer)
        self.destroy()
