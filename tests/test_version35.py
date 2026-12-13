"""Isolated 3.5 checks. No real input, phone decisions or workstation locking."""
import copy
import os
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from PIL import Image

from app import App
from detection import MIN_SAMPLES
from dialogs import Dialog
import locations
from metrics import Collector, ScreenLayout
from ribbon import violet_gradient
from tests.test_metrics import FakeInput
from tests.test_profiles import profile
from tests.test_workflow import ImmediateExecutor
from tools.build_windows import build_environment, ssl_data_args
from training import TrainingProgress
from ui_theme import px
from visuals import infinity_frame


class ReadinessTests(unittest.TestCase):
    def test_no_samples_is_not_ready(self):
        state = TrainingProgress.from_profile(None)
        self.assertFalse(state.ready)
        self.assertEqual(state.typing_label, f'0 of {MIN_SAMPLES}')
        self.assertEqual(state.mouse_label, f'0 of {MIN_SAMPLES}')

    def test_typing_complete_asks_for_mouse_input(self):
        state = TrainingProgress(MIN_SAMPLES, MIN_SAMPLES-1, True)
        self.assertIn('Move your mouse', state.hint(True))
        self.assertTrue(state.typing_ready)
        self.assertFalse(state.ready)

    def test_mouse_complete_asks_for_typing(self):
        state = TrainingProgress(MIN_SAMPLES-1, MIN_SAMPLES, True)
        self.assertIn('Type a few more words', state.hint(True))
        self.assertFalse(state.typing_ready)
        self.assertTrue(state.mouse_ready)

    def test_map_is_required_even_with_enough_mouse_frames(self):
        state = TrainingProgress.from_profile(profile())
        self.assertEqual(state.mouse_label, 'Map needed')
        self.assertFalse(state.ready)
        self.assertIn('Move your mouse', state.hint(True))

    def test_both_inputs_complete_still_require_the_timer(self):
        state = TrainingProgress(MIN_SAMPLES, MIN_SAMPLES, True)
        self.assertTrue(state.ready)
        self.assertIn('timer', state.hint(True))
        self.assertIn('Finish', state.hint(False))

    def test_legacy_samples_do_not_replace_new_enrollment(self):
        data = profile(dimensions=3)
        data.update(mouse_enrollment=profile()['mouse'][:2], approved_heatmaps={'screen': {}})
        before = copy.deepcopy(data)
        state = TrainingProgress.from_profile(data)
        self.assertEqual(state.mouse, 2)
        self.assertFalse(state.ready)
        self.assertEqual(data, before)


class PackageTests(unittest.TestCase):
    def test_build_finds_conda_dlls_without_changing_the_parent_path(self):
        with tempfile.TemporaryDirectory() as folder, patch('sys.base_prefix', folder):
            dlls = Path(folder) / 'Library' / 'bin'
            dlls.mkdir(parents=True)
            original = os.environ['PATH']
            self.assertEqual(build_environment()['PATH'], original)
            (Path(folder) / 'conda-meta').mkdir()
            self.assertEqual(build_environment()['PATH'], str(dlls) + os.pathsep + original)
            self.assertEqual(os.environ['PATH'], original)

    def test_windows_build_includes_only_the_optional_tls_distrust_list(self):
        with tempfile.TemporaryDirectory() as folder:
            library = Path(folder)
            (library / 'phone-key.pem').write_text('unrelated test file')
            with patch('ssl.__file__', str(library / 'ssl.py')):
                self.assertEqual(ssl_data_args(), [])
                distrust = library / 'codex-rejected-cas.pem'
                distrust.write_text('-----BEGIN TRUSTED CERTIFICATE-----\n'
                                    '-----END TRUSTED CERTIFICATE-----\n')
                self.assertEqual(ssl_data_args(), ['--add-data', f'{distrust}:.'])
                with distrust.open('a') as out:
                    out.write('-----BEGIN PRIVATE KEY-----\n')
                with self.assertRaises(ValueError):
                    ssl_data_args()

    def test_frozen_state_survives_relocation_and_extraction(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, LOCALAPPDATA=folder):
            with patch.object(locations, 'FROZEN', True):
                data = locations.data_dir()
                self.assertEqual(data, Path(folder)/'Behavioral Guard'/'data')
                self.assertFalse(data.exists())

    def test_desktop_assets_are_in_the_shared_tree(self):
        self.assertTrue((locations.ASSETS/'fonts/Inter-Regular.ttf').is_file())
        self.assertTrue((locations.ASSETS/'shield.png').is_file())

    def test_violet_gradient_has_a_dark_and_a_light_end(self):
        gradient = violet_gradient(450,90,'#110c16')
        left,right = gradient.getpixel((8,45)),gradient.getpixel((442,45))
        self.assertGreater(sum(right),sum(left)+130)
        for r,g,b in (left,right):
            self.assertGreater(r,g)
            self.assertGreater(b,g)
        self.assertEqual(gradient.getpixel((0,0)), (17,12,22))

    def test_infinity_loop_moves_and_wraps_without_mutating_background(self):
        bg = Image.new('RGB', (112,70), '#44215a')
        initial = bg.tobytes()
        first = infinity_frame(bg,0).tobytes()
        self.assertNotEqual(first,infinity_frame(bg,.28).tobytes())
        self.assertEqual(first,infinity_frame(bg,1).tobytes())
        self.assertEqual(bg.tobytes(),initial)


class PracticeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tk.Tk()
        self.root.withdraw()
        layout = ScreenLayout(((0,0,1366,768),))
        collector = Collector(FakeInput(),lambda: 8,lambda: layout)
        self.lock = Mock()
        with patch('app.Collector',return_value=collector), patch('dashboard.MOTION',False):
            self.app = App(self.root,tmp.name,executor=ImmediateExecutor(),locker=self.lock)
        self.root.after_cancel(self.app.timer)
        self.app.timer = None
        self.addCleanup(self.app.close)

    def test_both_practice_responses_leave_every_real_path_untouched(self):
        app = self.app
        app.load_profile(app.store.create(profile()))
        before = copy.deepcopy(app.profile)
        saved = app.store.path(app.profile_id).read_bytes()
        original_log = app.log.get('1.0','end')
        with patch.object(app, 'ask_identity') as real, patch.object(app.phone,'publish') as send,                 patch.object(app,'record_frame') as learn, patch('dialogs.Dialog') as prompt:
            for answer in (True, False):
                prompt.return_value.show.return_value = answer
                app.practice_button.invoke()
                self.assertTrue(prompt.call_args.kwargs['test'])
                self.assertIn('Practice alert', prompt.call_args.args)
            self.assertEqual(prompt.return_value.show.call_count,2)
            self.lock.assert_not_called()
            real.assert_not_called()
            learn.assert_not_called()
            send.assert_not_called()
        self.assertEqual(app.profile,before)
        self.assertEqual(app.store.path(app.profile_id).read_bytes(),saved)
        self.assertEqual(app.log.get('1.0','end'),original_log)
        self.assertFalse(app.active)
        self.assertFalse(app.consent.get())

    def test_cannot_interrupt_live_collection_or_model_preparation(self):
        app = self.app
        with patch('dialogs.Dialog') as prompt:
            for mode,active in (('train',True),('monitor',True),('building',False)):
                app.active,app.mode = active,mode
                app.practice_alert()
            prompt.assert_not_called()
        self.lock.assert_not_called()

    def test_training_hint_changes_without_restarting_or_finishing_session(self):
        data = profile()
        data['mouse'] = data['mouse'][:2]
        data['training'] = dict(duration_seconds=60,elapsed_seconds=20,complete=False)
        a = self.app
        a.load_profile(a.store.create(data))
        a.active = True
        a.update_progress()
        self.assertIn('Move your mouse',a.training_hint.get())
        self.assertIn('Move your mouse',a.next_step.get())
        self.assertTrue(a.practice_button.instate(['disabled']))
        a.profile.update(mouse=profile()['mouse'],approved_heatmaps={'screen': {}})
        a.update_progress()
        self.assertIn('timer',a.training_hint.get())
        self.assertEqual(a.mode,'train')
        self.assertTrue(a.active)
        self.assertEqual(a.profile['training']['elapsed_seconds'],20)
        a.active = False
        a.profile['approved_heatmaps'] = {}

    def test_consent_and_start_fit_at_laptop_and_wide_widths(self):
        a = self.app
        a.load_profile(a.store.create(profile()))
        a.mode, a.ai = 'monitor',object()
        a.update_progress()
        self.root.deiconify()
        for w,h in ((910,610),(1090,700),(1390,790)):
            self.root.geometry(f'{px(w)}x{px(h)}')
            self.root.update()
            for item in (a.start_button,a.banner_check,a.beacon):
                self.assertTrue(item.winfo_viewable())
                self.assertLessEqual(item.winfo_y()+item.winfo_height(),a.banner.winfo_height())
            self.assertLess(a.banner_check.winfo_x()+a.banner_check.winfo_width(),a.start_button.winfo_x())
        with patch.object(a, 'pause') as pause:
            a.banner_check.toggle()
            self.assertTrue(a.consent.get())
            a.banner_check.toggle()
            pause.assert_called_once()

    def test_practice_dialog_explicitly_omits_lock_action(self):
        dialog = Dialog(self.root, 'Practice alert', 'An example', question=True,
                        desktop_alert=True, test=True)
        self.assertEqual(dialog.cancel_button.text,'No')
        dialog.cancel()
        self.lock.assert_not_called()
