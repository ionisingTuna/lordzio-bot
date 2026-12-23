"""Regression checks with synthetic frames; no mouse input or live game."""

from contextlib import redirect_stdout, redirect_stderr
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import cv2  # Load before tests patch sys.modules for the mouse backend.
from PIL import Image, ImageDraw, ImageGrab

from bot import Action, Planner, TEMPLATES, main, parse_args


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.planner = Planner((10, 20, 200, 100))

    def step(self, tick, matches):
        return self.planner.step(matches.get, tick)

    def test_lost_mine_control_still_allows_coin_tracking(self):
        matches = {'ore_1.png': (20, 30), 'coin_1.png': (40, 40)}
        self.assertEqual(self.step(1, matches), Action('move toward coin', (40, 40)))

    def test_mine_placement_uses_new_coordinates(self):
        matches = {'ore_1.png': (20, 30), 'mine_menu_1.png': (80, 40)}
        self.assertEqual(self.step(1, matches), Action('select mine', (80, 40), True))
        self.assertEqual(self.step(2, {'ore_1.png': (21, 33)}), Action('place mine', (21, 33), True))

    def test_no_click_when_pending_target_vanishes_or_leaves_region(self):
        start = {'ore_1.png': (20, 30), 'mine_menu_1.png': (80, 40)}
        for target in ({}, {'ore_1.png': (250, 120)}):
            self.assertIsNotNone(self.step(1, start))
            self.assertIsNone(self.step(2, target))

    def test_respawn_preempts_pending_click(self):
        self.step(1, {'ore_1.png': (20, 30), 'mine_menu_1.png': (80, 40)})
        targets = {'respawn.png': (100, 60), 'ore_1.png': (25, 35)}
        self.assertEqual(self.step(2, targets), Action('respawn', (100, 60), True))
        self.assertIsNone(self.step(3, {'ore_1.png': (25, 35)}))

    def test_recovery_handles_missing_player_and_does_not_reuse_a_target(self):
        alert = {'out_of_bounds.png': (50, 21), 'player_3.png': (50, 41)}
        self.step(1, {'coin_1.png': (80, 45)})
        self.assertEqual(self.step(2, alert), Action('move back toward the play area', (20, 37)))
        self.assertIsNone(self.step(3, alert))
        self.step(4, {'coin_1.png': (80, 45)})
        self.assertIsNone(self.step(5, {'out_of_bounds.png': (50, 21)}))

    def test_recovery_never_moves_out_of_region(self):
        self.step(1, {'coin_1.png': (209, 119)})
        self.assertIsNone(self.step(2, {'out_of_bounds.png': (50, 21), 'player_1.png': (10, 20)}))

    def test_unit_training_is_one_action_with_cooldown(self):
        matches = {'soldier_menu_1.png': (30, 30)}
        self.assertIsNone(self.step(4, matches))
        self.assertEqual(self.step(5, matches), Action('train one unit', (30, 30), True))
        self.assertIsNone(self.step(6, matches))
        self.assertIsNotNone(self.step(10, matches))

    def test_house_selection_needs_target_and_rechecks_it(self):
        house = {'house_1.png': (30, 30)}
        self.assertIsNone(self.step(10, house))
        self.assertEqual(self.step(11, {**house, 'coin_1.png': (80, 60)}),
                         Action('select house', (30, 30), True))
        self.assertEqual(self.step(12, {'coin_1.png': (85, 62)}), Action('place house', (85, 62), True))
        self.assertIsNone(self.step(20, house))


class CommandLineTests(unittest.TestCase):
    def test_defaults_are_bounded_and_do_not_allow_control(self):
        args = parse_args([])
        self.assertEqual(args.steps, 1)
        self.assertFalse(args.control)

    def test_bad_options_fail(self):
        for argv in (['--control'], ['--steps', '0'], ['--steps', '301'],
                     ['--interval', 'nan'], ['--confidence', 'inf'],
                     ['--region', '10', '20', '0', '40'], ['--image', 'a.png', '--control']):
            with self.subTest(argv=argv), self.assertRaises(SystemExit) as error:
                with redirect_stderr(io.StringIO()):
                    parse_args(argv)
            self.assertEqual(error.exception.code, 2)

    def test_desktop_scan_never_imports_or_writes_to_mouse(self):
        mouse = Mock()
        frame = Image.new('RGB', (320, 240))
        with patch.dict(sys.modules, {'pyautogui': mouse}), patch.object(ImageGrab, 'grab', return_value=frame):
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(main(['--region', '10', '20', '200', '100']), 0)
        self.assertEqual(mouse.mock_calls, [])
        self.assertIn('No mouse input is sent', output.getvalue())

    def test_opt_in_control_clicks_only_on_a_match_in_the_region(self):
        class FakeFailSafe(Exception):
            pass

        mouse = Mock(FailSafeException=FakeFailSafe)
        mouse.size.return_value = (320, 240)
        frame = Image.new('RGB', (320, 240))
        with Image.open(Path(__file__).resolve().with_name('respawn.png')) as image:
            frame.paste(image, (40, 50))
        with patch.dict(sys.modules, {'pyautogui': mouse, 'tkinter': Mock()}), \
             patch.object(ImageGrab, 'grab', return_value=frame), patch('bot.time.sleep'):
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(['--control', '--region', '10', '20', '200', '100']), 0)
        mouse.failSafeCheck.assert_called_once()
        mouse.click.assert_called_once_with(100, 66)
        mouse.moveTo.assert_not_called()

    def test_offline_image_present_absent_and_missing_templates(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            with Image.new('RGB', (9, 7), (15, 24, 48)) as template:
                draw = ImageDraw.Draw(template)
                draw.line((1, 2, 6, 5), fill='cyan', width=2)
                draw.point((7, 1), fill='red')
                for name in TEMPLATES:
                    template.save(directory / name)
                with Image.new('RGB', (41, 29)) as frame:
                    frame.save(directory / 'absent.png')
                    frame.paste(template, (17, 12))
                    frame.save(directory / 'present.png')
            for image, expected in [('present.png', 'Matched ore_1.png at (21, 15).'),
                                    ('absent.png', 'No templates matched.')]:
                output = io.StringIO()
                with redirect_stdout(output):
                    self.assertEqual(main(['--image', str(directory / image), '--templates', folder]), 0)
                self.assertIn(expected, output.getvalue())
            (directory / 'coin_1.png').unlink()
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(main(['--image', str(directory / 'present.png'), '--templates', folder]), 1)
            self.assertIn('Missing templates: coin_1.png', output.getvalue())


if __name__ == '__main__':
    unittest.main()
