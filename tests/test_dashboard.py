"""Dashboard regression checks use synthetic samples and no Windows lock calls."""
import copy
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

from app import App
from dashboard import JUMPS, refresh_saved
from dialogs import Dialog
from heatmap import HeatField
from metrics import Collector, MouseHeatmap, ScreenLayout
from plots import map_image
from tests.test_metrics import FakeInput
from tests.test_profiles import profile
from tests.test_workflow import ImmediateExecutor
from ui_theme import px
from visuals import Beacon


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = tk.Tk()
        self.root.withdraw()
        self.layout = ScreenLayout(((0, 0, 1366, 768),))
        self.collector = Collector(FakeInput(), lambda: 1, lambda: self.layout)
        motion = patch('dashboard.MOTION', False)
        motion.start()
        self.addCleanup(motion.stop)
        with patch('app.Collector', return_value=self.collector):
            self.app = App(self.root, self.temp.name, executor=ImmediateExecutor(), locker=lambda: True)
        self.root.after_cancel(self.app.timer)
        self.app.timer = None
        self.addCleanup(self.app.close)

    def display(self):
        self.root.geometry(f'{px(1200)}x{px(720)}')
        self.root.deiconify()
        self.root.update()

    def test_dashboard_has_both_maps_graph_and_history_without_navigation(self):
        self.display()
        self.assertEqual(self.app.page_title.get(), 'Dashboard')
        for widget in (self.app.recorded_canvas, self.app.current_canvas, self.app.chart, self.app.log):
            self.assertTrue(widget.winfo_viewable())
        for canvas in (self.app.recorded_canvas, self.app.current_canvas):
            self.assertTrue(canvas.find_all(), 'Even a new profile should have a map placeholder')
        self.assertTrue(self.app.clear_current.instate(['disabled']))

    def test_section_links_stay_on_dashboard_and_do_not_change_training(self):
        self.app.load_profile(self.app.store.create(profile()))
        self.display()
        self.app.show_page('profile')
        before = copy.deepcopy(self.app.profile)
        for section in JUMPS:
            self.app.nav_buttons[section].invoke()
            self.assertEqual(self.app.current_page, 'overview')
            self.assertTrue(self.app.sections[section].winfo_viewable())
            self.assertGreater(self.app.page_canvas.yview()[0], 0)
        self.assertEqual(self.app.profile, before)
        self.assertFalse(self.app.consent.get())
        self.assertFalse(self.app.active)

    def test_unavailable_data_is_distinct_from_real_zero(self):
        self.app.update_live()
        self.assertEqual([v.get() for v in self.app.readings], ['—']*4)
        self.app.active = True
        try:
            self.collector.position_seconds = 1
            self.app.update_live()
            self.assertEqual(self.app.readings[3].get(), '0.0%')
            self.assertEqual(self.app.readings[0].get(), '—')
        finally:
            self.app.active = False

    def test_alert_uses_the_limit_at_the_time_of_the_event(self):
        data = profile()
        data['last_alert'] = {'time': '2026-12-13 12:34:56', 'reasons': [
            {'kind': 'key_dwell', 'text': 'Long key hold: 1001 ms.', 'limit': 1000}]}
        data['key_dwell_max_ms'] = 1000
        self.app.load_profile(self.app.store.create(data))
        self.assertIn('1,000 ms', self.app.alert_comparison.get())
        self.assertIn('12:34:56', self.app.alert_time.get())
        self.app.load_profile(self.app.store.create(profile('Another profile')))
        self.assertEqual(self.app.alert_time.get(), '')
        self.assertNotIn('1,000 ms', self.app.alert_comparison.get())

    def test_saved_card_uses_profile_units_and_the_actual_limits(self):
        data = profile()
        data.update(typing_speed_samples=[5.5, 4.5, 5], key_dwell_max_ms=500, mouse_speed_limit=2850)
        self.app.load_profile(self.app.store.create(data))
        self.app.mode = 'monitor'
        before = copy.deepcopy(self.app.profile)
        refresh_saved(self.app)
        values = self.app.saved_values
        self.assertEqual(values['typing', 'Typical speed'].get(), '5.0 keys/s')
        self.assertEqual(values['typing', 'Key hold alert above'].get(), '1,000 ms')
        self.assertEqual(values['mouse', 'Burst alert above'].get(), '2,850 px/s')
        self.assertEqual(before, self.app.profile)

    def test_legacy_mouse_rows_do_not_imply_zero_time_at_screen_edges(self):
        self.app.load_profile(self.app.store.create(profile(dimensions=3)))
        self.assertEqual(self.app.saved_values['mouse', 'Time at edges'].get(), '—')

    def test_phone_prompt_fits_code_and_both_buttons_after_layout(self):
        self.display()
        dialog = Dialog(self.root, 'Is this you?', 'Long key hold: 1001 ms.',
                        question=True, desktop_alert=True, code='003')
        try:
            dialog.deiconify()
            dialog.update()
            for control in (dialog.accept_button, dialog.cancel_button, dialog.code_panel):
                self.assertTrue(control.winfo_viewable())
                self.assertLess(control.winfo_rooty()+control.winfo_height(),
                                dialog.winfo_rooty()+dialog.winfo_height()-8)
        finally:
            dialog.cancel()

    def test_pairing_window_keeps_copy_and_done_in_view(self):
        from phone_ui import PairingWindow
        from unittest.mock import Mock
        bridge = Mock(paired=False)
        bridge.addresses.return_value = ['127.0.0.1']
        bridge.pairing_link.return_value = 'synthetic test link ' + 'x'*160
        self.display()
        panel = PairingWindow(self.root, bridge)
        try:
            panel.update()
            for button in panel.actions.winfo_children():
                self.assertTrue(button.winfo_viewable())
                self.assertLess(button.winfo_rooty()+button.winfo_height(),
                                panel.winfo_rooty()+panel.winfo_height()-12)
        finally:
            panel.close()

    def test_paused_dashboard_shows_latest_readings_as_unavailable(self):
        self.app.load_profile(self.app.store.create(profile()))
        self.app.active = True
        self.collector.last_hold_ms = 125
        self.app.update_live()
        self.assertEqual(self.app.readings[1].get(), '125 ms')
        self.app.pause()
        self.assertEqual(self.app.readings[1].get(), '—')

    def test_short_laptop_window_keeps_profile_controls_available(self):
        self.display()
        self.root.minsize(px(900), px(510))
        for height in (510, 680, 520):
            self.root.geometry(f'{px(1010)}x{px(height)}')
            self.root.update()
            footer = self.app.profile_controls
            self.assertTrue(self.app.profile_selector.winfo_viewable())
            for control in footer.winfo_children():
                self.assertTrue(control.winfo_viewable())
                self.assertGreaterEqual(control.winfo_height(), control.winfo_reqheight()-1)
            self.assertGreaterEqual(footer.winfo_height(), footer.winfo_reqheight()-1)

    def test_empty_map_message_tracks_running_and_paused_states(self):
        self.display()
        self.app.mode = 'monitor'
        canvas = self.app.current_canvas
        for active, expected in ((False, 'During protection'), (True, 'Waiting for movement'),
                                 (False, 'During protection')):
            self.app.active = active
            self.app.draw_heatmap()
            messages = [canvas.itemcget(i, 'text') for i in canvas.find_all() if canvas.type(i) == 'text']
            self.assertIn(expected, messages)

    def test_reduced_motion_has_no_animation_callback(self):
        self.display()
        self.assertIsInstance(self.app.beacon, Beacon)
        self.assertIsNone(self.app.beacon.timer)
        self.app.show_page('settings')
        self.assertIsNone(self.app.transition)

    def test_resizing_the_maps_does_not_change_the_approved_field(self):
        grid = MouseHeatmap(self.layout)
        grid.add(500, 450, 12)
        field = HeatField(grid)
        before = copy.deepcopy(field.values)
        for dimensions in ((120, 68), (450, 260)):
            picture = map_image(field, *dimensions)
            self.assertEqual(picture.size, dimensions)
            self.assertNotEqual(picture.getpixel((0, 0)),
                                picture.getpixel((round(500/1366*dimensions[0]), round(450/768*dimensions[1]))))
        self.assertEqual(field.values, before)


if __name__ == '__main__':
    unittest.main()
