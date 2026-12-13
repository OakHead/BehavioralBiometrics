"""One Windows dashboard for the measurements, maps, decisions and controls."""
import math
from statistics import median
import time
import tkinter as tk
from tkinter import ttk

from branding import VERSION, load_logo, set_icon
from detection import alert_delay, dwell_limits, learned_mouse_limit, typing_speed_band
from metrics import EDGE_MARGIN, TYPING_PAUSE_SECONDS
from plots import draw_signal, paint_map, paint_scale
from ui_theme import (BG, RAIL, PANEL, FIELD, BORDER, TEXT, MUTED, ACCENT, AMBER,
                      HERO, VIOLET, LAVENDER, BLUE, TITLE_FONT, MOTION, blend,
                      Surface, Button, Check, Progress, field, configure, px, face)
from visuals import icon
from ribbon import Ribbon


PAGES = {
    'overview': 'Dashboard',
    'training': 'Training',
    'profile': 'Profile & phone',
}
JUMPS = {'maps': 'Mouse maps', 'alerts': 'Alerts & activity', 'settings': 'Alert settings'}
GAP = px(14)
PAD = px(17)


def row(parent, **kw):
    bar = tk.Frame(parent, bg=parent['bg'])
    bar.pack(fill='x', **kw)
    return bar


def label(parent, text='', size=14, color=TEXT, bold=False, **kwargs):
    font = (TITLE_FONT, -px(size)) if bold else face(size)
    if isinstance(text, tk.Variable):
        kwargs['textvariable'] = text
        text = ''
    return tk.Label(parent, text=text, bg=parent['bg'], fg=color, font=font,
                    bd=0, padx=0, pady=0, **kwargs)


def paragraph(parent, text, color=MUTED, size=14, pady=(5, 0), bold=False):
    item = label(parent, text, size, color, bold, justify='left', anchor='w', wraplength=px(270))
    item.pack(fill='x', pady=pady)

    def wrap(event):
        width = max(px(80), event.width-2)
        if int(item.cget('wraplength')) != width:
            item.configure(wraplength=width)

    parent.bind('<Configure>', wrap, add='+')
    return item


def title(parent, text, icon_name=None, color=VIOLET):
    line = row(parent)
    if icon_name:
        icon(line, icon_name, px(20), color).pack(side='left', padx=(0, px(9)))
    label(line, text, 17, TEXT, True).pack(side='left')
    return line


def surface(parent, color=PANEL, padding=PAD, border=BORDER):
    return Surface(parent, color=color, radius=px(25), padding=padding, border=border)


def card(parent, **style):
    panel = surface(parent, **style)
    panel.pack(fill='x', pady=(0, GAP))
    return panel.body


def split(parent, weights=(1, 1), stack_at=790):
    """Reflow a pair of cards vertically before their controls start to clip."""
    grid = row(parent, pady=(0, GAP))
    panels = [surface(grid) for _ in weights]
    state = None

    def layout(event=None):
        nonlocal state
        wide = event is None or event.width >= px(stack_at)
        if state == wide:
            return
        state = wide
        for i, panel in enumerate(panels):
            grid.columnconfigure(i, weight=weights[i] if wide else int(i == 0),
                                 uniform='pair' if wide else '')
            panel.grid(row=0 if wide else i, column=i if wide else 0, sticky='nsew',
                       padx=(GAP if i and wide else 0, 0), pady=(GAP if i and not wide else 0, 0))

    layout()
    grid.bind('<Configure>', layout)
    return grid, *(p.body for p in panels)


def cancel_transition(app):
    if app.transition is not None:
        app.page_canvas.after_cancel(app.transition)
        app.transition = None


def go_to(app, section=None):
    """Animate navigation only. Collection, timers and consent are untouched."""
    scroll = app.page_canvas
    cancel_transition(app)
    app.root.update_idletasks()
    height = max(1, app.content.winfo_height())
    target = 0
    if section:
        anchor = app.sections[section]
        target = anchor.winfo_rooty()-app.content.winfo_rooty()-px(4)
    target = max(0, min(target, height-scroll.winfo_height()))
    start = scroll.yview()[0]*height
    started = time.monotonic()

    def frame():
        app.transition = None
        t = min(1, (time.monotonic()-started)/.23) if MOTION and scroll.winfo_viewable() else 1
        ease = 1-(1-t)**3
        if section:
            scroll.yview_moveto((start+(target-start)*ease)/height)
        else:
            scroll.yview_moveto(0)
            scroll.coords(app.content_window, 0, px(13*(1-ease)))
        if t < 1:
            app.transition = scroll.after(16, frame)

    frame()


