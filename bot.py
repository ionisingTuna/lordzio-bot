"""Inspect Lords.io templates offline or try the legacy helper in a local test window."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import math
import sys
from pathlib import Path
import time
from typing import Callable, Mapping

Point = tuple[int, int]
Region = tuple[int, int, int, int]
Matcher = Callable[[str], Point | None]
PLAYER_TEMPLATES = ('player_1.png', 'player_2.png', 'player_3.png')
TEMPLATES = (
    'respawn.png', 'out_of_bounds.png', *PLAYER_TEMPLATES, 'ore_1.png',
    'mine_menu_1.png', 'coin_1.png', 'house_1.png', 'soldier_menu_1.png',
)


def inside(point: Point, region: Region) -> bool:
    x, y, width, height = region
    return x <= point[0] < x + width and y <= point[1] < y + height


@dataclass(frozen=True)
class Action:
    label: str
    point: Point
    click: bool = False


class Planner:
    """Choose at most one input per frame. No desktop access or time calls."""

    def __init__(self, region: Region) -> None:
        self.region = region
        self.pending: tuple[str, str] | None = None
        self.last_target: Point | None = None
        self.house_due = 10
        self.unit_due = 5

    def step(self, find: Matcher, tick: int) -> Action | None:
        def match(name: str) -> Point | None:
            point = find(name)
            return point if point is not None and inside(point, self.region) else None

        if (respawn := match('respawn.png')) is not None:
            self.pending = self.last_target = None
            return Action('respawn', respawn, click=True)

        if match('out_of_bounds.png') is not None:
            self.pending = None
            last, self.last_target = self.last_target, None
            if last is not None:
                for name in PLAYER_TEMPLATES:
                    if (player := match(name)) is not None:
                        retreat = (2 * player[0] - last[0], 2 * player[1] - last[1])
                        if inside(retreat, self.region):
                            return Action('move back toward the play area', retreat)
                        break
            return None

        if self.pending is not None:
            template, label = self.pending
            self.pending = None
            if (target := match(template)) is not None:
                self.last_target = target
                return Action(label, target, click=True)
            # Do not guess where to click when the selected target disappeared.
            return None

        if tick >= self.house_due:
            house = match('house_1.png')
            if house is not None and match('coin_1.png') is not None:
                self.house_due = tick + 10
                self.pending = ('coin_1.png', 'place house')
                return Action('select house', house, click=True)

        if tick >= self.unit_due and (unit := match('soldier_menu_1.png')) is not None:
            self.unit_due = tick + 5
            return Action('train one unit', unit, click=True)

        if match('ore_1.png') is not None and (mine := match('mine_menu_1.png')) is not None:
            self.pending = ('ore_1.png', 'place mine')
            return Action('select mine', mine, click=True)

        if (coin := match('coin_1.png')) is not None:
            self.last_target = coin
            return Action('move toward coin', coin)
        return None


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--image', type=Path, help='Inspect a saved screenshot without a desktop.')
    mode.add_argument('--control', action='store_true', help='Allow mouse input in a local test.')
    parser.add_argument('--templates', type=Path, default=Path(__file__).resolve().parent,
                        help='Folder containing the template PNGs.')
    parser.add_argument('--region', nargs=4, type=int, metavar=('X', 'Y', 'WIDTH', 'HEIGHT'),
                        help='Limit desktop capture and input to this primary-screen rectangle.')
    parser.add_argument('--steps', type=int, default=1, help='Desktop frames to inspect (1 to 300).')
    parser.add_argument('--interval', type=float, default=0.5, help='Seconds between desktop frames.')
    parser.add_argument('--confidence', type=float, default=0.85, help='Template match threshold.')
    args = parser.parse_args(argv)
    if not 1 <= args.steps <= 300:
        parser.error('--steps must be between 1 and 300')
    if not math.isfinite(args.interval) or args.interval < 0.25:
        parser.error('--interval must be at least 0.25 seconds and finite')
    if not 0 < args.confidence <= 1:
        parser.error('--confidence must be greater than zero and at most 1')
    if args.control and args.region is None:
        parser.error('--control requires an explicit --region X Y WIDTH HEIGHT')
    if args.image is not None and (args.region is not None or args.steps != 1):
        parser.error('--image reads one complete saved image; omit --region and --steps')
    if args.region is not None:
        x, y, width, height = args.region
        if min(x, y) < 0 or min(width, height) <= 0:
            parser.error('--region needs nonnegative coordinates and positive dimensions')
    return args


def inspect_matches(find: Matcher) -> None:
    found = False
    for name in TEMPLATES:
        if (point := find(name)) is not None:
            print(f'Matched {name} at {point}.')
            found = True
    if not found:
        print('No templates matched.')


def run(args: argparse.Namespace) -> int:
    import cv2
    from PIL import Image
    import numpy as np

    paths = {name: args.templates.expanduser() / name for name in TEMPLATES}
    missing = [name for name, path in paths.items() if not path.is_file()]
    if missing:
        raise ValueError('Missing templates: ' + ', '.join(missing))
    templates = {}
    for name, path in paths.items():
        with Image.open(path) as image:
            with image.convert('RGB') as rgb:
                if all(low == high for low, high in rgb.getextrema()):
                    raise ValueError(f'Template has no variation: {name}')
                templates[name] = np.asarray(rgb)

    def frame_matcher(frame: Image.Image, origin: Point = (0, 0)) -> Matcher:
        pixels = np.asarray(frame)

        def locate(name: str) -> Point | None:
            image = templates[name]
            height, width = image.shape[:2]
            if width > frame.width or height > frame.height:
                return None
            scores = cv2.matchTemplate(pixels, image, cv2.TM_CCOEFF_NORMED)
            _, score, _, (left, top) = cv2.minMaxLoc(scores)
            if not math.isfinite(score) or score < args.confidence:
                return None
            return (origin[0] + left + width // 2, origin[1] + top + height // 2)
        return locate

    try:
        if args.image is not None:
            with Image.open(args.image.expanduser()) as saved, saved.convert('RGB') as frame:
                inspect_matches(frame_matcher(frame))
            return 0

        from PIL import ImageGrab

        mouse = None
        failsafe: tuple[type[Exception], ...] = ()
        if args.control:
            if sys.platform.startswith('linux'):
                import tkinter  # PyAutoGUI's MouseInfo requires Tk on Linux.
            import pyautogui

            pyautogui.FAILSAFE = True
            mouse = pyautogui
            failsafe = (pyautogui.FailSafeException,)

        planner = Planner(tuple(args.region)) if args.control else None
        if mouse is not None:
            print('Mouse input starts in 3 seconds. Ctrl+C or a screen corner stops it.', flush=True)
            time.sleep(3)
        else:
            print('Screen matching only. No mouse input is sent.')
        try:
            for tick in range(1, args.steps + 1):
                # Check the corner stop even during frames that produce no input.
                if mouse is not None:
                    mouse.failSafeCheck()
                with ImageGrab.grab() as screenshot:
                    if mouse is not None and screenshot.size != tuple(mouse.size()):
                        raise ValueError('Capture size differs from screen coordinates. Check display scaling.')
                    x, y, width, height = args.region or (0, 0, *screenshot.size)
                    if x + width > screenshot.width or y + height > screenshot.height:
                        raise ValueError('--region must fit entirely on the primary screen')
                    with screenshot.crop((x, y, x + width, y + height)) as crop, crop.convert('RGB') as frame:
                        find = frame_matcher(frame, (x, y))
                        if mouse is None or planner is None:
                            inspect_matches(find)
                        elif (action := planner.step(find, tick)) is not None:
                            print(f'{action.label}: {action.point}', flush=True)
                            if action.click:
                                mouse.click(*action.point)
                            else:
                                mouse.moveTo(*action.point)
                if tick < args.steps:
                    time.sleep(args.interval)
        except failsafe:
            print('Stopped by the screen-corner fail-safe.')
        return 0
    except cv2.error as exc:
        raise ValueError('Could not compare the templates. Check that the images are readable.') from exc


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        return run(args)
    except KeyboardInterrupt:
        print('\nStopped.')
        return 130
    except ImportError as exc:
        print(f'Dependency unavailable: {exc}. See the README for installation.')
    except (KeyError, OSError, ValueError) as exc:
        print(f'Could not run: {exc}. See the README for display and template setup.')
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
