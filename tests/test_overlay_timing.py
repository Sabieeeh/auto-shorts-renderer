import os
import sys
import tempfile
import unittest
from pathlib import Path

project_root = str(Path(__file__).resolve().parents[1])
sys.path.insert(0, project_root)
try:
    import smart_parser
    from remotion_builder import prepare_remotion_project
finally:
    sys.path.remove(project_root)


class OverlayTimingTests(unittest.TestCase):
    def test_overlay_tracks_whisper_sentence_and_stops_before_next_sentence(self):
        words = [
            {"w": "Ini", "n": "ini", "u": 0, "t0": 3.4, "t1": 3.7},
            {"w": "fakta", "n": "fakta", "u": 0, "t0": 3.8, "t1": 4.3},
            {"w": "penting.", "n": "penting", "u": 0, "t0": 4.4, "t1": 9.0},
            {"w": "Berikutnya", "n": "berikutnya", "u": 1, "t0": 10.0, "t1": 10.7},
        ]

        overlays = smart_parser.sync_overlays_for_plan(
            [{"type": "kinetic_typo", "trigger": "fakta"}],
            words,
            vo_dur=15,
            has_hook=False,
            has_cta=False,
        )

        self.assertEqual(len(overlays), 1)
        self.assertEqual(overlays[0]["t0"], 3.4)
        self.assertAlmostEqual(overlays[0]["t1"], 8.8)

    def test_drops_overlay_when_minimum_duration_would_overlap_next_sentence(self):
        words = [
            {"w": "Kalimat", "n": "kalimat", "u": 0, "t0": 3.4, "t1": 4.0},
            {"w": "pendek.", "n": "pendek", "u": 0, "t0": 4.1, "t1": 4.8},
            {"w": "Lanjut.", "n": "lanjut", "u": 1, "t0": 6.8, "t1": 7.3},
        ]

        overlays = smart_parser.sync_overlays_for_plan(
            [{"type": "kinetic_typo", "trigger": "kalimat"}],
            words,
            vo_dur=15,
            has_hook=False,
            has_cta=False,
        )

        self.assertEqual(overlays, [])

    def test_caps_long_overlay_before_following_sentence(self):
        words = [
            {"w": "Awal", "n": "awal", "u": 0, "t0": 3.4, "t1": 4.0},
            {"w": "lanjut.", "n": "lanjut", "u": 0, "t0": 4.1, "t1": 12.5},
            {"w": "Berikutnya", "n": "berikutnya", "u": 1, "t0": 8.0, "t1": 9.0},
        ]

        overlays = smart_parser.sync_overlays_for_plan(
            [{"type": "kinetic_typo", "trigger": "awal"}],
            words,
            vo_dur=15,
            has_hook=False,
            has_cta=False,
        )

        self.assertEqual(len(overlays), 1)
        self.assertAlmostEqual(overlays[0]["t1"], 7.85)

    def test_remotion_component_uses_minimum_duration_and_six_frame_fades(self):
        with tempfile.TemporaryDirectory() as remo_dir:
            prepare_remotion_project(remo_dir)
            overlay = Path(remo_dir, "src", "Overlay.tsx").read_text()

        self.assertIn(
            "Math.max(Math.round(3.8 * fps), Math.round((o.t1 - o.t0) * fps))",
            overlay,
        )
        self.assertIn("const ENTER_FRAMES = 6;", overlay)
        self.assertIn("Math.max(1, dur - ENTER_FRAMES)", overlay)
        vox_card = overlay.split("const VoxDataCard", 1)[1].split("const VoxNewsCard", 1)[0]
        self.assertIn("const exitFade = interpolate", vox_card)
        self.assertIn("opacity: exitFade", vox_card)
        camera_beat = overlay.split("const CameraBeat", 1)[1].split("const REG:", 1)[0]
        self.assertIn("opacity: snap * 0.92 * exitFade", camera_beat)


if __name__ == "__main__":
    unittest.main()
