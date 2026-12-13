"""Short, cancellable Tk transitions. A settled view has no animation timer."""
import time
import weakref


class Tween:
    def __init__(self, widget):
        self.widget = weakref.proxy(widget)
        self.timer = None
        widget.bind('<Destroy>', self.stop, add='+')
        widget.bind('<Unmap>', self.stop, add='+')

    def stop(self, event=None):
        if self.timer is not None:
            self.widget.after_cancel(self.timer)
            self.timer = None

    def play(self, duration, draw, *, delay=0):
        self.stop()
        widget = self.widget
        if not getattr(widget.winfo_toplevel(), 'guard_motion', True) or not widget.winfo_viewable():
            draw(1.)
            return
        start = time.monotonic() + delay / 1000

        def frame():
            self.timer = None
            t = min(1., max(0., (time.monotonic()-start)/duration))
            draw(t)
            if t < 1.:
                self.timer = widget.after(16, frame)

        if delay:
            self.timer = widget.after(delay, frame)
        else:
            frame()
