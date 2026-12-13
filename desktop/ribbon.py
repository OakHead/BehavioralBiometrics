"""A single responsive violet treatment for setup, training and protection."""
import random
import tkinter as tk

from PIL import Image, ImageDraw, ImageTk

from ui_theme import TITLE_FONT, face, px
from visuals import Beacon


def violet_gradient(width, height, background, radius=18, stars=True):
    """Create the gradient once per layout. No full-screen work on animation ticks."""
    stops = ((0, (51, 19, 79)), (.28, (70, 27, 107)), (.58, (99, 38, 145)),
             (.82, (138, 60, 188)), (1, (200, 139, 248)))
    if not stars:
        stops = ((0, (124, 55, 171)), (.6, (189, 112, 245)), (1, (239, 201, 255)))
    palette = []
    for i in range(256):
        t = i/255
        for (left, a), (right, b) in zip(stops, stops[1:]):
            if t <= right:
                palette.extend(round(x+(y-x)*(t-left)/(right-left)) for x,y in zip(a,b))
                break
    # A tiny tilted luminance strip provides smooth shading at any display scale.
    strip = Image.new('L', (256, 28))
    strip.putdata([max(0,min(255,round(x+(.48-y/27)*19))) for y in range(28) for x in range(256)])
    strip.putpalette(palette)
    panel = strip.convert('RGB').resize((width,height), Image.Resampling.BILINEAR)
    if stars:
        rng = random.Random(35)
        ink = ImageDraw.Draw(panel, 'RGBA')
        for i in range(max(20,width//9)):
            x = int(width*(.55+.45*rng.random()**.55))
            y = rng.randrange(height)
            r = rng.choice((.5,.7,1,1.3,1.6))
            r = max(.5,r*px(10)/10)
            opacity = int(rng.uniform(75,208)*min(1, max(0, x/width-.55)*4))
            ink.ellipse((x-r,y-r,x+r,y+r), fill=(249,225,255,opacity))
            if i%13 == 2 and x > width*.7:
                ink.line((x-3*r,y,x+3*r,y),fill=(255,237,255,opacity//2),width=1)
                ink.line((x,y-3*r,x,y+3*r),fill=(255,237,255,opacity//2),width=1)
    radius = min(radius, height//2, width//2)
    if radius:
        mask = Image.new('L',(width*2,height*2))
        ImageDraw.Draw(mask).rounded_rectangle((0,0,width*2-1,height*2-1),radius=radius*2,fill=255)
        panel = Image.composite(panel,Image.new('RGB',panel.size,background),
                                mask.resize(panel.size,Image.Resampling.LANCZOS))
    return panel


class Ribbon(tk.Canvas):
    def __init__(self, parent, motion, startup=False):
        self.startup = startup
        self.fill_color = parent['bg']
        super().__init__(parent, bg=self.fill_color, height=px(106 if startup else 112), width=1,
                         bd=0, highlightthickness=0)
        self.beacon = Beacon(self, px(107 if startup else 86), motion, startup)
        self.background = None
        self.state_key = None
        self.content = None
        self.bind('<Configure>',self._layout)

    def display(self, title, detail, button=None, check=None, badge=''):
        self.content = title,detail,button,check,badge
        self._layout()

    def _layout(self, event=None):
        if not self.content or self.winfo_width() < px(280):
            return
        title, detail, button, check, badge = self.content
        width = self.winfo_width()
        bw = button.winfo_reqwidth() if button else px(114) if badge else 0
        ch = check.winfo_reqheight() if check else 0
        key = (width,self.content,bw,ch)
        if key == self.state_key:
            return
        self.state_key = key
        pad = px(20)
        icon_w,icon_h = self.beacon.winfo_reqwidth(),self.beacon.winfo_reqheight()
        left = pad + icon_w + px(18)
        room = width - left - pad - bw - (px(14) if bw else 0)
        # Keep an actionable button and readable text on narrow displays.
        show_loop = room >= px(234)
        if not show_loop:
            room += left-pad
            left = pad
        self.delete('copy')
        top = self.create_text(left,0,anchor='nw',width=room,fill='white',
                               font=(TITLE_FONT,-px(24 if self.startup else 22)),text=title,tags='copy')
        title_h = self.bbox(top)[3]
        line = self.create_text(left,0,anchor='nw',width=room,fill='#f1dcff',font=face(14),
                                text=detail,tags='copy')
        text_h = title_h+px(5)+self.bbox(line)[3]
        total = text_h+(ch+px(5) if check else 0)
        height = max(px(104 if self.startup else 108),total+px(26))
        if int(self.cget('height')) != height:
            self.configure(height=height)
        y = (height-total)//2
        self.coords(top,left,y)
        self.coords(line,left,y+title_h+px(5))
        resized = self.background is None or self.background.size != (width,height)
        if resized:
            self.background = violet_gradient(width,height,self.fill_color,px(16))
            self.image = ImageTk.PhotoImage(self.background, master=self)
            self.delete('gradient')
            self.create_image(0,0,anchor='nw',image=self.image,tags='gradient')
            self.tag_lower('gradient')
        if show_loop:
            iy = (height-icon_h)//2
            self.beacon.place(x=pad,y=iy)
            if resized or getattr(self,'icon_pos',None) != (pad,iy):
                self.beacon.set_backdrop(self.background.crop((pad,iy,pad+icon_w,iy+icon_h)))
                self.icon_pos = pad,iy
        else:
            self.beacon.place_forget()
        for item in self.winfo_children():
            if item not in (button,check,self.beacon):
                item.place_forget()
        if button:
            bh = button.winfo_reqheight()
            self._place_control(button,width-pad-bw,(height-bh)//2,bw,bh)
        elif badge:
            mid = width-pad-bw*.5
            radius = px(16)
            cy = height//2
            for x in (mid-bw/2+radius,mid+bw/2-radius):
                self.create_oval(x-radius,cy-radius,x+radius,cy+radius,fill='#381451',outline='',tags='copy')
            self.create_rectangle(mid-bw/2+radius,cy-radius,mid+bw/2-radius,cy+radius,
                                  fill='#381451',outline='',tags='copy')
            self.create_text(mid,cy,text=badge,fill='#ebdbff' if 'Training' in badge else '#94f5d9',
                             font=(TITLE_FONT,-px(14)),tags='copy')
        if check:
            self._place_control(check,left,y+text_h+px(5),room,ch)

    def _place_control(self,item,x,y,w,h):
        key = (x,y,w,h,self.background.size)
        item.place(x=x,y=y,width=w)
        if getattr(item,'ribbon_key',None) != key:
            item.ribbon_key = key
            item.underlay = ImageTk.PhotoImage(self.background.crop((x,y,x+w,y+h)),master=item)
            item._draw()
