import os
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

import pipeline
from audio_utils import load_sfx_segment
from remotion_builder import prepare_remotion_project


SFX_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "public", "sfx")


class RealSfxPipelineTests(unittest.TestCase):
    def test_manually_uploaded_jpg_and_png_are_scanned_as_images(self):
        with tempfile.TemporaryDirectory() as proj_dir, tempfile.TemporaryDirectory() as work_dir:
            for name in ("family_photo.jpg", "landscape.png"):
                open(os.path.join(proj_dir, name), "wb").close()

            with patch("pipeline.probe", side_effect=lambda _path: {"w": 640, "h": 480}):
                clips = pipeline.scan_local_clips(proj_dir, work_dir, extract_frames=False)

        self.assertEqual([clip["name"] for clip in clips], ["family_photo.jpg", "landscape.png"])
        self.assertTrue(all(clip["is_img"] for clip in clips))

    def test_real_sfx_files_decode_and_mix_at_event_time(self):
        decoded = load_sfx_segment(os.path.join(SFX_DIR, "thud.mp3"))

        self.assertIsNotNone(decoded)
        self.assertEqual(decoded.ndim, 2)
        self.assertEqual(decoded.shape[1], 2)

        stem = pipeline._build_sfx_stem([(0.25, "hit")], 1.0, 48000)
        self.assertEqual(stem.shape, (48000, 2))
        self.assertFalse(np.any(stem[:12000]))
        self.assertTrue(np.any(stem[12000:]))

    def test_missing_sfx_is_skipped(self):
        with patch("builtins.print"):
            stem = pipeline._build_sfx_stem([(0.0, "missing_test_sfx")], 0.2, 48000)

        self.assertFalse(np.any(stem))

    def test_remotion_public_folder_receives_sfx_assets(self):
        with tempfile.TemporaryDirectory() as remo_dir:
            prepare_remotion_project(remo_dir)
            remotion_sfx_dir = os.path.join(remo_dir, "public", "sfx")
            for name in (
                "click.mp3", "swipe.mp3", "pop.mp3", "shutter.mp3",
                "paper.mp3", "ding.mp3", "thud.mp3",
            ):
                with self.subTest(name=name):
                    self.assertTrue(os.path.isfile(os.path.join(remotion_sfx_dir, name)))


if __name__ == "__main__":
    unittest.main()