def show_page(app, name):
    section = name if name in JUMPS else None
    page = 'overview' if section else name
    if page not in app.pages:
        return
    cancel_transition(app)
    app.page_canvas.coords(app.content_window, 0, 0)
    for key, panel in app.pages.items():
        if key != page:
            panel.pack_forget()
    if not app.pages[page].winfo_manager():
        app.pages[page].pack(fill='both', expand=True)
    app.current_page = page
    app.page_title.set(PAGES[page])
    for key, button in app.nav_buttons.items():
        button.configure(kind='selected' if key == page else 'secondary')
    go_to(app, section)
    if page == 'overview':
        app.draw_heatmap()
        app.draw(app.thresholds[app.sensitivity.get()])


def set_text(var, text):
    if var.get() != text:
        var.set(text)


def update_banner(app):
    ready = app.mode == 'monitor' and app.ai is not None
    busy = app.future is not None or app.mode == 'building'
    risk = app.risk_text.get()
    status = app.status.get()
    if busy:
        heading, detail = 'Getting ready', 'Building your profile on this PC.'
    elif not app.profile:
        heading, detail = 'Let’s get you set up', 'Open training to set up a profile and teach the app your habits.'
    elif app.active:
        if app.mode == 'train':
            heading, detail = 'Training in progress', app.progress.get() + '  ·  ' + app.training_hint.get()
        elif risk == 'Updating profile':
            heading, detail = 'Updating your profile', status
        elif risk == 'Checking activity':
            heading, detail = 'Checking your typing', status
        else:
            heading = 'Protection is on'
            detail = ('Mouse checks will resume after you stop typing.' if app.mouse_was_paused else
                      'Checking your typing and mouse activity on this PC.')
    elif 'error' in status.lower() or 'blocked' in status.lower() or 'lock requested' in status.lower():
        heading, detail = 'Protection is paused', status
    elif ready:
        heading, detail = 'Protection is paused', 'Your training is saved. Start protection to check your activity.'
    else:
        heading = 'Finish training' if app.profile['training'].get('elapsed_seconds') else 'Ready to train'
        detail = 'Type and move your mouse during training so the app can learn your habits.'
    set_text(app.banner_title, heading)
    set_text(app.next_step, detail)
    set_text(app.banner_action, 'Open training' if app.mode == 'train' else
             'Getting ready…' if busy else app.start_text.get())
    app.beacon.set_mode(busy, app.active)
    badge = ('●   Training' if app.mode == 'train' else '●   Live') if app.active else ''
    app.banner.display(heading, detail, button=None if app.active else app.start_button,
                       check=app.banner_check if ready or app.active else None, badge=badge)


def refresh(app):
    ready, busy = app.ai is not None and app.mode == 'monitor', app.future is not None
    set_text(app.profile_summary, 'No profile selected' if not app.profile else
             'Ready for protection' if ready else 'Preparing profile' if busy else 'Training needed')
    app.training_start_button.configure(state='disabled' if busy or app.active else 'normal')
    available = not (busy or app.active or app.mode == 'building')
    app.practice_button.configure(state='normal' if available else 'disabled',
                                  text='Practice alert' if available else 'Pause to practice')
    for button in app.pause_buttons:
        button.configure(state='normal' if app.active else 'disabled')
    app.delete_button.configure(state='normal' if app.profile else 'disabled')
    show, hide = ((app.training_ready, app.training_controls) if ready else
                  (app.training_controls, app.training_ready))
    hide.pack_forget()
    if not show.winfo_manager():
        show.pack(fill='x', before=app.practice_panel, pady=(0, GAP))
    delay = alert_delay(app.sensitivity.get())
    set_text(app.mode_help, f'Wait {delay:g} seconds for unusual typing or a new mouse area. '
             f'In familiar areas, the cursor can stay still for up to {delay*5:g} seconds.')
    pause_mouse = app.pause_mouse_while_typing.get()
    app.both_inputs_button.configure(kind='secondary' if pause_mouse else 'selected')
    app.typing_first_button.configure(kind='selected' if pause_mouse else 'secondary')
    set_text(app.mouse_mode_help, f'Mouse alerts restart {TYPING_PAUSE_SECONDS:g} seconds after you stop typing.'
             if pause_mouse else 'Mouse checks stay on while you type.')
    set_text(app.mouse_check_status, 'Mouse checks paused while typing.'
             if app.active and pause_mouse and app.mouse_was_paused else
             'Mouse checks running.' if app.active and ready else 'Mouse checks start with protection.')
    set_text(app.threshold_note, f'An alert appears after {delay:g} seconds above the dashed line.')
    update_banner(app)
    refresh_readings(app)
    refresh_alert(app)
    refresh_saved(app)


