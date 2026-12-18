"""Desktop screen matching for the original Lordzio game helper."""

import argparse
from pathlib import Path
import sys
import time


ASSETS = Path(__file__).resolve().parent
CONFIDENCE = 0.7
PLAYER_TEMPLATES = ('player_1.png', 'player_2.png', 'player_3.png')


class Desktop:
    def __init__(self, gui, control=False):
        self.gui = gui
        self.control = control

    def locate(self, template):
        try:
            point = self.gui.locateCenterOnScreen(
                str(ASSETS / template), confidence=CONFIDENCE
            )
        except self.gui.ImageNotFoundException:
            point = None
        if not self.control and point is not None:
            print(f'Matched {template} at {tuple(point)}.')
        return point

    def move(self, point):
        if point is None or not self.gui.onScreen(*point):
            return False
        if self.control:
            self.gui.moveTo(*point)
        return True

    def click(self, *, button='left', clicks=1):
        if self.control:
            self.gui.click(button=button, clicks=clicks)

    def click_at(self, point, **kwargs):
        if self.move(point):
            self.click(**kwargs)
            return True
        return False


class Bot:
    def __init__(self, desktop):
        self.desktop = desktop
        self.iteration = 0
        self.last_heading = None

    def step(self):
        self.iteration += 1
        desktop = self.desktop
        desktop.click_at(desktop.locate('respawn.png'))
        if desktop.locate('out_of_bounds.png') is not None:
            player = None
            for template in PLAYER_TEMPLATES:
                player = desktop.locate(template)
                if player is not None:
                    break
            if player is not None:
                x, y = player
                target_x, target_y = self.last_heading or (500, 500)
                desktop.move((x - target_x // 2, y - target_y // 2))
                self.last_heading = None

        ore = desktop.locate('ore_1.png')
        if ore is not None and desktop.click_at(desktop.locate('mine_menu_1.png')):
            # Opening the menu can change what's visible. Never click the old point.
            ore = desktop.locate('ore_1.png')
            if desktop.click_at(ore):
                self.last_heading = ore
            return

        coin = desktop.locate('coin_1.png')
        coin_visible = desktop.move(coin)
        if coin_visible:
            self.last_heading = coin
            if self.iteration % 10 == 0 and desktop.click_at(desktop.locate('house_1.png')):
                desktop.click_at(coin)
        if self.iteration % 5 == 0:
            desktop.click_at(desktop.locate('soldier_menu_1.png'), clicks=10)
        if coin_visible and self.iteration % 6 == 0:
            desktop.click_at(coin, button='right')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control', action='store_true', help='Allow real mouse input.')
    parser.add_argument('--steps', type=int, help='Stop after this many iterations.')
    args = parser.parse_args(argv)
    if args.steps is not None and args.steps < 1:
        parser.error('--steps must be at least 1')
    if sys.platform.startswith('linux'):
        try:
            import tkinter  # Required by PyAutoGUI's MouseInfo dependency on Linux.
        except ImportError:
            parser.exit(1, 'Install Tk for Python (python3-tk on Debian or Ubuntu).\n')
    try:
        import pyautogui
    except ImportError:
        parser.exit(1, 'Install the desktop dependencies: python -m pip install -r requirements.txt\n')
    except (KeyError, OSError) as exc:
        parser.exit(1, f'PyAutoGUI needs a supported graphical desktop: {exc}\n')

    pyautogui.FAILSAFE = True
    steps = args.steps if args.steps is not None else (None if args.control else 1)
    bot = Bot(Desktop(pyautogui, control=args.control))
    if args.control:
        print('Mouse control starts in 3 seconds. Ctrl+C or a screen corner stops it.', flush=True)
    else:
        print('Screen matching only. No mouse input is sent.')
    try:
        if args.control:
            time.sleep(3)
        while steps is None or bot.iteration < steps:
            bot.step()
            if steps is None or bot.iteration < steps:
                time.sleep(0.1)
    except (KeyboardInterrupt, pyautogui.FailSafeException):
        print('Stopped.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
