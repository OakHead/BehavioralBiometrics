"""v4 presentation tests. All input, profiles, fits and lock calls are isolated."""
import copy
from pathlib import Path
import tempfile
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from xml.etree import ElementTree

from PIL import Image

from app import App
from branding import LOGO, VERSION
from dashboard import refresh_readings, refresh_saved
from glass import backdrop, material, nearest, panel
from insights import compare_speed, crossing, format_metric, pace, saved_series, screen_width
from metrics import Collector, ScreenLayout
from tests.test_metrics import FakeInput
from tests.test_profiles import profile
from tests.test_workflow import ImmediateExecutor
from ui_theme import BG, px


class DisplayTests(unittest.TestCase):
    def test_primary_screen_is_not_the_entire_multi_monitor_desktop(self):
        layout = ScreenLayout(((-1280, 0, 0, 800), (0, 0, 1920, 1080)))
        width = screen_width(layout)
        self.assertEqual(width, 1920)
        self.assertEqual(pace(960, width), '0.5 screens/sec')
        self.assertEqual(pace(1920, width), '1 screen/sec')
        self.assertEqual(crossing(960, width), '2.0 sec to cross one screen')
        self.assertNotIn('cross', crossing(0, width))
        self.assertNotIn('cross', crossing(None, width))

    def test_missing_is_not_zero_and_short_holds_are_not_rounded_to_zero(self):
        for i in range(4):
            self.assertEqual(format_metric(i, None, 1366), '—')
        self.assertEqual(format_metric(3, 0, 1366), '0.0%')
        self.assertEqual(format_metric(1, 3, 1366), '<0.01 sec')
        self.assertEqual(format_metric(1, 1250, 1366), '1.25 sec')

    def test_sample_comparisons_use_speed_and_handle_a_zero_baseline(self):
        self.assertEqual(compare_speed(322, 290), '11% faster than usual')
        self.assertEqual(compare_speed(3, 4), '25% slower than usual')
        self.assertEqual(compare_speed(0, 4), '100% slower than usual')
        self.assertEqual(compare_speed(100.1, 100), 'About your usual speed')
        self.assertEqual(compare_speed(1, 0), '')

    def test_legacy_rates_use_the_existing_gap_fallback_without_implying_edge_data(self):
        data = {'keyboard': [[100, 250, 45], [90, 500, 70]], 'mouse': [[400, 100, .3]]}
        self.assertEqual(saved_series(data), ((4, 2), (100, 90), (400,), ()))
        data['typing_speed_samples'] = [5.5]
        self.assertEqual(saved_series(data)[0], (5.5,))

    def test_card_corners_keep_the_backdrop_and_center_keeps_its_light(self):
        ground = backdrop(720, 950, BG, 1).crop((60, 225, 640, 400))
        sheet = material(ground)
        normal = panel(ground, sheet, 18, 3)
        raised = panel(ground, sheet, 18, 0, .85)
        self.assertEqual(ground.getpixel((0, 0)), normal.getpixel((0, 0)))
        self.assertNotEqual(normal.getpixel((60, 30)), normal.getpixel((510, 30)))
        self.assertEqual(normal.getpixel((90, 80)), raised.getpixel((90, 80)))
        self.assertNotEqual(normal.getpixel((90, 1)), raised.getpixel((90, 1)))

    def test_both_packages_use_same_transparent_logo_and_version(self):
        app_dir = Path(__file__).resolve().parents[1]/'android/app/src/main'
        manifest = ElementTree.parse(app_dir/'AndroidManifest.xml')
        self.assertEqual(VERSION, '4.0.0')
        self.assertEqual(manifest.getroot().get('{http://schemas.android.com/apk/res/android}versionName'), VERSION)
        self.assertEqual(LOGO.read_bytes(), (app_dir/'res/drawable/shield.png').read_bytes())
        with Image.open(LOGO) as logo:
            self.assertEqual(logo.mode, 'RGBA')
            self.assertEqual(logo.width, logo.height)
            self.assertLess(logo.getpixel((0, 0))[3], 4)
            self.assertGreater(logo.getpixel((logo.width//2, logo.height//2))[3], 240)


class GlassDashboardTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = tk.Tk()
        self.root.withdraw()
        self.errors = []
        self.locker = Mock()
        layout = ScreenLayout(((0, 0, 1600, 900),))
        self.collector = Collector(FakeInput(), lambda: 1, lambda: layout)
        with patch('app.Collector', return_value=self.collector), patch('dashboard.MOTION', False):
            self.app = App(self.root, directory.name, executor=ImmediateExecutor(), locker=self.locker)
        self.root.report_callback_exception = lambda *args: self.errors.append(args[1])
        self.root.after_cancel(self.app.timer)
        self.app.timer = None
        self.addCleanup(self.close)

    def close(self):
        if not self.app.closed:
            self.app.close()
        self.locker.assert_not_called()
        self.assertEqual(self.errors, [])

    def display(self, motion=False, width=1160, height=780):
        self.root.guard_motion = motion
        self.app.banner.motion = self.app.beacon.motion = motion
        self.root.geometry(f'{px(width)}x{px(height)}')
        self.root.deiconify()
        self.root.update()

    def run_for(self, milliseconds):
        self.root.after(milliseconds, self.root.quit)
        self.root.mainloop()
        self.root.update_idletasks()

    def test_sidebar_reveals_without_moving_content_and_dismisses_after_navigation(self):
        self.display()
        app = self.app
        width = app.content.winfo_width()
        app.rail.dismiss()
        self.root.update()
        self.assertFalse(app.rail.winfo_ismapped())
        app.rail._near(SimpleNamespace(x_root=self.root.winfo_rootx()+px(300)))
        app.rail._near(SimpleNamespace(x_root=self.root.winfo_rootx()+px(6)))
        self.root.update()
        self.assertTrue(app.rail.winfo_viewable())
        self.assertEqual(app.rail.winfo_width(), app.rail.full_width)
        self.assertEqual(app.content.winfo_width(), width)
        app.nav_buttons['training'].invoke()
        self.root.update()
        self.assertEqual(app.current_page, 'training')
        self.assertFalse(app.rail.winfo_ismapped())
        self.assertEqual(app.content.winfo_width(), width)
        self.assertFalse(app.consent.get())
        self.assertFalse(app.active)
        app.rail.reveal(SimpleNamespace(keysym='F10', type=tk.EventType.KeyPress))
        self.root.update()
        self.assertTrue(app.rail.opened)
        app.rail.dismiss()
        self.assertFalse(app.rail.opened)

    def test_transparency_cycles_back_to_original_without_changing_data(self):
        self.display()
        before = self.root.attributes('-alpha')
        self.app.rail.cycle_glass()
        self.assertLess(self.root.attributes('-alpha'), before)
        self.app.rail.cycle_glass()
        self.assertEqual(self.root.attributes('-alpha'), 1)
        self.app.rail.cycle_glass()
        self.assertAlmostEqual(self.root.attributes('-alpha'), before)
        self.assertIsNone(self.app.profile)
        self.assertFalse(self.app.active)

    def test_earlier_page_backdrop_is_reused_and_short_page_fills_the_viewport(self):
        self.display()
        app = self.app
        original = app.content.plane.photo
        for page in ('profile', 'training', 'overview'):
            app.show_page(page)
            self.root.update()
            self.assertIs(app.content.plane.photo, original)
            self.assertGreaterEqual(app.content.plane.art.height, app.page_canvas.winfo_height())
            self.assertEqual(app.content.plane.art.width, app.content.winfo_width())
        self.assertGreater(app.banner.ground.width, 100)
        self.assertNotEqual(app.banner.ground.getpixel((5, 15)), (0, 0, 0))

    def test_saved_chart_shows_latest_samples_and_whole_profile_median(self):
        data = profile()
        data['typing_speed_samples'] = list(range(1, 41))
        data['mouse_speed_limit'] = 3200
        app = self.app
        app.load_profile(app.store.create(data))
        app.mode = 'monitor'
        before = copy.deepcopy(app.profile)
        refresh_saved(app)
        self.display()
        app.show_page('settings')
        chart = app.saved_charts['typing']
        self.assertEqual(chart.typical, 20.5)
        self.assertEqual(chart.values, tuple(range(11, 41)))
        self.assertGreaterEqual(float(chart.itemcget('median', 'width')), 2)
        chart.focus(True)
        chart.step(-1)
        self.assertEqual(chart.selected, 28)
        chart.select(-1)
        self.assertEqual(chart.selected, 0)
        self.assertIn('46% slower than usual', chart.itemcget('sample', 'text'))
        self.assertLessEqual(chart.bbox('sample')[2], chart.winfo_width())
        self.assertEqual(app.display_values['mouse', 'Burst alert above'].get(), '2 screens/sec')
        self.assertEqual(app.saved_values['mouse', 'Burst alert above'].get(), '3,200 px/s')
        app.unit_buttons['mouse'].invoke()
        self.assertEqual(app.display_values['mouse', 'Burst alert above'].get(), '3,200 px/s')
        mouse_chart = app.saved_charts['mouse']
        mouse_chart.select(0)
        mouse_chart.focus(True)
        self.assertEqual(mouse_chart.selected, 0)
        notes = [mouse_chart.itemcget(i, 'text') for i in mouse_chart.find_withtag('plot')
                 if mouse_chart.type(i) == 'text']
        self.assertTrue(any('px/s' in note for note in notes))
        app.unit_buttons['mouse'].invoke()
        self.assertEqual(app.display_values['mouse', 'Burst alert above'].get(), '2 screens/sec')
        self.assertEqual(app.profile, before)
        self.assertFalse(app.consent.get())

    def test_chart_comparison_is_readable_in_a_small_window_and_does_not_invent_a_baseline(self):
        app = self.app
        data = profile()
        data['typing_speed_samples'] = [5.5]
        data['mouse'] = [[speed, 40, .2, .05] for speed in (290, 290, 322)]
        app.load_profile(app.store.create(data))
        self.display(width=930, height=705)
        app.show_page('settings')
        self.root.update()
        mouse = app.saved_charts['mouse']
        keys = app.saved_charts['typing']
        mouse.select(2)
        keys.select(0)
        self.assertIn('11% faster than usual', mouse.itemcget('sample', 'text'))
        self.assertNotIn('usual', keys.itemcget('sample', 'text'))
        for chart in (mouse, keys):
            self.assertGreaterEqual(chart.bbox('sample')[0], 0)
            self.assertLessEqual(chart.bbox('sample')[2], chart.winfo_width())
            chart.select(None)
            self.assertFalse(chart.find_withtag('sample'))
            self.assertTrue(chart.find_withtag('median'))

    def test_nested_panels_track_layout_after_short_windows_and_page_swaps(self):
        app = self.app
        app.load_profile(app.store.create(profile()))
        self.display(width=930, height=705)
        for width, height in ((930, 705), (1260, 820), (940, 645)):
            self.root.geometry(f'{px(width)}x{px(height)}')
            self.root.update()
            for page in ('overview', 'training', 'profile', 'overview'):
                app.show_page(page)
                self.root.update()
                for card in app.content.plane.clients:
                    if not getattr(card, 'interactive', False) or not card.winfo_viewable():
                        continue
                    for child in card.plane.clients:
                        if child.winfo_viewable():
                            self.assertEqual(child._glass_key[0], str(card.plane.photo))
                            self.assertEqual(child._glass_key[-2:], (child.winfo_width(), child.winfo_height()))
                if page == 'overview':
                    for metric in app.metrics:
                        self.assertTrue(metric.find_withtag('trace'), metric.text)
                        self.assertLessEqual(metric.bbox('reading')[2], metric.winfo_width()+1)

    def test_live_traces_use_bounded_updates_clear_on_pause_and_never_enter_saved_data(self):
        app = self.app
        app.load_profile(app.store.create(profile()))
        source = copy.deepcopy(app.profile)
        app.active = True
        try:
            self.collector.position_seconds = 5
            self.collector.moving_seconds = 1
            self.collector.moving_distance = 800
            for _ in range(28):
                app.update_live()
            self.assertEqual(len(app.traces[2]), 24)
            self.assertEqual(app.metrics[2].text, '0.5 screens/sec')
            self.assertEqual(app.metrics[3].text, '0.0%')
            self.assertEqual(app.sources[2].get(), 'Live')
            self.assertEqual(app.profile, source)
            self.assertEqual(app.metrics[0].text, '—')
        finally:
            app.active = False
        refresh_readings(app)
        self.assertFalse(any(app.traces))
        self.assertEqual(app.sources[2].get(), 'Saved')
        self.assertEqual(app.readings[2].get(), '—')
        app.load_profile(app.store.create(profile('Other', dimensions=3)))
        self.assertFalse(any(app.traces))
        self.assertEqual(app.metrics[3].samples, ())
        self.assertEqual(app.metrics[3].text, '—')

    def test_reduced_motion_has_no_queued_decorative_work(self):
        self.display()
        app = self.app
        app.banner.play()
        app.beacon.play()
        app.rail.expand(True)
        app.show_page('settings')
        for item in self.root.reveal_targets:
            item.play()
            self.assertIsNone(item.motion.timer)
        self.assertIsNone(app.rail.slide.timer)
        self.assertIsNone(app.beacon.timer)
        self.assertIsNone(app.transition)
        self.assertIsNone(app.banner.twinkle.timer)

    def test_gestures_play_once_settle_and_can_be_replayed(self):
        self.display(motion=True, height=870)
        app = self.app
        bell = next(item for item in self.root.reveal_targets if getattr(item, 'name', '') == 'alerts')
        self.assertTrue(bell.in_view)
        self.assertIsNotNone(app.beacon.timer)
        self.assertIsNotNone(app.banner.twinkle.timer)
        self.run_for(1400)
        self.assertIsNone(app.beacon.timer)
        self.assertIsNone(app.banner.twinkle.timer)
        self.assertFalse(app.banner.find_withtag('spark'))
        self.assertIsNone(bell.motion.timer)
        card = nearest(bell).canvas.master
        geometry = card.winfo_geometry()
        card.hover(True)
        self.assertIsNotNone(bell.motion.timer)
        self.assertIsNotNone(card.pulse.timer)
        self.run_for(650)
        self.assertIsNone(bell.motion.timer)
        self.assertIsNone(card.pulse.timer)
        self.assertEqual(geometry, card.winfo_geometry())
        app.banner.play()
        self.assertIsNotNone(app.beacon.timer)
        app.show_page('profile')
        self.root.update()
        self.assertIsNone(app.beacon.timer)
        self.assertIsNone(app.banner.twinkle.timer)
        app.show_page('training')
        app.show_page('overview')
        self.run_for(500)
        self.assertIsNone(app.transition)
        self.assertEqual(app.page_canvas.coords(app.content_window), [0., 0.])
        self.assertEqual(app.current_page, 'overview')
        self.assertTrue(bell.in_view)

    def test_destroy_during_a_transition_releases_registered_traces(self):
        self.display(motion=True)
        app = self.app
        app.show_page('profile')
        app.rail.expand(True)
        app.close()
        self.assertFalse(self.root.reveal_targets)
        self.assertFalse(app.status.trace_info())
        self.assertFalse(app.duration_unit.trace_info())
        self.assertIsNone(app.rail.slide.timer)
        self.assertIsNone(app.transition)


if __name__ == '__main__':
    unittest.main()