def refresh_readings(app, summary=None):
    """Separate a missing reading from a measured zero or saved history."""
    trained = app.ai is not None and app.mode == 'monitor'
    band = typing_speed_band(app.profile or {}) if trained else None
    values = (app.typing_speed_text, app.dwell_text, app.speed_text, app.edge_text)
    hints = ['Key presses per second', 'Time a key stays down', 'Average while moving', f'Within {EDGE_MARGIN} px of an edge']
    if band:
        hints[0] = f'Usually {band[0]:.1f} keys/s'
    if app.active:
        if summary is None:
            summary = app.collector.summary()
        if summary['held_ms'] is not None:
            hints[1] = 'Holding a key now'
        elif summary['dwell_ms'] is not None:
            hints[1] = 'Recent average' if summary['released_keys'] else 'Last key released'
        if summary['edges']:
            hints[3] = 'Near ' + ' and '.join(summary['edges'])
    for index, variable in enumerate(values):
        text = variable.get() if app.active else '—'
        if index == 0 and app.active and (summary['typing_speed'] is None or not summary['typing_active']):
            text = '—'
        set_text(app.readings[index], text)
        set_text(app.hints[index], hints[index])
    info = app.spatial_watch.info
    if app.active and app.mode == 'monitor' and info and not app.mouse_was_paused:
        detail = app.area_info.get()
    elif app.active and app.mode == 'train':
        detail = 'Learning your usual areas.'
    elif app.active and app.mouse_was_paused:
        detail = 'Mouse checks paused while typing.'
    else:
        detail = 'Warmer colors mean more time.'
    set_text(app.map_note, detail)


def reason_text(reason):
    """Plain language for saved alerts, including records from older versions."""
    value, kind = reason.get('observed'), reason.get('kind')
    if isinstance(value, (int, float)) and math.isfinite(value):
        if kind == 'typing_speed':
            return f'You were typing at {value:.1f} keys/s.'
        if kind == 'mouse_area':
            return f'The mouse stayed outside your usual areas for {value:.1f} seconds.'
        if kind == 'cursor_idle':
            return f'The mouse stayed still for {value:.1f} seconds.'
        if kind == 'key_dwell':
            return f'A key stayed down for {value:,.0f} ms.'
        if kind == 'mouse_speed':
            return f'The mouse reached {value:,.0f} px/s in a short burst.'
        if kind == 'interval_ms':
            return f'The gap between key presses changed to {value:,.0f} ms.'
        if kind == 'interval_variation':
            return f'The gaps between key presses varied by {value:,.0f} ms.'
    return reason.get('text', 'Activity changed from your saved pattern.')


def refresh_alert(app):
    record = (app.profile or {}).get('last_alert', {})
    reasons = record.get('reasons') or []
    set_text(app.alert_time, str(record.get('time') or '').replace(' ', '  ·  '))
    if not reasons:
        set_text(app.alert_reason, 'No alerts yet')
        set_text(app.alert_comparison, 'If something looks different, you’ll see what changed here.')
        return
    set_text(app.alert_reason, ' '.join(reason_text(item) for item in reasons))
    comparisons = []
    for reason in reasons:
        kind = reason.get('kind')
        value = reason.get('reference', reason.get('limit'))
        if not isinstance(value, (int, float)) or not math.isfinite(value):
            continue
        if 'reference' in reason:
            comparisons.append(f'Usual speed  {value:.1f} keys/s' if kind == 'typing_speed'
                               else f'Usual timing  {value:,.0f} ms')
        elif 'limit' in reason:
            unit = {'mouse_speed': 'px/s', 'key_dwell': 'ms'}.get(kind, 's')
            number = f'{value:.1f}' if unit == 's' else f'{value:,.0f}'
            comparisons.append(f'Limit at the time  {number} {unit}')
    set_text(app.alert_comparison, '   ·   '.join(comparisons))


def refresh_phone(app):
    connected = app.phone.connected
    label_text = ('Phone connected' if connected else 'Phone paired' if app.phone.paired else
                  'Pairing phone' if app.phone.enabled else 'Phone alerts off')
    app.phone_indicator.configure(text=label_text, fg=ACCENT if connected else MUTED)


