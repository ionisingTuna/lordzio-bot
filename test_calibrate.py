import contextlib
import io
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image

from calibrate import main


class CalibrationTest(unittest.TestCase):
    def test_crop_then_check_distinct_present_and_absent_frames(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            author, present, absent, crop = [root / f'{n}.png' for n in ('source', 'yes', 'no', 'crop')]
            rng = np.random.default_rng(26)
            target = rng.integers(0, 256, (8, 12, 3), dtype=np.uint8)
            for file, position in ((author, (20, 16)), (present, (30, 25)), (absent, None)):
                frame = rng.integers(0, 256, (65, 90, 3), dtype=np.uint8)
                if position:
                    x, y = position
                    frame[y:y + 8, x:x + 12] = target
                Image.fromarray(frame).save(file)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(['crop', str(author), str(crop), '20', '16', '12', '8']), 0)
                args = ['check', str(crop), '--absent', str(absent)]
                self.assertEqual(main(args + ['--present', f'36,29={present}']), 0)
                self.assertEqual(main(args + ['--present', f'50,50={present}']), 1)
                self.assertEqual(main(['check', str(crop), '--present', f'36,29={present}',
                                       '--absent', str(author)]), 1)
            self.assertIn('PASS present', out.getvalue())
            self.assertIn('PASS absent', out.getvalue())
            self.assertIn('FAIL present', out.getvalue())
            self.assertIn('FAIL absent', out.getvalue())
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
                main(['crop', str(author), str(crop), '20', '16', '12', '8'])
            self.assertEqual(exc.exception.code, 2)


if __name__ == '__main__':
    unittest.main()
