"""Make and check template crops from saved PNGs. Never captures the desktop or sends input."""

import argparse
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def read_png(path):
    try:
        with Image.open(path, formats=('PNG',)) as image:
            if image.width * image.height > 16_777_216:
                raise ValueError('PNG must be at most 16 megapixels.')
            return np.asarray(image.convert('RGB'))
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise ValueError(f'Cannot read {path}: {exc}') from exc


def validate_template(crop):
    if not all(2 <= side <= 512 for side in crop.shape[:2]):
        raise ValueError('Template width and height must be between 2 and 512 pixels.')
    if not np.any(crop != crop[0, 0]):
        raise ValueError('Template is a solid colour; crop a distinctive area.')


def score(frame, crop):
    h, w = crop.shape[:2]
    if frame.shape[0] < h or frame.shape[1] < w:
        raise ValueError('Template is larger than a check frame. Capture at matching pixel scale.')
    response = cv2.matchTemplate(frame, crop, cv2.TM_CCOEFF_NORMED)
    _, best, _, (x, y) = cv2.minMaxLoc(response)
    return best, (x + w // 2, y + h // 2)


def read_case(value):
    """Positive cases use X,Y=FILE with a manually identified target centre."""
    try:
        position, path = value.split('=', 1)
        x, y = map(int, position.split(','))
    except ValueError as exc:
        raise argparse.ArgumentTypeError('Use X,Y=FILE for each positive case.') from exc
    if min(x, y) < 0 or not path:
        raise argparse.ArgumentTypeError('Use nonnegative coordinates and a PNG path.')
    return (x, y), Path(path)


def check(crop, positives, negatives, threshold, tolerance):
    validate_template(crop)
    passed = True
    for center, path in positives:
        frame = read_png(path)
        if center[0] >= frame.shape[1] or center[1] >= frame.shape[0]:
            raise ValueError(f'Expected centre is outside {path}.')
        rating, matched = score(frame, crop)
        ok = rating >= threshold and max(abs(a - b) for a, b in zip(center, matched)) <= tolerance
        print(f'{"PASS" if ok else "FAIL"} present {path}: score {rating:.3f}, '
              f'centre {matched}, expected {center}')
        passed &= ok
    for path in negatives:
        rating, matched = score(read_png(path), crop)
        ok = rating < threshold
        print(f'{"PASS" if ok else "FAIL"} absent {path}: peak {rating:.3f} at {matched}')
        passed &= ok
    return passed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='mode', required=True)
    crop = commands.add_parser('crop', help='Save a new template from an existing PNG.')
    crop.add_argument('frame', type=Path)
    crop.add_argument('output', type=Path)
    crop.add_argument('box', type=int, nargs=4, metavar='PIXEL')
    test = commands.add_parser('check', help='Test a template on labelled positive and negative frames.')
    test.add_argument('template', type=Path)
    test.add_argument('--present', action='append', required=True, type=read_case, metavar='X,Y=FILE')
    test.add_argument('--absent', action='append', required=True, type=Path, metavar='FILE')
    test.add_argument('--threshold', type=float, default=0.85)
    test.add_argument('--tolerance', type=int, default=6, help='Centre tolerance in pixels (default 6).')
    args = parser.parse_args(argv)
    try:
        if args.mode == 'crop':
            x, y, w, h = args.box
            frame = read_png(args.frame)
            if min(x, y) < 0 or min(w, h) < 2 or x + w > frame.shape[1] or y + h > frame.shape[0]:
                raise ValueError('Crop must fit fully within the screenshot and be at least 2x2 pixels.')
            pixels = frame[y:y + h, x:x + w]
            validate_template(pixels)
            with args.output.open('xb') as stream:
                Image.fromarray(pixels).save(stream, format='PNG')
            print(f'Saved {w}x{h} PNG to {args.output}.')
        else:
            if not math.isfinite(args.threshold) or not 0 < args.threshold <= 1:
                raise ValueError('Threshold must be greater than zero and at most one.')
            if args.tolerance < 0:
                raise ValueError('Tolerance must be nonnegative.')
            sample_paths = [*(p.resolve() for _, p in args.present), *(p.resolve() for p in args.absent)]
            if len(sample_paths) != len(set(sample_paths)) or args.template.resolve() in sample_paths:
                raise ValueError('Use distinct screenshots for the template and each check case.')
            if not check(read_png(args.template), args.present, args.absent, args.threshold, args.tolerance):
                return 1
    except (OSError, ValueError) as exc:
        parser.exit(2, f'Calibration: {exc}\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
