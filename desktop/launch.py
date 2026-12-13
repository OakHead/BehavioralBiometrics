"""Visible, responsive startup before importing the AI dependencies."""
import ctypes
from ctypes import wintypes
import faulthandler
import hashlib
import importlib
import os
from pathlib import Path
import queue
import threading
import time
import traceback
from branding import APP_NAME, STARTUP_TITLE, VERSION
from locations import DATA


class InstanceLock:
    def __init__(self, name):
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        self.kernel.CreateMutexW.restype = wintypes.HANDLE
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.kernel.CloseHandle.restype = wintypes.BOOL
        self.handle = self.kernel.CreateMutexW(None, False, name)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())
        self.first = ctypes.get_last_error() != 183

    def close(self):
        if self.handle:
            self.kernel.CloseHandle(self.handle)
            self.handle = None


def show_existing_window():
    user = ctypes.windll.user32
    user.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    user.FindWindowW.restype = wintypes.HWND
    user.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user.SetForegroundWindow.argtypes = [wintypes.HWND]
    for title in (APP_NAME, STARTUP_TITLE):
        handle = user.FindWindowW(None, title)
        if handle:
            user.ShowWindow(handle, 9)
            user.SetForegroundWindow(handle)
            return


class Starter:
    def __init__(self, root, directory=DATA, loader=None):
        import tkinter as tk
        from branding import set_icon
        from ribbon import Ribbon
        from ui_theme import configure, Surface, HERO, TEXT, RED, MOTION, VIOLET, FIELD, px, face, blend
        self.root, self.directory = root, Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.loader = loader or (lambda: importlib.import_module('app'))
        self.results = queue.Queue()
        self.started = time.monotonic()
        self.ready = self.failed = False
        root.title(STARTUP_TITLE)
        configure(root)
        width, height = px(548), px(236)
        root.geometry(f'{width}x{height}+{max(0, (root.winfo_screenwidth()-width)//2)}+{max(0, (root.winfo_screenheight()-height)//2)}')
        self.frame = Surface(root, padding=px(23), color=HERO, border='#55416f', radius=px(28))
        self.frame.pack(fill='both', expand=True, padx=px(10), pady=px(10))
        body = self.frame.body
        set_icon(root)
        heading = Ribbon(body, MOTION, startup=True)
        heading.pack(fill='x')
        heading.display(APP_NAME, 'Windows   /   '+VERSION)
        self.beacon = heading.beacon
        self.status = tk.StringVar(value='Getting your dashboard ready…')
        self.status_label = tk.Label(body, textvariable=self.status, bg=HERO, fg=TEXT,
                                     wraplength=px(418), justify='left', font=face(14))
        self.status_label.pack(anchor='w', pady=(px(14), px(10)))
        self.error_color = RED
        self.bar = tk.Canvas(body, height=px(4), bg=FIELD, highlightthickness=0, bd=0)
        self.bar.pack(fill='x')
        self.pulse_timer = None
        self.pulse_colors = [blend('#8638c7', '#f2d6ff', i/28) for i in range(29)]

        def animate():
            self.pulse_timer = None
            width = max(px(300), self.bar.winfo_width())
            block = width/3 if MOTION else width
            start = ((time.monotonic()-self.started) % 1.4)/1.4*(width+block)-block if MOTION else 0
            self.bar.delete('all')
            for index, color in enumerate(self.pulse_colors):
                x = start+index*block/29
                self.bar.create_rectangle(x, 0, x+block/29+1, px(5), outline='', fill=color)
            if MOTION:
                self.pulse_timer = self.bar.after(24, animate)
        self.bar.bind('<Destroy>', lambda event: self.stop_motion())
        self.bar.bind('<Map>', lambda event: animate() if self.pulse_timer is None else None)
        root.lift()
        self.worker_timer = root.after(100, self.start_worker)
        self.poll_timer = None
        root.bind('<Destroy>', self._cancel_startup, add='+')

    def _cancel_startup(self, event):
        if event.widget is self.root:
            for token in self.worker_timer, self.poll_timer:
                if token is not None:
                    self.root.after_cancel(token)
            self.worker_timer = self.poll_timer = None

    def stop_motion(self):
        if self.pulse_timer is not None:
            self.bar.after_cancel(self.pulse_timer)
            self.pulse_timer = None
        self.beacon.stop()

    def record(self, text):
        try:
            with (self.directory/'startup.log').open('a', encoding='utf-8') as log:
                log.write(time.strftime('%Y-%m-%d %H:%M:%S')+'  '+text+'\n')
        except OSError:
            pass

    def start_worker(self):
        self.worker_timer = None
        self.record('Loading window opened; importing AI tools.')

        def load():
            try:
                self.results.put((self.loader(), None))
            except BaseException:
                self.results.put((None, traceback.format_exc()))

        threading.Thread(target=load, daemon=True, name='BehaviorGuard-startup').start()
        self.poll_timer = self.root.after(50, self.poll)

    def fail(self, detail):
        self.failed = True
        self.stop_motion()
        self.bar.pack_forget()
        self.status_label.configure(fg=self.error_color)
        try:
            with (self.directory/'startup-error.log').open('a', encoding='utf-8') as log:
                log.write(time.strftime('%Y-%m-%d %H:%M:%S')+'\n'+detail+'\n')
            location = f'See {self.directory / "startup-error.log"}.'
        except OSError:
            location = 'The error log could not be saved.'
        self.record('Startup failed. See startup-error.log.')
        reason = detail.strip().splitlines()[-1] if detail.strip() else 'Unknown error.'
        self.status.set(f'Could not start {APP_NAME}.\n'+reason+'\n'+location)

        self.root.update_idletasks()
        height = self.frame.body.winfo_reqheight()+2*self.frame.padding+40
        if self.root.winfo_viewable():
            self.root.geometry(f'{self.root.winfo_width()}x{height}')

    def poll(self):
        self.poll_timer = None
        try:
            module, error = self.results.get_nowait()
        except queue.Empty:
            if time.monotonic()-self.started > 12:
                self.status.set('Still starting. Please wait a moment...')
            self.poll_timer = self.root.after(50, self.poll)
            return
        if error:
            self.fail(error)
            return
        try:
            self.stop_motion()
            self.frame.pack_forget()
            self.application = module.App(self.root)
            self.frame.destroy()
            self.ready = True
            self.record(f'App opened in {time.monotonic()-self.started:.1f} seconds.')
            self.root.lift()
        except BaseException:
            self.frame.pack(fill='both', expand=True)
            self.fail(traceback.format_exc())


def main():
    lock = None
    try:
        # A first launch from the single-file build has no app folder yet.
        DATA.mkdir(parents=True, exist_ok=True)
        if os.name == 'nt':
            name = 'Local\\BehaviorGuard-'+hashlib.sha256(str(DATA).lower().encode()).hexdigest()[:24]
            lock = InstanceLock(name)
            if not lock.first:
                show_existing_window()
                return
            try:
                ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
            except (AttributeError, OSError):
                ctypes.windll.user32.SetProcessDPIAware()
        import tkinter as tk
        with (DATA/'fatal-errors.log').open('a', encoding='utf-8') as fatal_log:
            faulthandler.enable(file=fatal_log)
            root = tk.Tk()
            Starter(root)
            root.mainloop()
            faulthandler.disable()
    except BaseException:
        detail = traceback.format_exc()
        try:
            (DATA/'startup-error.log').write_text(detail, encoding='utf-8')
        except OSError:
            pass
        if os.name == 'nt':
            ctypes.windll.user32.MessageBoxW(None, f'{APP_NAME} could not start. See {DATA / "startup-error.log"} for details.', APP_NAME, 16)
    finally:
        if lock:
            lock.close()


if __name__ == '__main__':
    main()