def build(app):
    root = app.root
    configure(root)
    set_icon(root)
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    width, height = min(px(1390), sw-px(48)), min(px(910), sh-px(80))
    root.geometry(f'{width}x{height}+{max(0, (sw-width)//2)}+{max(0, (sh-height)//2-px(12))}')
    root.minsize(min(px(910), sw-40), min(px(600), sh-80))
    defaults = {
        'status': 'Choose a profile to begin.', 'progress': '', 'metric': '', 'sensitivity': 'Balanced',
        'profile_name': 'Choose a profile', 'duration_value': '5', 'duration_unit': 'minutes',
        'start_text': 'Start training', 'risk_text': 'Paused', 'keyboard_text': '', 'mouse_text': '',
        'speed_text': '—', 'dwell_text': '—', 'edge_text': '—', 'edge_detail': '', 'last_alert_text': '',
        'recorded_detail': '', 'current_detail': '', 'area_info': '', 'profile_summary': '',
        'mode_help': '', 'next_step': '', 'typing_speed_text': '0.0 keys/s', 'typing_reference_text': '',
        'mouse_mode_help': '', 'mouse_check_status': '', 'phone_status': '', 'page_title': 'Dashboard',
        'training_hint': '', 'banner_title': '', 'banner_action': '', 'map_note': '', 'threshold_note': '',
        'alert_time': '', 'alert_reason': '', 'alert_comparison': '',
    }
    for name, value in defaults.items():
        setattr(app, name, tk.StringVar(root, value=value))
    app.consent = tk.BooleanVar(root)
    app.pause_mouse_while_typing = tk.BooleanVar(root, value=True)
    app.map_images, app.pages, app.nav_buttons, app.sections = {}, {}, {}, {}
    app.pause_buttons, app.current_page, app.transition = [], 'overview', None
    app.show_page = lambda name: show_page(app, name)
    shell = tk.Frame(root, bg=BG)
    shell.pack(fill='both', expand=True)
    navigation(app, shell)
    workspace = tk.Frame(shell, bg=BG)
    workspace.pack(side='left', fill='both', expand=True)
    header = row(workspace, padx=px(24), pady=(px(17), px(14)))
    label(header, app.page_title, 26, TEXT, True).pack(side='left')
    pause = Button(header, 'Pause', command=app.pause, width=92, height=36)
    pause.pack(side='right', padx=(px(20), 0))
    app.pause_buttons.append(pause)
    app.phone_indicator = label(header, '', 13, MUTED, True, cursor='hand2')
    app.phone_indicator.pack(side='right')
    phone_icon = icon(header, 'phone', px(17), MUTED)
    phone_icon.pack(side='right', padx=(0, px(7)))
    for item in (app.phone_indicator, phone_icon):
        item.bind('<Button-1>', lambda _: app.show_page('profile'))

    viewport = tk.Frame(workspace, bg=BG)
    viewport.pack(fill='both', expand=True)
    scroll = app.page_canvas = tk.Canvas(viewport, bg=BG, highlightthickness=0, bd=0)
    scrollbar = ttk.Scrollbar(viewport, orient='vertical', command=scroll.yview, style='Page.Vertical.TScrollbar')
    scrollbar.pack(side='right', fill='y')
    scroll.pack(side='left', fill='both', expand=True)
    scroll.configure(yscrollcommand=scrollbar.set)
    app.content = tk.Frame(scroll, bg=BG)
    app.content_window = scroll.create_window(0, 0, window=app.content, anchor='nw')
    app.content.bind('<Configure>', lambda event: scroll.configure(scrollregion=(0, 0, event.width, event.height)))
    scroll.bind('<Configure>', lambda event: scroll.itemconfigure(app.content_window, width=event.width))
    scroll.bind('<Destroy>', lambda event: cancel_transition(app))
    for name in PAGES:
        app.pages[name] = tk.Frame(app.content, bg=BG, padx=px(21), pady=px(2))

    def scroll_page(event):
        if not isinstance(event.widget, (tk.Text, ttk.Combobox, ttk.Spinbox)) and scroll.yview() != (0.0, 1.0):
            cancel_transition(app)
            scroll.coords(app.content_window, 0, 0)
            scroll.yview_scroll(-int(event.delta/120), 'units')
    root.bind('<MouseWheel>', scroll_page, add='+')
    overview(app)
    training_page(app)
    profile_page(app)
    app.chart.bind('<Configure>', lambda event: app.draw(app.thresholds[app.sensitivity.get()]))
    for canvas in (app.current_canvas, app.recorded_canvas):
        canvas.bind('<Configure>', lambda event: app.draw_heatmap())
        canvas.bind('<Map>', lambda event: app.draw_heatmap())
    app.sensitivity.trace_add('write', app.mode_changed)
    app.duration_value.trace_add('write', lambda *args: app.update_progress())
    app.duration_unit.trace_add('write', lambda *args: app.update_progress())
    app.status.trace_add('write', lambda *args: update_banner(app))
    app.risk_text.trace_add('write', lambda *args: update_banner(app))
    app.show_page('overview')


