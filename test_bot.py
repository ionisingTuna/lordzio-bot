import contextlib
import io
from pathlib import Path
import unittest

from bot import ASSETS, Bot, Desktop, main


class FakeGUI:
    class ImageNotFoundException(Exception):
        pass

    def __init__(self, matches=None, *, raise_for_misses=False):
        self.matches = matches or {}
        self.raise_for_misses = raise_for_misses
        self.inputs = []
        self.lookups = []

    def locateCenterOnScreen(self, path, *, confidence):
        path = Path(path)
        assert path.parent == ASSETS
        assert confidence == 0.7
        self.lookups.append(path.name)
        value = self.matches.get(path.name)
        if isinstance(value, list):
            value = value.pop(0) if value else None
        if value is None and self.raise_for_misses:
            raise self.ImageNotFoundException()
        return value

    def onScreen(self, x, y):
        return 0 <= x < 1200 and 0 <= y < 800

    def moveTo(self, x, y):
        self.inputs.append(('move', x, y))

    def click(self, *, button, clicks):
        self.inputs.append(('click', button, clicks))


class BotTest(unittest.TestCase):
    def test_no_screen_matches_are_safe(self):
        for use_exception in (False, True):
            gui = FakeGUI(raise_for_misses=use_exception)
            bot = Bot(Desktop(gui, control=True))
            for _ in range(12):
                bot.step()
            self.assertEqual(gui.inputs, [])

    def test_dry_run_does_not_send_mouse_input(self):
        gui = FakeGUI({'respawn.png': (1, 2), 'coin_1.png': (10, 20)})
        bot = Bot(Desktop(gui))
        with contextlib.redirect_stdout(io.StringIO()) as output:
            bot.step()
        self.assertEqual(gui.inputs, [])
        self.assertIn('Matched respawn.png', output.getvalue())

    def test_missing_player_is_safe_even_on_repeated_out_of_bounds(self):
        gui = FakeGUI({'out_of_bounds.png': (50, 50)})
        bot = Bot(Desktop(gui, control=True))
        for _ in range(4):
            bot.step()
        self.assertEqual(gui.inputs, [])
        self.assertEqual(gui.lookups.count('player_3.png'), 4)

    def test_ore_that_disappears_is_not_clicked(self):
        gui = FakeGUI({'mine_menu_1.png': (5, 10), 'ore_1.png': [(200, 300), None]})
        Bot(Desktop(gui, control=True)).step()
        self.assertEqual(gui.inputs, [('move', 5, 10), ('click', 'left', 1)])

    def test_ore_without_mine_menu_is_not_clicked(self):
        gui = FakeGUI({'ore_1.png': (200, 300)})
        Bot(Desktop(gui, control=True)).step()
        self.assertEqual(gui.inputs, [])

    def test_uses_freshly_matched_ore_position(self):
        gui = FakeGUI({'mine_menu_1.png': (5, 10), 'ore_1.png': [(200, 300), (210, 310)]})
        bot = Bot(Desktop(gui, control=True))
        bot.step()
        self.assertEqual(gui.inputs, [('move', 5, 10), ('click', 'left', 1),
                                      ('move', 210, 310), ('click', 'left', 1)])
        self.assertEqual(bot.last_heading, (210, 310))

    def test_out_of_screen_template_is_not_used(self):
        gui = FakeGUI({'respawn.png': (1200, 800)})
        Bot(Desktop(gui, control=True)).step()
        self.assertEqual(gui.inputs, [])

    def test_invalid_step_count_exits_before_importing_desktop(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            main(['--steps', '0'])
        self.assertEqual(error.exception.code, 2)


if __name__ == '__main__':
    unittest.main()
