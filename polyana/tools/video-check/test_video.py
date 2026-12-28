"""Small independent checks. No editor, original images or encoded videos required."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import video


class Tests(unittest.TestCase):
    def setUp(self):
        # A stationary pattern with contrast throughout every panel.
        self.a = np.broadcast_to(
            (np.arange(256) % 2 * 90 + 30).astype("uint8")[None, :, None], (144, 256, 3)
        ).copy()
        self.b = self.a + 2

    def compare(self, inputs, sequence):
        state = video.Check(1920, video.regions("family01"), iter(sequence))
        for ref in inputs:
            state.step(ref)
        return state.finish()

    def test_all_layouts(self):
        for label, count in {
            "family01": 6,
            "mix01": 6,
            "turns02": 2,
            "combo02": 2,
        }.items():
            panels = video.regions(label)
            self.assertEqual(len(panels), count)
            for panel in panels:
                with self.subTest(label=label, panel=panel):
                    flat = self.a.copy()
                    flat[panel] = 75
                    with self.assertRaises(video.Failure):
                        video.Check(3840, panels, iter([flat])).step(self.a)

    def test_swap_below_threshold(self):
        with self.assertRaisesRegex(video.Failure, "adjacent swap") as info:
            self.compare([self.a, self.b], [self.b, self.a])
        self.assertEqual(info.exception.index, 0)

    def test_hold(self):
        self.assertEqual(self.compare([self.a] * 4, [self.a] * 4)["peak"], 0)

    def test_repeat(self):
        with self.assertRaisesRegex(video.Failure, "repeated frame"):
            self.compare([self.a, self.b], [self.a, self.a])

    def test_small_repeat(self):
        slight = self.a.copy()
        slight[:36] += 2
        with self.assertRaisesRegex(video.Failure, "repeated frame"):
            self.compare([self.a, slight], [self.a, self.a])
        self.compare([self.a, slight], [self.a, slight])

    def test_one_sided_similarity(self):
        self.compare([self.a, self.b], [self.a + 3, self.b])

    def test_strict_boundaries(self):
        self.compare([self.a], [self.a + 4])
        with self.assertRaisesRegex(video.Failure, "threshold"):
            self.compare([self.a], [self.a + 5])
        for diff in [6, 7]:
            panel = self.a.copy()
            panel[video.regions("family01")[0]] += diff
            if diff == 7:
                with self.assertRaisesRegex(video.Failure, "threshold"):
                    self.compare([self.a], [panel])
            else:
                self.compare([self.a], [panel])
        low = np.where(self.a == 30, 72, 78).astype("uint8")
        with self.assertRaisesRegex(video.Failure, "threshold"):
            self.compare([low], [low])

    def test_count(self):
        for seq in [[], [self.a, self.a]]:
            with self.assertRaises(video.Failure):
                self.compare([self.a], seq)

    def test_probe(self):
        stream = {
            "width": 1920,
            "height": 1080,
            "codec_name": "h264",
            "nb_frames": "44",
            "avg_frame_rate": "60/1",
        }
        for change in [
            {},
            {"width": 3840},
            {"height": 1},
            {"nb_frames": "43"},
            {"avg_frame_rate": "30/1"},
            {"codec_name": "hevc"},
        ]:
            with patch.object(
                video.subprocess,
                "check_output",
                return_value=video.json.dumps({"streams": [stream | change]}),
            ):
                if change:
                    with self.assertRaises(video.Failure):
                        video.probe("movie", 1920, 44)
                else:
                    video.probe("movie", 1920, 44)

    def test_shifted_shot(self):
        data = {"shots": [["part1", 0, 10], ["part2", 9, 10]]}
        with (
            patch.object(Path, "read_text", return_value=video.json.dumps(data)),
            self.assertRaisesRegex(video.Failure, "contiguous"),
        ):
            video.inputs(Path("."), "family01")

    def test_subtle_change_limit(self):
        # A very small difference need not produce a reliable temporal signal.
        b = self.a.copy()
        b[0, 0, 0] += 1
        self.compare([self.a, b], [b, self.a])


if __name__ == "__main__":
    unittest.main(verbosity=2)