def navigation(app, shell):
    rail = tk.Frame(shell, bg=RAIL, width=px(211))
    rail.pack(side='left', fill='y')
    rail.pack_propagate(False)
    tk.Frame(shell, bg=BORDER, width=1).pack(side='left', fill='y')
    brand = row(rail, padx=px(17), pady=(px(22), px(24)))
    app.logo = load_logo(app.root, px(41))
    if app.logo is not None:
        tk.Label(brand, image=app.logo, bg=RAIL, bd=0).pack(side='left', padx=(0, px(9)))
    label(brand, 'Behavioral\nGuard', 17, TEXT, True, justify='left').pack(side='left')
    for group in (PAGES, JUMPS):
        if group is JUMPS:
            divider = tk.Frame(rail, bg=BORDER, height=1)
            divider.pack(fill='x', padx=px(20), pady=px(15))
            label(rail, 'ON THIS DASHBOARD', 11, MUTED, True).pack(anchor='w', padx=px(21), pady=(0, px(6)))
        for key, caption in group.items():
            button = Button(rail, caption, nav_icon=key, height=41, command=lambda k=key: app.show_page(k))
            button.pack(fill='x', padx=px(11), pady=px(2))
            app.nav_buttons[key] = button
    footer = app.profile_controls = row(rail, side='bottom', padx=px(15), pady=px(14))
    label(footer, 'Current profile', 13, MUTED, True).pack(anchor='w', pady=(0, px(7)))
    selector, app.profile_selector = field(footer, app.profile_name, kind='combo', state='readonly', width=10)
    selector.pack(fill='x')
    app.profile_selector.bind('<<ComboboxSelected>>', app.switch_profile)
    Button(footer, '+  New profile', command=app.new_profile, height=35).pack(fill='x', pady=(px(8), px(15)))
    label(footer, f'Behavioral Guard   /   {VERSION}', 11, MUTED).pack()

    compact = None

    def fit_height(event):
        nonlocal compact
        short = event.height < px(585)
        if compact == short:
            return
        compact = short
        brand.pack_configure(pady=(px(9), px(10)) if short else (px(22), px(24)))
        divider.pack_configure(pady=px(7 if short else 15))
        footer.pack_configure(pady=px(7 if short else 14))
        for button in app.nav_buttons.values():
            button.configure(height=px(33 if short else 41))
            button.pack_configure(pady=px(1 if short else 2))

    rail.bind('<Configure>', fit_height)


def consent(parent, app):
    return Check(parent, 'Allow typing and mouse tracking on this PC.', app.consent,
                 command=lambda: None if app.consent.get() else app.pause())


def overview(app):
    page = app.pages['overview']
    hero = app.banner = Ribbon(page, MOTION)
    hero.pack(fill='x', pady=(0, GAP))
    app.start_button = Button(hero, textvariable=app.banner_action, kind='primary', height=42,
                              command=lambda: app.show_page('training') if app.mode == 'train' else app.start())
    app.beacon = hero.beacon
    app.banner_check = consent(hero, app)
    app.banner_check.bind('<Configure>', lambda event: hero._layout(), add='+')
    measurements(app, page)

    plots, graph, maps = split(page, weights=(47, 53), stack_at=835)
    app.sections['maps'] = plots
    title(graph, 'Typing changes', 'training', BLUE)
    key = row(graph, pady=(px(9), 0))
    for name, color in (('Speed', BLUE), ('Rhythm', ACCENT), ('Alert level', AMBER)):
        label(key, ('┄  ' if color == AMBER else '●  ')+name, 13, color, True).pack(side='left', padx=(0, px(18)))
    app.chart = tk.Canvas(graph, height=px(138), width=1, bg=PANEL, highlightthickness=0, bd=0)
    app.chart.pack(fill='x', pady=(px(6), 0))
    paragraph(graph, 'Higher lines mean a bigger change from your usual typing.', size=13)
    paragraph(graph, app.threshold_note, AMBER, 13)

    head = title(maps, 'Mouse maps', 'maps', VIOLET)
    app.clear_current = Button(head, 'Clear current map', kind='quiet', height=29, command=app.reset_heatmap)
    app.clear_current.pack(side='right')
    pair = row(maps, pady=(px(4), px(7)))
    pair.columnconfigure((0, 1), weight=1, uniform='map')
    for index, (caption, detail, attribute) in enumerate((
            ('Saved pattern', app.recorded_detail, 'recorded_canvas'),
            ('Current activity', app.current_detail, 'current_canvas'))):
        column = tk.Frame(pair, bg=PANEL)
        column.grid(row=0, column=index, sticky='nsew', padx=(px(5), 0) if index else (0, px(5)))
        label(column, caption, 13, TEXT, True).pack(anchor='w')
        canvas = tk.Canvas(column, height=px(123), width=1, bg=PANEL, highlightthickness=0, bd=0)
        canvas.pack(fill='x', pady=(px(5), px(3)))
        setattr(app, attribute, canvas)
        label(column, detail, 12, MUTED).pack(anchor='w')
    app.heatmap_canvas = app.current_canvas
    legend = row(maps, pady=(px(5), 0))
    label(legend, 'Less', 12, MUTED).pack(side='left')
    scale = tk.Canvas(legend, width=px(73), height=px(7), bg=PANEL, bd=0, highlightthickness=0)
    scale.pack(side='left', padx=px(8))
    paint_scale(scale)
    label(legend, 'More', 12, MUTED).pack(side='left')
    paragraph(maps, app.map_note, MUTED, 13)
    app.sections['alerts'], latest, history = split(page, weights=(47, 53))
    alert_head = title(latest, 'Latest alert', 'alerts', AMBER)
    app.practice_button = Button(alert_head, 'Practice alert', kind='quiet', height=30,
                                 command=app.practice_alert)
    app.practice_button.pack(side='right')
    paragraph(latest, app.alert_reason, TEXT, 15, (px(13), 0), True)
    paragraph(latest, app.alert_comparison, MUTED, 13, (px(7), 0))
    paragraph(latest, app.alert_time, AMBER, 12, (px(8), 0))
    history_head = title(history, 'Recent activity', 'history', ACCENT)
    label(history_head, 'This session', 12, MUTED).pack(side='right')
    area = row(history, pady=(px(12), 0))
    app.log = tk.Text(area, height=4, width=1, bg=PANEL, fg=TEXT, bd=0, highlightthickness=0,
                      font=face(13), state='disabled', wrap='word', spacing3=px(6), cursor='arrow')
    app.log.tag_configure('time', foreground=ACCENT)
    app.log.tag_configure('alert', foreground=AMBER)
    log_scroll = ttk.Scrollbar(area, orient='vertical', command=app.log.yview, style='Page.Vertical.TScrollbar')
    log_scroll.pack(side='right', fill='y')
    app.log.pack(side='left', fill='both', expand=True)
    app.log.configure(yscrollcommand=log_scroll.set)
    app.log_empty = label(area, 'Your activity will show up here.', 13, MUTED,
                          wraplength=px(300), anchor='w', justify='left')
    app.log_empty.place(x=0, y=0)
    settings(app, page)


