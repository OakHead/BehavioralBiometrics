"""Render existing measurements without generating synthetic activity or storing new history."""
from PIL import Image, ImageTk

import glass
from heatmap import COLORS, HeatField
from ui_theme import ACCENT, AMBER, BLUE, BORDER, MUTED, PANEL, TEXT, face, px


def paint_scale(canvas):
    width = int(canvas['width'])
    for i in range(width):
        tone = '#%02x%02x%02x' % COLORS[round(i*255/(width-1))]
        canvas.create_line(i, 0, i, int(canvas['height']), fill=tone)


def map_image(field, width, height):
    # A floating point grid keeps the detector's bilinear interpolation. Apply
    # the heat palette *after* scaling so that redrawing cannot stall polling.
    image = Image.new('F', (field.columns, field.rows))
    image.putdata([value*255 for row in field.values for value in row])
    image = image.resize((width, height), Image.Resampling.BILINEAR).convert('L')
    image.putpalette([channel for color in COLORS for channel in color])
    return image.convert('RGB')


def paint_map(app, canvas, heatmap, field, slot):
    width, height = canvas.winfo_width(), canvas.winfo_height()
    if width < 10 or height < 10 or not canvas.winfo_viewable():
        return
    layout = heatmap.layout
    left, top, right, bottom = layout.bounds
    scale = min((width-2)/(right-left), (height-2)/(bottom-top))
    w, h = max(1, round((right-left)*scale)), max(1, round((bottom-top)*scale))
    dx, dy = (width-w)//2, (height-h)//2

    def project(x, y):
        return round(dx+(x-left)*scale), round(dy+(y-top)*scale)

    stamp = (app.profile_id, layout.identifier, heatmap.samples, heatmap.seconds, width, height)
    if not heatmap.samples and slot == 'current':
        stamp += (app.active, app.mode)
    previous = app.map_images.get(slot)
    if previous is None or previous[0] != stamp:
        canvas.delete('all')
        glass.paint(canvas)
        picture = None
        if heatmap.samples:
            mapped = map_image(field or HeatField(heatmap), w, h)
            # Paste only the monitor rectangles. A gap between monitors isn't a screen.
            display = Image.new('RGB', mapped.size, PANEL)
            for ml, mt, mr, mb in layout.monitors:
                x1, y1 = project(ml, mt)
                x2, y2 = project(mr, mb)
                rect = x1-dx, y1-dy, x2-dx, y2-dy
                display.paste(mapped.crop(rect), rect)
            picture = ImageTk.PhotoImage(display, master=canvas)
            canvas.create_image(dx, dy, image=picture, anchor='nw')
        else:
            canvas.create_rectangle(dx, dy, dx+w, dy+h, fill='#111626', outline='')
            for x in range(dx+px(8), dx+w, px(12)):
                for y in range(dy+px(8), dy+h, px(12)):
                    canvas.create_line(x, y, x+1, y, fill='#303244')
        for index, (ml, mt, mr, mb) in enumerate(layout.monitors, 1):
            x1, y1 = project(ml, mt)
            x2, y2 = project(mr, mb)
            canvas.create_rectangle(x1, y1, x2, y2, outline='#495167')
            if len(layout.monitors) > 1 and x2-x1 > px(27):
                canvas.create_text(x1+px(5), y1+px(3), text=str(index), fill=TEXT,
                                   anchor='nw', font=face(11, True))
        if not heatmap.samples:
            message = ('Train to see your map' if slot == 'recorded' else 'During protection' if not app.active
                       else 'Waiting for movement' if app.mode == 'monitor' else 'After training')
            canvas.create_text(width/2, height/2, text=message, fill=MUTED,
                               font=face(12), width=width-px(14), justify='center')
        app.map_images[slot] = stamp, picture
    canvas.delete('cursor')
    if slot == 'current' and app.active and app.mode == 'monitor' and app.collector.current_position is not None:
        x, y = project(*app.collector.current_position)
        r = px(4)
        canvas.create_oval(x-r, y-r, x+r, y+r, outline='white', width=2, tags='cursor')


def draw_signal(app, threshold):
    canvas = app.chart
    canvas.delete('all')
    glass.paint(canvas)
    width, height = max(px(250), canvas.winfo_width()), max(px(118), canvas.winfo_height())
    left, right = px(5), width-px(6)
    base = height-px(25)

    def y(value):
        return base-value*(base-px(10))

    history = app.typing_history or [(value, None) for value in app.history]
    for level in (0, .25, .5, .75, 1):
        canvas.create_line(left, y(level), right, y(level), fill=BORDER)
    canvas.create_line(left, y(threshold), right, y(threshold), fill=AMBER, width=px(1.6),
                       dash=(5, 5), tags='threshold')
    if not history:
        prompt = ('Waiting for typing' if app.active and app.mode == 'monitor' else
                  'Your typing will appear here during protection.')
        canvas.create_text(width/2, y(.32), text=prompt, fill=MUTED, font=face(13),
                           width=width-px(40), justify='center')
    for column, color, tag in ((0, ACCENT, 'typing_rhythm'), (1, BLUE, 'typing_speed')):
        segment = []

        def paint_segment():
            if len(segment) >= 2:
                canvas.create_line(*segment, fill=color, width=px(2), joinstyle='round', tags=tag)
            elif segment:
                x, v = segment[0]
                canvas.create_oval(x-2, v-2, x+2, v+2, fill=color, outline='', tags=tag)

        for i, entry in enumerate(history):
            if entry[column] is None:
                paint_segment()
                segment = []
            else:
                # These are activity samples. Breaks in typing aren't time samples.
                x = right-(len(history)-1-i)*(right-left)/max(19, len(history)-1)
                segment.append((x, y(entry[column])))
        paint_segment()
        if segment:
            x, v = segment[-1]
            r = px(3)
            canvas.create_oval(x-r, v-r, x+r, v+r, fill=color, outline=PANEL, tags='endpoint')
    canvas.create_text(left, height-px(8), anchor='w', text='Earlier', fill=MUTED, font=face(12))
    canvas.create_text(right, height-px(8), anchor='e', text='Latest', fill=MUTED, font=face(12))
