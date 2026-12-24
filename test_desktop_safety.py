"""Headless regressions for guards that prevent unintended mouse input."""

from contextlib import redirect_stdout
from io import StringIO
import sys
import unittest
from unittest.mock import Mock, patch

from PIL import Image, ImageGrab

from bot import main


class FakeFailSafe(Exception):
    pass


class DesktopSafetyTests(unittest.TestCase):
    def test_corner_failsafe_stops_before_screen_capture_or_input(self):
        mouse = Mock(FailSafeException=FakeFailSafe)
        mouse.failSafeCheck.side_effect = FakeFailSafe
        output = StringIO()
        with (
            patch.dict(sys.modules, {'pyautogui': mouse, 'tkinter': Mock()}),
            patch.object(ImageGrab, 'grab') as grab,
            patch('bot.time.sleep'),
            redirect_stdout(output),
        ):
            self.assertEqual(main(['--control', '--region', '10', '20', '200', '100']), 0)

        mouse.failSafeCheck.assert_called_once()
        grab.assert_not_called()
        mouse.click.assert_not_called()
        mouse.moveTo.assert_not_called()
        self.assertIn('Stopped by the screen-corner fail-safe.', output.getvalue())

    def test_capture_size_mismatch_stops_before_input(self):
        mouse = Mock(FailSafeException=FakeFailSafe)
        mouse.size.return_value = (640, 480)
        output = StringIO()
        with (
            Image.new('RGB', (320, 240)) as frame,
            patch.dict(sys.modules, {'pyautogui': mouse, 'tkinter': Mock()}),
            patch.object(ImageGrab, 'grab', return_value=frame),
            patch('bot.time.sleep'),
            redirect_stdout(output),
        ):
            self.assertEqual(main(['--control', '--region', '10', '20', '200', '100']), 1)

        mouse.size.assert_called_once()
        mouse.click.assert_not_called()
        mouse.moveTo.assert_not_called()
        self.assertIn('Capture size differs from screen coordinates.', output.getvalue())