def measurements(app, parent):
    grid = row(parent)
    tiles, app.readings, app.hints = [], [], []
    for caption, symbol, shade in (('Typing speed', 'typing', ACCENT), ('Key hold time', 'hold', VIOLET),
                                   ('Mouse speed', 'mouse', BLUE), ('Time at edges', 'edge', AMBER)):
        background = blend(PANEL, shade, .055)
        tile = surface(grid, background, px(14), blend(BORDER, shade, .15))
        tiles.append(tile)
        line = row(tile.body)
        icon(line, symbol, px(27), shade, blend(background, shade, .12)).pack(side='left', padx=(0, px(8)))
        label(line, caption, 14, TEXT, True).pack(side='left')
        value, hint = tk.StringVar(parent, '—'), tk.StringVar(parent)
        app.readings.append(value)
        app.hints.append(hint)
        paragraph(tile.body, value, shade, 23, (px(5), 0), True)
        paragraph(tile.body, hint, MUTED, 13, (px(3), 0))
    columns = None

    def layout(event=None):
        nonlocal columns
        count = 4 if event and event.width >= px(827) else 2
        if count == columns:
            return
        columns = count
        for index in range(4):
            grid.columnconfigure(index, weight=int(index < count), uniform='metrics' if index < count else '')
        for index, tile in enumerate(tiles):
            column = index % count
            tile.grid(row=index//count, column=column, sticky='nsew',
                      padx=(GAP//2 if column else 0, 0 if column == count-1 else GAP//2), pady=(0, GAP))
    layout()
    grid.bind('<Configure>', layout)


def settings(app, page):
    app.sections['settings'], timing, mouse = split(page, weights=(47, 53))
    title(timing, 'Alert delay', 'hold')
    control, app.mode_selector = field(timing, app.sensitivity, kind='combo', state='readonly',
                                       values=list(app.thresholds), width=13)
    control.pack(fill='x', pady=(px(12), px(5)))
    paragraph(timing, app.mode_help, size=13)
    paragraph(timing, 'Fast mouse movements and long key holds can trigger an alert right away.', size=13)
    title(mouse, 'Mouse checks while typing', 'mouse')
    choices = row(mouse, pady=(px(12), px(5)))
    app.both_inputs_button = Button(choices, 'Check both', command=lambda: app.set_mouse_mode(False))
    app.both_inputs_button.pack(side='left')
    app.typing_first_button = Button(choices, 'Pause mouse checks', command=lambda: app.set_mouse_mode(True))
    app.typing_first_button.pack(side='left', padx=(px(9), 0))
    paragraph(mouse, app.mouse_mode_help, size=13)
    paragraph(mouse, app.mouse_check_status, ACCENT, 13)
    saved = card(page)
    Button(saved, 'Open training', command=lambda: app.show_page('training')).pack(side='right')
    summary = tk.Frame(saved, bg=PANEL)
    summary.pack(side='left', fill='x', expand=True)
    title(summary, 'Your training', 'training')
    detail = row(summary, pady=(px(8), 0))
    for caption, variable in (('Typing', app.keyboard_text), ('Mouse', app.mouse_text)):
        label(detail, caption, 13, MUTED).pack(side='left', padx=(0, px(7)))
        label(detail, variable, 13, ACCENT, True).pack(side='left', padx=(0, px(16)))

    _, keys, mouse = split(page, weights=(47, 53), stack_at=835)
    app.saved_values = {}
    app.saved_stamp = None
    for group, caption, symbol, color, names in (
            (keys, 'Saved typing', 'typing', ACCENT,
             ('Typical speed', 'Typical key hold', 'Gap between keys', 'Gap variation', 'Key hold alert above')),
            (mouse, 'Saved mouse activity', 'mouse', BLUE,
             ('Typical speed', 'Speed variation', 'Average turn', 'Time at edges', 'Burst alert above'))):
        title(group, caption, symbol, color)
        paragraph(group, 'Typical values are the median of your saved samples.', size=13, pady=(px(5), px(8)))
        for name in names:
            container = row(group, pady=px(3))
            label(container, name, 13, MUTED).pack(side='left')
            value = tk.StringVar(group, '—')
            app.saved_values[symbol, name] = value
            label(container, value, 14, TEXT, True).pack(side='right')


def refresh_saved(app):
    """Read only the existing profile. Limits use the same helpers as detection."""
    profile = app.profile or {}
    keys, mouse = profile.get('keyboard', []), profile.get('mouse', [])
    rates = profile.get('typing_speed_samples', [])
    # Snapshot the bounded lists so a new approval invalidates the display cache.
    stamp = (app.profile_id, tuple(keys), tuple(mouse), tuple(rates),
             profile.get('mouse_speed_limit'), profile.get('key_dwell_max_ms'), app.mode)
    if stamp == app.saved_stamp:
        return
    app.saved_stamp = stamp
    band = typing_speed_band(profile)
    hold = dwell_limits(profile) if app.mode == 'monitor' else None
    burst = learned_mouse_limit(profile) if app.mode == 'monitor' else 0
    values = [
        f'{band[0]:.1f} keys/s' if band else '—',
        *(f'{median(row[i] for row in keys):,.0f} ms' if keys else '—' for i in range(3)),
        f'{hold[1]:,.0f} ms' if hold else '—',
        *(f'{median(row[i] for row in mouse):,.0f} px/s' if mouse else '—' for i in range(2)),
        f'{math.degrees(median(row[2] for row in mouse)):.0f}°' if mouse else '—',
        f'{median(row[3] for row in mouse):.1%}' if mouse and len(mouse[0]) == 4 else '—',
        f'{burst:,.0f} px/s' if burst else '—',
    ]
    for variable, text in zip(app.saved_values.values(), values, strict=True):
        set_text(variable, text)


def training_page(app):
    page = app.pages['training']
    app.training_controls = surface(page, padding=px(22))
    session = app.training_controls.body
    title(session, 'Train your profile', 'training', ACCENT)
    paragraph(session, 'Type and move your mouse in any app. You can pause and pick up where you left off.')
    paragraph(session, 'Protection starts once the timer ends and there’s enough activity from both.')
    label(session, 'Duration', 14, TEXT, True).pack(anchor='w', pady=(px(18), px(7)))
    duration = row(session)
    number, app.duration_input = field(duration, app.duration_value, kind='number',
                                       from_=1, to=3600, increment=1, width=7)
    number.pack(side='left')
    unit, app.unit_selector = field(duration, app.duration_unit, kind='combo', state='readonly',
                                    values=['minutes', 'seconds'], width=10)
    unit.pack(side='left', padx=(px(10), 0))
    label(duration, '10 seconds to 60 minutes', 13, MUTED).pack(side='left', padx=px(12))
    progress = row(session, pady=(px(20), px(9)))
    label(progress, 'Session progress', 13, MUTED).pack(side='left')
    label(progress, app.progress, 15, ACCENT, True).pack(side='right')
    app.training_bar = Progress(session, maximum=300)
    app.training_bar.pack(fill='x', pady=(0, px(10)))
    paragraph(session, app.training_hint, LAVENDER, 15, (0, px(6)), True)
    counts = row(session, pady=(0, px(12)))
    for caption, value, color in (('Typing', app.keyboard_text, ACCENT), ('Mouse', app.mouse_text, VIOLET)):
        label(counts, caption, 13, MUTED).pack(side='left', padx=(0, px(7)))
        label(counts, value, 13, color, True).pack(side='left', padx=(0, px(20)))
    label(counts, 'Active samples', 12, MUTED).pack(side='left')
    consent(session, app).pack(fill='x', pady=(0, px(9)))
    actions = row(session)
    app.training_start_button = Button(actions, textvariable=app.start_text, command=app.start, kind='primary')
    app.training_start_button.pack(side='left')
    pause = Button(actions, 'Pause', command=app.pause, width=100)
    pause.pack(side='left', padx=px(10))
    app.pause_buttons.append(pause)
    app.training_ready = surface(page, padding=px(22))
    title(app.training_ready.body, 'Your profile is ready', 'training', ACCENT)
    paragraph(app.training_ready.body, 'Another session adds to what you’ve already taught the app.')
    app.learn_button = Button(app.training_ready.body, 'Add training', command=app.learn_more, kind='primary')
    app.learn_button.pack(anchor='w', pady=(px(16), 0))
    app.practice_panel = surface(page, padding=px(22))
    app.practice_panel.pack(fill='x', pady=(0, GAP))
    practice = app.practice_panel.body
    line = title(practice, 'Practice here', 'typing')
    label(line, app.readings[0], 16, ACCENT, True).pack(side='right')
    paragraph(practice, 'This box is optional. Pausing clears what you typed here.')
    editor = surface(practice, FIELD, px(12))
    editor.pack(fill='x', pady=(px(14), 0))
    app.practice = tk.Text(editor.body, height=6, width=1, bg=FIELD, fg=TEXT, insertbackground=ACCENT,
                           bd=0, highlightthickness=0, font=face(15), wrap='word', undo=False)
    app.practice.pack(fill='both', expand=True)
    Button(practice, 'Back to dashboard', command=lambda: app.show_page('overview')).pack(anchor='w', pady=(px(14), 0))


def profile_page(app):
    page = app.pages['profile']
    details = card(page, color=HERO, border='#55416f')
    Button(details, 'New profile', command=app.new_profile).pack(side='right', padx=(px(15), 0))
    info = tk.Frame(details, bg=HERO)
    info.pack(side='left', expand=True, fill='x')
    paragraph(info, app.profile_name, TEXT, 22, (0, 0), True)
    paragraph(info, app.profile_summary, ACCENT, 14)
    paragraph(info, 'Each profile has its own password, training, mouse maps and alert settings.')
    phone = card(page)
    title(phone, 'Phone alerts', 'phone', ACCENT)
    paragraph(phone, 'Pair your Android phone to answer alerts. Keep both devices on the same private network.')
    paragraph(phone, app.phone_status, ACCENT, 14, (px(12), 0), True)
    controls = row(phone, pady=(px(14), 0))
    Button(controls, 'Pair phone', command=app.pair_phone, kind='primary').pack(side='left')
    app.phone_test_button = Button(controls, 'Test alert', command=app.test_phone)
    app.phone_test_button.pack(side='left', padx=px(10))
    app.phone_stop_button = Button(controls, 'Turn off phone alerts', command=app.stop_phone)
    app.phone_stop_button.pack(side='left')
    paragraph(phone, 'A test alert leaves your PC unlocked either way.', size=13, pady=(px(12), 0))
    _, privacy, remove = split(page)
    title(privacy, 'What stays on this PC', 'lock')
    paragraph(privacy, 'The app saves timings and mouse maps. It never saves what you type or the exact path of your mouse.')
    paragraph(privacy, 'Your password is hashed. The measurements are stored in local files without encryption.')
    title(remove, 'Delete profile')
    paragraph(remove, 'This deletes the selected profile, including its training and maps. You’ll need its password.')
    app.delete_button = Button(remove, 'Delete profile', command=app.delete, kind='danger')
    app.delete_button.pack(anchor='w', pady=(px(16), 0))


def draw_heatmap(app):
    if app.current_page != 'overview':
        return
    saved = app.recorded_heatmap()
    current = app.collector.current_heatmap
    app.clear_current.configure(state='normal' if app.profile and current.samples else 'disabled')
    for data, detail in ((saved, app.recorded_detail), (current, app.current_detail)):
        seconds = round(data.seconds)
        if seconds >= 60:
            value = f'{seconds//60} min {seconds%60} sec'
        elif data.seconds:
            value = f'{seconds} sec' if seconds else 'Under 1 sec'
        else:
            value = 'No time recorded'
        set_text(detail, value)
    paint_map(app, app.recorded_canvas, saved, app.recorded_field(), 'recorded')
    paint_map(app, app.current_canvas, current, None, 'current')
